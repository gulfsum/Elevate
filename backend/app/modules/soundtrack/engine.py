"""Music recommendation: a transparent, rule-based scorer over the curated catalogue.

Inputs are only what the person chose or did: today's check-in, what they want music to do (match or lift),
their genres, artists, languages and dislikes, what they saved or skipped, and the time of day.
Never demographics, never assessment results. Sad music is not treated as harmful; upbeat music is not
treated as better. This is about taste, not treatment.
"""
import hashlib
from collections import Counter
from typing import Literal

from pydantic import BaseModel, Field

from app.modules.soundtrack.catalogue import BY_KEY, CATEGORIES, GENRES, LANGUAGES, TRACKS, Track, primary_artist


class MusicPrefs(BaseModel):
    genres: list[str] = Field(default_factory=list, max_length=len(GENRES))
    artists: list[str] = Field(default_factory=list, max_length=30)
    mood_goal: Literal["match", "lift", "either"] = "either"
    discovery: Literal["familiar", "new", "mix"] = "mix"
    languages: list[str] = Field(default_factory=list, max_length=len(LANGUAGES))
    disliked_artists: list[str] = Field(default_factory=list, max_length=30)
    disliked_genres: list[str] = Field(default_factory=list, max_length=len(GENRES))
    clean_only: bool = False


LOW = ("not_great", "struggling")

# (mood_goal) -> category weights for a low day. Both are valid choices.
LOW_WEIGHTS = {
    "lift": {"hope": 3, "peaceful_morning": 2, "confidence": 1.5},
    "match": {"deep_reflection": 3, "quiet_evenings": 2, "nostalgia": 1.5},
    "either": {"hope": 2, "deep_reflection": 2, "quiet_evenings": 1.5, "nostalgia": 1.5},
}
FEELING_WEIGHTS = {
    "great": {"main_character": 3, "confidence": 2, "nostalgia": 1},
    "good": {"main_character": 2, "peaceful_morning": 1.5, "confidence": 1.5, "nostalgia": 1},
    "okay": {"peaceful_morning": 2, "nostalgia": 1.5, "quiet_evenings": 1, "main_character": 1},
    None: {"peaceful_morning": 1.5, "nostalgia": 1.5, "quiet_evenings": 1, "hope": 1},
}

HEADLINES = {
    "calm": ("Something about today calls for a slower soundtrack.", "A little peace of mind."),
    "lift": ("A few songs to keep you company and lift things a little.", "A little lift."),
    "match": ("Music that sits with you, exactly where you are.", "Right where you are."),
    "bright": ("Today sounds like it wants something with a bit of energy.", "Main character energy."),
    "evening": ("Something soft for the end of the day.", "Quiet hours."),
}


def part_of_day(hour: int | None) -> str | None:
    if hour is None:
        return None
    if 5 <= hour < 12:
        return "morning"
    if 18 <= hour or hour < 5:
        return "evening"
    return "day"


def weights(feeling: str | None, tags: list[str], prefs: MusicPrefs, hour: int | None) -> dict[str, float]:
    w = dict(LOW_WEIGHTS[prefs.mood_goal] if feeling in LOW else FEELING_WEIGHTS.get(feeling, FEELING_WEIGHTS[None]))
    tags = set(tags or [])
    if tags & {"overwhelmed", "anxious", "tired"}:  # gentler, softer
        w["peaceful_morning"] = w.get("peaceful_morning", 0) + 1
        w["quiet_evenings"] = w.get("quiet_evenings", 0) + 1
        w["main_character"] = w.get("main_character", 0) * 0.4
    if "energetic" in tags:
        w["main_character"] = w.get("main_character", 0) + 1.5
    pod = part_of_day(hour)
    if pod == "morning":
        w["peaceful_morning"] = w.get("peaceful_morning", 0) + 1
    elif pod == "evening":
        w["quiet_evenings"] = w.get("quiet_evenings", 0) + 1
    if "ar" in prefs.languages:
        w["arabic_soul"] = w.get("arabic_soul", 0) + 2
    return w


def allowed(t: Track, prefs: MusicPrefs) -> bool:
    if prefs.clean_only and t.explicit:
        return False
    if t.genre in prefs.disliked_genres:
        return False
    if any(d.lower() in t.artist.lower() for d in prefs.disliked_artists if d.strip()):
        return False
    if prefs.languages and t.language not in prefs.languages and t.language != "instrumental":
        return False
    return True


def score(t: Track, w: dict[str, float], prefs: MusicPrefs, saved: set[str], calm: bool) -> float:
    s = sum(w.get(m, 0) for m in t.moods)
    if prefs.genres:
        s += 2 if t.genre in prefs.genres else -0.5
    if any(a.lower() in t.artist.lower() for a in prefs.artists if a.strip()):
        s += 3
    if t.key in saved:
        s += 0.5          # a gentle nod to favourites, not a loop
    if prefs.discovery == "familiar":
        s += 1 if t.familiar else -0.5
    elif prefs.discovery == "new":
        s += 1.2 if not t.familiar else 0
    if calm and t.energy >= 5:
        s -= 1.5
    return s


def _jitter(seed: str, key: str) -> float:
    return int(hashlib.sha256(f"{seed}:{key}".encode()).hexdigest()[:6], 16) / 0xFFFFFF


def rank(feeling: str | None, tags: list[str], prefs: MusicPrefs, *, saved: set[str] = frozenset(),
         skipped: set[str] = frozenset(), recent: set[str] = frozenset(), hour: int | None = None, seed: str = "",
         focus: str | None = None) -> list[Track]:
    w = {focus: 5} if focus else weights(feeling, tags, prefs, hour)
    calm = bool(set(tags or []) & {"overwhelmed", "anxious", "tired"}) or (feeling in LOW and prefs.mood_goal != "lift")
    pool = [t for t in TRACKS if allowed(t, prefs) and t.key not in skipped and (not focus or focus in t.moods)]
    fresh = [t for t in pool if t.key not in recent]
    if len(fresh) >= 8:   # avoid repeats, unless the person's filters leave too little
        pool = fresh
    return sorted(pool, key=lambda t: score(t, w, prefs, saved, calm) + _jitter(seed, t.key) * 1.2, reverse=True)


def pick(ranked: list[Track], n: int = 7, per_artist: int = 2) -> list[Track]:
    out, per = [], Counter()
    for t in ranked:
        a = primary_artist(t)
        if per[a] >= per_artist:
            continue
        out.append(t)
        per[a] += 1
        if len(out) == n:
            break
    return out


def headline(feeling: str | None, tags: list[str], prefs: MusicPrefs, hour: int | None, tracks: list[Track]) -> dict:
    tags = set(tags or [])
    if feeling in LOW:
        key = "lift" if prefs.mood_goal == "lift" else "match" if prefs.mood_goal == "match" else "calm"
    elif tags & {"overwhelmed", "anxious", "tired"}:
        key = "calm"
    elif feeling in ("great", "good") or "energetic" in tags:
        key = "bright"
    elif part_of_day(hour) == "evening":
        key = "evening"
    else:
        key = "calm"
    line, title = HEADLINES[key]
    genres = [GENRES[g] for g, _ in Counter(t.genre for t in tracks).most_common(3)]
    desc = "A personalised mix of " + (", ".join(genres[:-1]) + " and " + genres[-1] if len(genres) > 1 else genres[0] if genres else "music") + "."
    mood = Counter(m for t in tracks for m in t.moods).most_common(1)
    return {"line": line, "title": title, "description": desc, "mood": mood[0][0] if mood else None}


def track_out(t: Track, saved: set[str] = frozenset()) -> dict:
    return {"key": t.key, "title": t.title, "artist": t.artist, "genre": GENRES[t.genre], "genre_key": t.genre,
            "moods": [CATEGORIES[m]["chip"] for m in t.moods], "mood_keys": list(t.moods), "language": t.language,
            "explicit": t.explicit, "links": t.links(), "artwork_url": None, "saved": t.key in saved}


def get(key: str) -> Track | None:
    return BY_KEY.get(key)
