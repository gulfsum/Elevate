"""Builds a monthly letter only from what the person recorded and allowed.

No invented memories, achievements or quotes. Every sentence is either:
- an observation: a count or a fact taken directly from their records (or their own words, quoted), or
- an interpretation: a gentle, clearly labelled reading of those records ("it seems…", "you know yourself best"), or
- a reflection: an original EUNOIA line that claims nothing about them.

Interpretations never diagnose, never claim healing or recovery, and a hard month is never framed as failure.
The output is structured (sections of typed paragraphs) so an LLM could later rewrite wording under the same
schema without being able to add facts.
"""
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from app.modules.safety import detector

STYLES = {"gentle": "Gentle and comforting", "reflective": "Deep and reflective", "poetic": "Poetic",
          "motivational": "Motivational", "honest": "Honest and straightforward"}
SOURCES = {"journal": "Journal entries", "mood": "Mood check-ins", "activities": "Activities you completed",
           "goals": "Your goals", "milestones": "Programme milestones and reflections", "comfort": "Your comfort list"}

TAG_WORDS = {"tired": "tiredness", "anxious": "worry", "overwhelmed": "feeling overwhelmed", "lonely": "loneliness",
             "unmotivated": "low motivation", "energetic": "energy", "calm": "calm", "grateful": "gratitude",
             "stressed": "stress", "hopeful": "hope", "sad": "sadness", "work": "work", "family": "family",
             "sleep": "sleep", "friends": "friends", "health": "health"}

OPENINGS = {
    "gentle": "Before another month begins, take a moment to appreciate the person who made it through this one.",
    "reflective": "A month is long enough to change a little and short enough not to notice. So let's notice, together, for a moment.",
    "poetic": "Another month has folded itself away, quietly, like a letter you didn't know you were writing.",
    "motivational": "You showed up for this month in your own way. Let's take a look at what that looked like.",
    "honest": "Here's a plain look back at your month, based only on what you chose to record.",
}
REMEMBER = {
    "gentle": "You don't have to earn rest, and you don't have to have everything figured out to be doing okay.",
    "reflective": "The days that felt like nothing were still part of something. Growth is rarely loud.",
    "poetic": "Even the quiet days carried you here. Not every season blooms, and every season counts.",
    "motivational": "Small steps are still steps. The person who took them is the same person who can take the next one.",
    "honest": "Some of this month was hard and some of it was good. Both are true, and neither one defines you.",
}
CLOSINGS = {
    "gentle": "You are not required to become a completely different person next month. You are allowed to continue becoming yourself, slowly, honestly and at your own pace.",
    "reflective": "Whatever next month holds, you'll meet it with everything this one taught you, even the parts you haven't put into words yet.",
    "poetic": "Let the next month arrive the way morning does: without asking you to be ready, only to be here.",
    "motivational": "Keep going at the pace that's yours. You've already proven you can.",
    "honest": "That's the month, as you recorded it. Take what's useful, leave the rest, and be kind to yourself on the way into the next one.",
}
EMPTY_LOOK_BACK = ("You didn't record much this month, and that's completely fine. "
                   "A quiet month in the app says nothing about how much you lived or felt.")


@dataclass
class MonthData:
    month: str                                   # YYYY-MM
    journal: list[dict] = field(default_factory=list)      # {id, date, title, kind, tags, excerpt}
    mood: list[dict] = field(default_factory=list)         # {id, date, feeling, tags}
    activities: list[dict] = field(default_factory=list)   # {id, date, title, rating}
    goals_done: list[dict] = field(default_factory=list)   # {id, title}
    goals_active: list[dict] = field(default_factory=list)
    milestones: list[dict] = field(default_factory=list)   # {id, text}
    comfort: list[dict] = field(default_factory=list)      # {id, title}


def month_label(month: str) -> str:
    y, m = map(int, month.split("-"))
    return date(y, m, 1).strftime("%B %Y")


def _p(text: str, kind: str = "observation") -> dict:
    return {"text": text, "kind": kind}


def _n(k: int, one: str, many: str | None = None) -> str:
    return f"{k} {one if k == 1 else (many or one + 's')}"


def _safe_quote(s: str | None, limit: int = 160) -> str | None:
    """A short quote of the person's own words, never one that tripped the safety layer."""
    if not s or detector.assess_text(s).level != "none":
        return None
    s = " ".join(s.split())
    if len(s) > limit:
        s = s[:limit].rsplit(" ", 1)[0] + "…"
    return s


def _fmt_day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B')}"


def build(data: MonthData, style: str = "gentle") -> dict:
    style = style if style in STYLES else "gentle"
    label = month_label(data.month)
    sections: list[dict] = []

    sections.append({"key": "opening", "heading": None, "paragraphs": [_p("Dear you,", "reflection"), _p(OPENINGS[style], "reflection")]})

    # LOOKING BACK — facts only.
    lb = []
    days_in = len({m["date"] for m in data.mood})
    counts = []
    if data.mood:
        counts.append(f"checked in on {_n(days_in, 'day')}")
    if data.journal:
        counts.append(f"wrote {_n(len(data.journal), 'journal entry', 'journal entries')}")
    if data.activities:
        counts.append(f"tried {_n(len(data.activities), 'small activity', 'small activities')}")
    if counts:
        lb.append(_p(f"In {label.split()[0]}, you " + (", ".join(counts[:-1]) + " and " + counts[-1] if len(counts) > 1 else counts[0]) + "."))
    quoted = 0
    for j in sorted(data.journal, key=lambda x: (x.get("kind") != "gratitude", x["date"])):
        q = _safe_quote(j.get("excerpt"))
        if q and quoted < 2:
            lead = "you wrote down something you were grateful for" if j.get("kind") == "gratitude" else "you wrote"
            lb.append(_p(f"On {_fmt_day(j['date'])}, {lead}: “{q}”"))
            quoted += 1
    if data.activities:
        liked = [a for a in data.activities if (a.get("rating") or 0) >= 4]
        pick = (liked or data.activities)[:2]
        lb.append(_p("You made time for " + " and ".join(f"“{a['title'].rstrip('.')}”" for a in pick)
                     + (", and you rated it highly." if liked and len(pick) == 1 else ", and you rated them highly." if liked else ".")))
    if not lb:
        lb.append(_p(EMPTY_LOOK_BACK, "reflection"))
    sections.append({"key": "looking_back", "heading": "Looking back", "paragraphs": lb})

    # WHAT YOU DISCOVERED — interpretations, labelled and humble.
    themes = Counter(t for j in data.journal for t in (j.get("tags") or []))
    themes.update(t for m in data.mood for t in (m.get("tags") or []))
    disc = []
    top = [t for t, c in themes.most_common(3) if c >= 2]
    if top:
        words = [TAG_WORDS.get(t, t.replace("_", " ")) for t in top]
        disc.append(_p("Looking at the words you used most, " + (", ".join(words[:-1]) + " and " + words[-1] if len(words) > 1 else words[0])
                       + " came up more than once. It seems these were on your mind this month.", "interpretation"))
    grat = [j for j in data.journal if j.get("kind") == "gratitude"]
    if len(grat) >= 2:
        disc.append(_p(f"You returned to gratitude {_n(len(grat), 'time')}. Perhaps noticing the good things matters to you, even on busier days.", "interpretation"))
    liked_cats = [a for a in data.activities if (a.get("rating") or 0) >= 4]
    if len(liked_cats) >= 2:
        disc.append(_p("The activities you rated highest might be worth keeping close next month.", "interpretation"))
    if disc:
        disc.append(_p("This is only one reading of your own notes. You know yourself best.", "reflection"))
        sections.append({"key": "discovered", "heading": "What you discovered", "paragraphs": disc})

    # LITTLE WINS — only real, recorded things.
    wins = []
    for g in data.goals_done[:3]:
        wins.append(_p(f"You completed a goal you set: “{g['title']}”."))
    for m in data.milestones[:3]:
        wins.append(_p(m["text"]))
    done = [a for a in data.activities]
    if len(done) >= 3:
        wins.append(_p(f"You followed through on {_n(len(done), 'small idea')} for your day."))
    if len(data.journal) >= 3:
        wins.append(_p(f"You gave yourself space to write {_n(len(data.journal), 'time')}."))
    for c in data.comfort[:1]:
        wins.append(_p(f"You added “{c['title']}” to your comfort list."))
    if wins:
        sections.append({"key": "little_wins", "heading": "Little wins", "paragraphs": wins})

    # WHAT WAS DIFFICULT — acknowledged, not exaggerated or minimised.
    hard = [m for m in data.mood if m.get("feeling") in ("not_great", "struggling")]
    diff = []
    if hard:
        diff.append(_p(f"There {'was' if len(hard) == 1 else 'were'} {_n(len(hard), 'day')} you marked as not great or hard."))
        hard_tags = Counter(t for m in hard for t in (m.get("tags") or []))
        if hard_tags:
            w = [TAG_WORDS.get(t, t) for t, _ in hard_tags.most_common(2)]
            diff.append(_p("On those days you mentioned " + " and ".join(w) + "."))
        diff.append(_p("Those days were real, and you got through them. A hard stretch is part of the month, not a verdict on it.", "reflection"))
    elif data.mood:
        diff.append(_p("You didn't mark any days as hard this month. If there were difficult moments you didn't write down, they count too.", "reflection"))
    if diff:
        sections.append({"key": "difficult", "heading": "What was difficult", "paragraphs": diff})

    sections.append({"key": "remember", "heading": "What you deserve to remember", "paragraphs": [_p(REMEMBER[style], "reflection")]})

    ahead = [_p("What are one or two small, realistic things you'd like to carry into next month? You can write them below.", "reflection")]
    if data.goals_active:
        ahead.insert(0, _p(f"You still have “{data.goals_active[0]['title']}” as a goal, if it still feels right."))
    sections.append({"key": "looking_ahead", "heading": "Looking ahead", "paragraphs": ahead})

    sections.append({"key": "closing", "heading": None, "paragraphs": [_p(CLOSINGS[style], "reflection"), _p("With care,\nEUNOIA", "reflection")]})

    return {"title": f"Your letter for {label}", "month_label": label, "style": style, "sections": sections, "intentions": ["", ""],
            "about": "Written only from what you chose to share. Facts come from your own records; anything marked as a reading "
                     "is a gentle interpretation, not a conclusion."}
