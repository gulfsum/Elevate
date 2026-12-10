"""Structure of an authored EUNOIA pathway.

Every core session follows the EUNOIA Session Method:
Understand → Recognize → Learn → Practice → Apply → Reflect → Carry Forward.
"""
from dataclasses import dataclass, field

METHOD = ("understand", "recognize", "learn", "practice", "apply", "reflect", "carry_forward")
METHOD_LABEL = {"understand": "Understand", "recognize": "Recognize", "learn": "Learn", "practice": "Practice",
                "apply": "Apply", "reflect": "Reflect", "carry_forward": "Carry forward"}
CONTENT_VERSION = "1.0"
LANGUAGE = "en"
AUDIENCE = "Adults 18+, self-guided wellbeing"


@dataclass(frozen=True)
class Outside:
    """Life Outside the Screen: one optional real-world activity and an optional reflection."""
    title: str
    activity: str
    why: str
    reflect: str


@dataclass(frozen=True)
class Session:
    id: str
    week: int
    title: str
    objective: str            # weekly objective
    intro: str
    learn: list[str]          # "What you'll learn"
    understand: str           # the explanation
    recognize: str            # helping the person notice this in their own life
    examples: list[str]       # guided examples for Recognize
    recognize_prompt: str     # optional question
    technique: str            # evidence registry id
    how: str                  # Learn: how the technique works
    practice: list[str]       # guided exercise steps
    minutes: int
    short: list[str]          # the 5-minute version (technique + practice only)
    apply: str                # practical application this week
    reflect: str              # optional reflection question
    carry: str                # one line to carry forward
    closing: str              # gentle closing
    outside: Outside
    review_lead: str          # the week-specific question that opens the weekly reflection
    practice_alt: str | None = None   # outward-focused alternative when a practice involves the body


@dataclass(frozen=True)
class Pathway:
    key: str
    letter: str
    name: str
    short: str
    objective: str
    for_whom: str
    expect: str
    boundary: str             # what this pathway is not
    sessions: list[Session]
    professional_note: str | None = None
    techniques: list[str] = field(default_factory=list)

    @property
    def weeks(self) -> int:
        return len(self.sessions)
