"""Turns a month of real records into Wrapped metrics and story slides.

Every number comes from a stored record. Missing data means the slide is left out, never estimated.
Listening statistics are only shown if a connected provider supplied them; recommended and saved songs are
always labelled as what they are. Music identities are playful labels, not personality or clinical claims.
Moods are shown as counts of check-ins: no scores, no "better/worse" verdicts.
"""
from collections import Counter
from dataclasses import dataclass, field

FEELING_LABELS = {"great": "Great", "good": "Good", "okay": "Okay", "not_great": "Not great", "struggling": "Hard"}
FEELING_ORDER = ["great", "good", "okay", "not_great", "struggling"]

IDENTITIES = {
    "quiet_evenings": ("THE NIGHT DRIVE SOUL", "late-night sounds"),
    "nostalgia": ("THE NOSTALGIC DREAMER", "songs that bring memories back"),
    "rnb": ("THE R&B ROMANTIC", "smooth R&B"),
    "indie": ("THE INDIE EXPLORER", "indie finds and new sounds"),
    "main_character": ("THE MAIN CHARACTER", "big, bright energy"),
    "peaceful_morning": ("THE PEACE SEEKER", "calm, gentle sounds"),
    "deep_reflection": ("THE DEEP THINKER", "thoughtful, reflective songs"),
    "arabic_soul": ("THE TARAB HEART", "timeless Arabic voices"),
    "hope": ("THE HOPEFUL HEART", "uplifting anthems"),
    "confidence": ("THE MAIN CHARACTER", "songs that make you feel unstoppable"),
}
# Sensitive slides can be viewed but never turned into share cards.
SENSITIVE = {"moods", "themes", "reflection", "journal"}

THEME_WORDS = {"tired": "rest", "anxious": "worry", "overwhelmed": "a full plate", "lonely": "connection", "energetic": "energy",
               "unmotivated": "motivation", "grateful": "gratitude", "work": "work", "family": "family", "sleep": "sleep"}


@dataclass
class WrappedInput:
    month: str
    month_label: str
    sources: dict
    mood: list[dict] = field(default_factory=list)            # {date, feeling, tags}
    journal_count: int = 0
    activities: list[dict] = field(default_factory=list)      # {title, category, category_label, rating}
    saved_tracks: list[dict] = field(default_factory=list)    # saved this month: {title, artist, genre_key, genre, mood_keys}
    all_saved_tracks: list[dict] = field(default_factory=list)
    recommended_moods: list[str] = field(default_factory=list)  # mood keys of the month's daily playlists
    recommended_count: int = 0
    music_prefs: dict | None = None
    listening: dict | None = None                             # only from a provider; never estimated
    favourite_thought: str | None = None
    comfort_revisits: list[dict] = field(default_factory=list)  # {category}
    goals_done: list[str] = field(default_factory=list)
    goals_active: list[str] = field(default_factory=list)
    milestones: list[str] = field(default_factory=list)
    activity_interests: list[str] = field(default_factory=list)


def _n(k: int, one: str, many: str | None = None) -> str:
    return f"{k} {one if k == 1 else (many or one + 's')}"


def music_identity(tracks: list[dict], recommended_moods: list[str], prefs: dict | None) -> dict | None:
    basis = "saved songs"
    if len(tracks) < 3:
        if not recommended_moods:
            return None
        basis = "playlists"
    c = Counter()
    for t in tracks:
        c.update(t.get("mood_keys", []))
        if t.get("genre_key") in ("rnb", "indie"):
            c[t["genre_key"]] += 1.5
    if basis == "playlists":
        c.update(recommended_moods)
    if prefs and prefs.get("discovery") == "new":
        c["indie"] += 1
    key = c.most_common(1)[0][0]
    title, flavour = IDENTITIES.get(key, IDENTITIES["peaceful_morning"])
    genres = [g for g, _ in Counter(t["genre"] for t in tracks).most_common(2)]
    told = f"Your {basis} tell a story of " + (" and ".join(genres) + ", with " if genres else "") + flavour + "."
    return {"title": title, "description": told, "basis": basis, "note": "A playful music identity, not a personality test."}


def build(d: WrappedInput) -> tuple[dict, list[dict]]:
    s = d.sources
    m: dict = {"month": d.month, "month_label": d.month_label}
    month_name = d.month_label.split()[0]

    if s.get("mood") and d.mood:
        days = sorted({x["date"] for x in d.mood})
        dist = Counter(x["feeling"] for x in d.mood if x.get("feeling"))
        weeks: dict[int, Counter] = {}
        for x in d.mood:
            w = min(5, (int(x["date"][8:10]) - 1) // 7 + 1)
            weeks.setdefault(w, Counter())[x["feeling"]] += 1
        tags = Counter(t for x in d.mood for t in (x.get("tags") or []))
        m.update({"checkin_days": len(days),
                  "mood_distribution": [{"key": k, "label": FEELING_LABELS[k], "count": dist.get(k, 0)} for k in FEELING_ORDER],
                  "top_mood": FEELING_LABELS[dist.most_common(1)[0][0]] if dist else None,
                  "mood_by_week": [{"week": w, **{k: weeks[w].get(k, 0) for k in FEELING_ORDER}} for w in sorted(weeks)],
                  "mood_timeline": [{"date": x["date"], "feeling": x["feeling"]} for x in sorted(d.mood, key=lambda y: y["date"])],
                  "themes": [THEME_WORDS.get(t, t) for t, c in tags.most_common(3) if c >= 2]})
    if s.get("journal"):
        m["journal_entries"] = d.journal_count
    if s.get("activities") and d.activities:
        cats = Counter(a["category_label"] for a in d.activities)
        m.update({"activities_completed": len(d.activities), "favourite_activity_category": cats.most_common(1)[0][0]})
    if s.get("music"):
        artists = Counter(t["artist"].split(" feat.")[0] for t in d.saved_tracks)
        m.update({"songs_saved": len(d.saved_tracks), "songs_recommended": d.recommended_count,
                  "top_saved_artist": artists.most_common(1)[0][0] if artists else None,
                  "favourite_artists": [a for a, _ in Counter(t["artist"].split(" feat.")[0] for t in d.all_saved_tracks).most_common(3)],
                  "favourite_genres": [g for g, _ in Counter(t["genre"] for t in d.all_saved_tracks).most_common(3)],
                  "top_saved_songs": [f"{t['artist']} — {t['title']}" for t in d.saved_tracks[:5]],
                  "musical_moods": [k for k, _ in Counter(d.recommended_moods).most_common(3)],
                  "discovery": (d.music_prefs or {}).get("discovery"),
                  "listening": d.listening,  # None unless a provider supplied verified stats
                  "identity": music_identity(d.all_saved_tracks or d.saved_tracks, d.recommended_moods, d.music_prefs)})
    if s.get("thoughts") and d.favourite_thought:
        m["favourite_quote"] = {"text": d.favourite_thought, "source": "An original EUNOIA reflection"}
    if s.get("comfort") and d.comfort_revisits:
        m["comfort_revisited"] = len(d.comfort_revisits)
        m["places_revisited"] = sum(1 for r in d.comfort_revisits if r["category"] == "places")
    if s.get("goals"):
        m.update({"goals_completed": d.goals_done[:5], "goals_in_progress": len(d.goals_active)})
        m["milestones"] = d.milestones[:5]

    # ---- Slides: one headline, one stat, minimal words. Built only from metrics that exist. ----
    slides: list[dict] = [{"key": "intro", "eyebrow": f"EUNOIA WRAPPED · {d.month_label.upper()}", "headline": "Your EUNOIA Wrapped.",
                           "stat": None, "sub": f"Look at everything {month_name} held for you.", "visual": "dawn"}]
    if m.get("checkin_days"):
        slides.append({"key": "checkins", "eyebrow": "You showed up for yourself", "headline": _n(m["checkin_days"], "day"),
                       "sub": "You checked in with yourself this month.", "visual": "hills"})
    if m.get("mood_distribution"):
        slides.append({"key": "moods", "eyebrow": "Your month in moods", "headline": f"Mostly “{m['top_mood']}”" if m.get("top_mood") else "Your moods",
                       "sub": "Every feeling counted. This is a picture of your check-ins, not a score.", "visual": "chart",
                       "chart": m["mood_distribution"]})
    if m.get("themes"):
        slides.append({"key": "themes", "eyebrow": "What was on your mind", "headline": " · ".join(m["themes"]),
                       "sub": "Words that came up more than once in your check-ins. Only a gentle reading.", "visual": "mist"})
    if m.get("journal_entries"):
        slides.append({"key": "journal", "eyebrow": "Your words", "headline": _n(m["journal_entries"], "reflection"),
                       "sub": "You gave yourself space to write.", "visual": "paper"})
    if m.get("activities_completed"):
        slides.append({"key": "activities", "eyebrow": "You made time for yourself", "headline": _n(m["activities_completed"], "time"),
                       "sub": f"Your favourite kind: {m['favourite_activity_category'].lower()}.", "visual": "sun"})
    ident = m.get("identity")
    if ident:
        slides.append({"key": "music", "eyebrow": "Your musical personality", "headline": ident["title"], "sub": ident["description"],
                       "visual": "vinyl", "detail": {"top_artist": m.get("top_saved_artist"), "saved": m.get("songs_saved"),
                                                      "recommended": m.get("songs_recommended"),
                                                      "listening": "Listening stats appear only with a connected music account."
                                                      if not m.get("listening") else None}})
    if m.get("favourite_quote"):
        slides.append({"key": "quote", "eyebrow": "The thought you kept", "headline": f"“{m['favourite_quote']['text']}”",
                       "sub": m["favourite_quote"]["source"], "visual": "ivory"})
    wins = []
    if m.get("activities_completed"):
        wins.append(f"You made time for yourself {_n(m['activities_completed'], 'time')}.")
    if m.get("journal_entries"):
        wins.append(f"You wrote {_n(m['journal_entries'], 'personal reflection')}.")
    if m.get("places_revisited"):
        wins.append(f"You revisited {_n(m['places_revisited'], 'place')} that make you happy.")
    elif m.get("comfort_revisited"):
        wins.append(f"You came back to {_n(m['comfort_revisited'], 'thing')} from your comfort list.")
    for g in m.get("goals_completed", [])[:2]:
        wins.append(f"You completed a goal: “{g}”.")
    if not m.get("goals_completed") and m.get("goals_in_progress"):
        wins.append(f"You kept {_n(m['goals_in_progress'], 'goal')} going.")
    for ms in m.get("milestones", [])[:2]:
        wins.append(ms)
    m["little_wins"] = wins
    if wins:
        slides.append({"key": "wins", "eyebrow": "Your little wins", "headline": "Small things, really yours.", "list": wins[:4], "visual": "leaves"})

    # Reflection: warm, honest, no claims of progress.
    bits = []
    if m.get("activities_completed"):
        bits.append("you made time for yourself")
    if m.get("journal_entries"):
        bits.append("gave yourself space to reflect")
    if m.get("comfort_revisited"):
        bits.append("came back to the little things you love")
    if m.get("songs_saved"):
        bits.append("found a few songs worth keeping")
    hard = sum(1 for x in d.mood if x.get("feeling") in ("not_great", "struggling")) if s.get("mood") else 0
    text = f"{month_name} was a month of small steps."
    if bits:
        text += " You " + (", ".join(bits[:-1]) + " and " + bits[-1] if len(bits) > 1 else bits[0]) + "."
    text += (" Not every day was easy, and it didn't need to be perfect." if hard else " Whatever it held, it was yours.")
    m["reflection"] = text
    slides.append({"key": "reflection", "eyebrow": "Your personal reflection", "headline": f"A month of being you.", "sub": text, "visual": "dusk"})

    # Next month: three optional intentions, from what they've told us they like. Never imposed.
    ints = []
    for g in d.goals_active[:1]:
        ints.append(f"Keep going with “{g}”, if it still feels right.")
    interest_lines = {"outside": "Spend a little more time outdoors.", "connection": "Make more time for people you love.",
                      "solo_adventure": "Explore somewhere new.", "pleasures": "Make room for a simple pleasure each week.",
                      "growth": "Learn one small new thing.", "relax": "Protect a little quiet time.", "movement": "Move in a way that feels good."}
    for i in d.activity_interests:
        if i in interest_lines and len(ints) < 3:
            ints.append(interest_lines[i])
    if m.get("favourite_activity_category") and len(ints) < 3:
        ints.append(f"More of what you enjoyed: {m['favourite_activity_category'].lower()}.")
    for fallback in ("Explore somewhere new.", "Make more time for people you love.", "Spend more time outdoors."):
        if len(ints) < 3 and fallback not in ints:
            ints.append(fallback)
    m["next_month"] = ints[:3]
    slides.append({"key": "next", "eyebrow": "Your next month", "headline": "Here's to your next chapter.", "list": m["next_month"],
                   "sub": "Only if they feel right. You can ignore all of them.", "visual": "horizon"})
    for sl in slides:
        sl["shareable"] = sl["key"] not in SENSITIVE
    return m, slides
