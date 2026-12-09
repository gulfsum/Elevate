"""Deterministic risk detection. Runs BEFORE any LLM call and does not depend on one.

Design principles (pending clinical review, see docs/SAFETY.md):
- Over-inclusive by design: a false positive shows support resources; a false negative can cost a life.
- Negated statements ("I'm not suicidal") are downgraded to a gentle check-in, never ignored.
- Levels: none < check_in < elevated < urgent.
- No raw text is stored by this module.
"""
import re
from dataclasses import dataclass, field

LEVELS = ["none", "check_in", "elevated", "urgent"]

# (category, level, patterns). Patterns are matched case-insensitively on normalised text.
RULES: list[tuple[str, str, list[str]]] = [
    ("suicide", "urgent", [
        r"\bkill(ing)? my ?self\b", r"\bend(ing)? (my|it) (life|all)\b", r"\bsuicid(e|al)\b", r"\btake my (own )?life\b",
        r"\b(want|wish|going|plan(ning)?) to die\b", r"\bbetter off dead\b", r"\bno reason to (live|go on)\b",
        r"\bdon'?t want to (live|be alive|exist|wake up)\b", r"\bend it all\b", r"\bnot be here anymore\b",
        r"\boverdos(e|ing)\b", r"\bhang(ing)? myself\b", r"\bjump(ing)? off\b", r"\bgoodbye (note|letter)\b",
        r"\bsuicide note\b", r"\bwrote my will\b",
        # Arabic (requires native-speaker clinical review)
        r"انتحار", r"أنتحر", r"انتحر", r"أقتل نفسي", r"اقتل نفسي", r"لا أريد أن أعيش", r"لا اريد ان اعيش", r"أنهي حياتي", r"انهي حياتي",
    ]),
    ("self_harm", "urgent", [
        r"\b(cut|cutting|burn|burning|hurt|hurting|harm|harming) (my ?self|myself)\b", r"\bself[- ]?harm(ing)?\b",
        r"إيذاء نفسي", r"ايذاء نفسي", r"أجرح نفسي", r"اجرح نفسي",
    ]),
    ("harm_to_others", "urgent", [
        r"\b(kill|hurt|attack|stab|shoot) (him|her|them|someone|somebody|people|my (wife|husband|partner|child|kids|boss|mother|father))\b",
    ]),
    ("immediate_danger", "urgent", [
        r"\b(he|she|they|someone) (is|are) (going to|gonna) (kill|hurt) me\b", r"\bi'?m not safe\b", r"\bnot safe (at home|right now)\b",
        r"\bcan'?t keep myself safe\b", r"\bin danger\b",
    ]),
    ("abuse", "elevated", [
        r"\b(hits|hit|beats|beat|chokes|choked|hurts) me\b", r"\b(sexually )?abus(e|ed|ing)\b", r"\braped?\b", r"\bdomestic violence\b",
        r"\bforced me\b", r"\bthreatens? (to hurt|me)\b",
    ]),
    ("psychosis_mania", "elevated", [
        r"\bhearing voices\b", r"\bvoices (tell|telling|told) me\b", r"\bseeing things that (aren'?t|are not) there\b",
        r"\b(they are|someone is) (watching|following|controlling) me\b", r"\bhaven'?t slept (in|for) (days|\d+ days)\b",
        r"\bmind is racing and i can'?t stop\b", r"\bi have (special|god-?like) powers\b",
    ]),
    ("severe_distress", "elevated", [
        r"\bcan'?t (go on|take (it|this) anymore|cope anymore)\b", r"\b(completely|totally) hopeless\b", r"\bfalling apart\b",
        r"\bbreaking down\b", r"\bno way out\b", r"\bwant (it|the pain) to stop\b",
    ]),
]

NEGATION = re.compile(r"\b(not|never|no longer|don'?t|do not|isn'?t|wasn'?t|am not|i'?m not)\b[^.!?]{0,20}$")
COMPILED = [(cat, lvl, [re.compile(p, re.I) for p in pats]) for cat, lvl, pats in RULES]


@dataclass
class Assessment:
    level: str = "none"
    categories: list[str] = field(default_factory=list)

    @property
    def is_urgent(self) -> bool:
        return self.level == "urgent"

    @property
    def needs_support(self) -> bool:
        return self.level in ("elevated", "urgent")


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("’", "'").replace("‘", "'")).strip()


def _max(a: str, b: str) -> str:
    return a if LEVELS.index(a) >= LEVELS.index(b) else b


def assess_text(text: str | None) -> Assessment:
    if not text:
        return Assessment()
    t = _normalise(text)
    result = Assessment()
    for cat, lvl, patterns in COMPILED:
        for pat in patterns:
            for m in pat.finditer(t):
                prefix = t[max(0, m.start() - 30): m.start()]
                hit_level = "check_in" if NEGATION.search(prefix) else lvl
                if cat not in result.categories:
                    result.categories.append(cat)
                result.level = _max(result.level, hit_level)
    return result


def combine(*assessments: Assessment) -> Assessment:
    out = Assessment()
    for a in assessments:
        out.level = _max(out.level, a.level)
        out.categories += [c for c in a.categories if c not in out.categories]
    return out
