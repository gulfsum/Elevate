"""Languages on the server: English (default) and Arabic.

The app sends `Accept-Language: en|ar` with every request (the person's choice in the app). This module:
- keeps the request's language in a context variable (`current()`), so services such as the Daily Thought can pick
  content written in that language;
- translates server-written content in responses for a short allowlist of endpoints whose payloads are authored by
  EUNOIA (check-in replies, activity ideas, pathways and sessions, Need a moment, crisis resources, notification copy).
  Strings are matched exactly against the dictionaries in app/i18n, with `{placeholder}` patterns for text that has
  numbers or names in it. Anything without an Arabic entry stays in English, so a missing translation never blanks a
  screen. Keys that hold people's own words (answers, notes, names, titles they typed) are never touched.
"""
import contextvars
import json
import re
from functools import lru_cache

from starlette.types import ASGIApp, Message, Receive, Scope, Send

LANGS = ("en", "ar")
_current: contextvars.ContextVar[str] = contextvars.ContextVar("locale", default="en")

# Responses whose text EUNOIA wrote (prefix match on the path, GET and the check-in POST).
LOCALISED_PATHS = (
    "/api/today", "/api/mood/quick", "/api/mood/today", "/api/activities", "/api/programmes", "/api/moment",
    "/api/safety/resources", "/api/users/me/journey", "/api/users/me/notification-messages", "/api/audio",
    "/api/reflections/weekly", "/api/evidence", "/api/thoughts", "/api/journal/prompts", "/api/subscriptions/plans",
    "/api/soundtrack", "/api/assessments",
)
# Never translate these keys: they hold what people wrote or chose to name things.
USER_KEYS = frozenset({"answers", "answer", "notes", "personal_goals", "display_name", "text_user",
                       "reflection", "summary_user", "entries", "observations", "item", "comfort", "content",
                       "own_words", "message_user", "nickname", "email", "phone", "situation", "thoughts",
                       # enum-like values the app compares against; the app shows them through its own translations
                       "type"})


def parse(header: str | None) -> str:
    """'ar', 'ar-AE', 'ar,en;q=0.8' -> 'ar'; anything else -> 'en'."""
    if not header:
        return "en"
    first = header.split(",")[0].strip().lower()
    return "ar" if first.startswith("ar") else "en"


def current() -> str:
    return _current.get()


def set_current(lang: str) -> contextvars.Token:
    return _current.set(lang if lang in LANGS else "en")


@lru_cache(maxsize=1)
def _tables() -> tuple[dict[str, str], list[tuple[re.Pattern, str, list[str]]]]:
    from app.i18n.ar import AR
    from app.i18n.ar_content import AR_CONTENT
    from app.i18n.ar_content_bf import AR_CONTENT_BF

    exact: dict[str, str] = {**AR, **AR_CONTENT, **AR_CONTENT_BF}
    patterns = []
    for k, v in exact.items():
        names = re.findall(r"\{(\w+)\}", k)
        if names:
            rx = re.escape(k)
            for n in names:
                rx = rx.replace(re.escape("{" + n + "}"), f"(?P<{n}>.+?)", 1)
            patterns.append((re.compile("^" + rx + "$", re.S), v, names))
    patterns.sort(key=lambda x: -len(x[2]))   # most specific first: "{a} and {b}" before "{genre}"
    return exact, patterns


def tr(text: str, lang: str | None = None) -> str:
    lang = lang or current()
    if lang != "ar" or not text:
        return text
    exact, patterns = _tables()
    hit = exact.get(text)
    if hit is not None:
        return hit
    for rx, out, names in patterns:
        m = rx.match(text)
        if m:
            vals = {n: tr(m.group(n), lang) for n in names}
            return out.format(**vals)
    return text


def localise(obj, lang: str | None = None, _key: str | None = None):
    """Translate every server-written string in a JSON-like structure, skipping keys that hold people's own words."""
    lang = lang or current()
    if lang != "ar":
        return obj
    if isinstance(obj, str):
        return tr(obj, lang)
    if isinstance(obj, list):
        return [localise(x, lang, _key) for x in obj]
    if isinstance(obj, dict):
        return {k: (v if k in USER_KEYS else localise(v, lang, k)) for k, v in obj.items()}
    return obj


class LocaleMiddleware:
    """Pure ASGI middleware: sets the request language and localises allowlisted JSON responses."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {k.decode().lower(): v.decode() for k, v in scope.get("headers", [])}
        lang = parse(headers.get("accept-language"))
        token = set_current(lang)
        path = scope.get("path", "")
        if lang != "ar" or not path.startswith(LOCALISED_PATHS):
            try:
                return await self.app(scope, receive, send)
            finally:
                _current.reset(token)

        start: Message | None = None
        body = bytearray()

        async def capture(message: Message):
            nonlocal start
            if message["type"] == "http.response.start":
                start = message
                return
            if message["type"] == "http.response.body":
                body.extend(message.get("body", b""))
                if message.get("more_body"):
                    return
                hdrs = list(start["headers"]) if start else []
                ctype = next((v.decode() for k, v in hdrs if k.lower() == b"content-type"), "")
                out = bytes(body)
                if "application/json" in ctype and out:
                    try:
                        out = json.dumps(localise(json.loads(out), "ar"), ensure_ascii=False).encode()
                    except ValueError:
                        pass
                hdrs = [(k, v) for k, v in hdrs if k.lower() != b"content-length"] + [(b"content-length", str(len(out)).encode())]
                hdrs = [(k, v) for k, v in hdrs if k.lower() != b"content-language"] + [(b"content-language", b"ar")]
                await send({**start, "headers": hdrs})
                await send({"type": "http.response.body", "body": out})

        try:
            await self.app(scope, receive, capture)
        finally:
            _current.reset(token)
