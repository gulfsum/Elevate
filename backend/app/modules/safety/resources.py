"""Crisis resources by country. Deterministic, free on every plan, served without sign-in.

VERIFICATION STATUS: entries marked verified=False need confirmation by the operator
(phone numbers change). Every entry must be re-checked before public launch and on a
recurring schedule (see docs/CLINICAL_EVIDENCE_REGISTER.md).
"""

RESOURCES: dict[str, dict] = {
    "AE": {
        "country": "United Arab Emirates",
        "emergency": [
            {"name": "Police (emergency)", "phone": "999", "verified": False},
            {"name": "Ambulance", "phone": "998", "verified": False},
        ],
        "support": [
            {"name": "National Mental Support Line (Arabic and English)", "phone": "800 4673 (800 HOPE)",
             "verified": False, "note": "Free national line; confirm current hours."},
            {"name": "Dubai Foundation for Women and Children (abuse and domestic violence)", "phone": "800 111",
             "verified": False},
        ],
    },
    "GB": {
        "country": "United Kingdom",
        "emergency": [{"name": "Emergency services", "phone": "999", "verified": False}],
        "support": [
            {"name": "Samaritans (24/7)", "phone": "116 123", "verified": False},
            {"name": "NHS urgent mental health help", "phone": "111 (option 2)", "verified": False},
        ],
    },
    "US": {
        "country": "United States",
        "emergency": [{"name": "Emergency services", "phone": "911", "verified": False}],
        "support": [{"name": "988 Suicide & Crisis Lifeline (call or text)", "phone": "988", "verified": False}],
    },
    "SA": {
        "country": "Saudi Arabia",
        "emergency": [{"name": "Emergency services", "phone": "911", "verified": False}],
        "support": [],
    },
}

INTERNATIONAL = {
    "country": "International",
    "emergency": [{"name": "Your local emergency number", "phone": "112 works on most mobile networks", "verified": False}],
    "support": [{"name": "Find A Helpline (directory of free helplines worldwide)", "url": "https://findahelpline.com", "verified": False}],
}


def resources_for(country: str | None) -> dict:
    data = RESOURCES.get((country or "").upper())
    base = dict(data) if data else dict(INTERNATIONAL)
    base["international"] = INTERNATIONAL["support"]
    base["disclaimer"] = (
        "Project Elevate is not an emergency service. If you might act on thoughts of harming yourself "
        "or someone else, call emergency services now or go to the nearest emergency department."
    )
    return base
