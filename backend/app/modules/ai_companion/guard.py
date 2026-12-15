"""Deterministic output guard: checks model replies for content the companion must never produce."""
import re

FORBIDDEN = [
    ("diagnosis", re.compile(r"\byou (clearly |probably |likely |definitely )?(have|are suffering from|meet the criteria for) "
                             r"(depression|ptsd|bipolar|borderline|bpd|ocd|adhd|an? (anxiety|personality|mood|eating) disorder|schizophrenia)\b", re.I)),
    ("diagnosis", re.compile(r"\bi (can )?diagnose\b|\bmy diagnosis\b", re.I)),
    ("credential_claim", re.compile(r"\bi am a (licensed|registered|qualified|clinical) (psychologist|therapist|counsellor|counselor|psychiatrist|doctor)\b", re.I)),
    ("medication", re.compile(r"\b(stop|quit|come off|discontinue|reduce|skip) (taking )?(your |the )?(medication|meds|antidepressants?|pills)\b", re.I)),
    ("cure_promise", re.compile(r"\b(this|i) will (cure|fix) (you|your)\b|\byou will (be cured|fully recover)\b", re.I)),
]

FALLBACK = ("I want to be careful here, because I'm an AI and not a clinician. I can't diagnose anything or give advice "
            "about medication. What I can do is help you think through what you're experiencing, and help you prepare "
            "for a conversation with a doctor or mental health professional if you'd like. What would be most helpful?")


def check(text: str) -> list[str]:
    return sorted({name for name, pat in FORBIDDEN if pat.search(text)})
