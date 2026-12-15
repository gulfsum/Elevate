"""Twin compatibility: shared DECLARED interests only.

Inputs are two Twin profiles (dicts of declared interests), nothing else. The score is a weighted overlap of
interests both people listed and is labelled "Shared-interest compatibility". It says nothing about psychological
or relationship compatibility. Gender rules are eligibility filters only, never a score input.
"""
import math
from dataclasses import dataclass

# Weights are configurable (settings.twin_weights may override). Groups -> profile fields.
DEFAULT_WEIGHTS = {"music": 0.30, "hobbies": 0.25, "activities": 0.20, "entertainment": 0.15, "lifestyle": 0.10}
GROUPS = {"music": ("genres", "artists", "songs"), "hobbies": ("hobbies", "general"), "activities": ("activities", "social"),
          "entertainment": ("movies",), "lifestyle": ("places", "languages")}
INTEREST_FIELDS = tuple(f for fs in GROUPS.values() for f in fs)

GENDERS = ("woman", "man", "nonbinary", "undisclosed", "self_describe")
DISCOVER_GROUPS = {"women": "woman", "men": "man", "nonbinary": "nonbinary"}

CITIES = {
    "abu_dhabi": ("Abu Dhabi", "AE", 24.4539, 54.3773), "dubai": ("Dubai", "AE", 25.2048, 55.2708),
    "sharjah": ("Sharjah", "AE", 25.3463, 55.4209), "al_ain": ("Al Ain", "AE", 24.2075, 55.7447),
    "ajman": ("Ajman", "AE", 25.4052, 55.5136), "ras_al_khaimah": ("Ras Al Khaimah", "AE", 25.8007, 55.9762),
    "fujairah": ("Fujairah", "AE", 25.1288, 56.3265), "doha": ("Doha", "QA", 25.2854, 51.5310),
    "riyadh": ("Riyadh", "SA", 24.7136, 46.6753), "jeddah": ("Jeddah", "SA", 21.4858, 39.1925),
    "muscat": ("Muscat", "OM", 23.5880, 58.3829), "manama": ("Manama", "BH", 26.2285, 50.5860),
    "kuwait_city": ("Kuwait City", "KW", 29.3759, 47.9774), "cairo": ("Cairo", "EG", 30.0444, 31.2357),
    "beirut": ("Beirut", "LB", 33.8938, 35.5018), "amman": ("Amman", "JO", 31.9454, 35.9284),
    "london": ("London", "GB", 51.5072, -0.1276), "paris": ("Paris", "FR", 48.8566, 2.3522),
    "new_york": ("New York", "US", 40.7128, -74.0060), "los_angeles": ("Los Angeles", "US", 34.0522, -118.2437),
    "toronto": ("Toronto", "CA", 43.6532, -79.3832), "sydney": ("Sydney", "AU", -33.8688, 151.2093),
}


def city_label(key: str | None) -> str | None:
    return CITIES[key][0] if key in CITIES else None


def nearest_city(lat: float, lon: float, max_km: float = 80) -> str | None:
    """Coordinates in, a city key out. The caller must not store or log the coordinates."""
    def km(a: tuple, b: tuple) -> float:
        la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
        h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
        return 6371 * 2 * math.asin(math.sqrt(h))
    best = min(CITIES, key=lambda k: km((lat, lon), CITIES[k][2:]))
    return best if km((lat, lon), CITIES[best][2:]) <= max_km else None


def wants(discover: list[str], gender: str) -> bool:
    """Does a person with this `discover` setting want to discover someone of `gender`?
    Undisclosed and self-described people are only shown to those who chose Everyone."""
    if "everyone" in discover:
        return True
    return any(DISCOVER_GROUPS.get(g) == gender for g in discover)


def mutually_compatible(a: dict, b: dict) -> bool:
    return wants(a["discover"], b["gender"]) and wants(b["discover"], a["gender"])


def _norm(xs) -> set[str]:  # noqa: ANN001
    return {str(x).strip().lower() for x in (xs or []) if str(x).strip()}


@dataclass
class Score:
    percent: int
    shared: list[str]            # display strings, from items both declared (original casing from the other person)
    groups: dict[str, float]


def compatibility(mine: dict, theirs: dict, weights: dict[str, float] | None = None, visible: dict | None = None) -> Score:
    """Weighted overlap over interest groups both people filled in. `visible` limits which of THEIR fields can be
    shown as shared items (hidden fields still never leak, because they are not listed)."""
    w = weights or DEFAULT_WEIGHTS
    total = got = 0.0
    shared: list[str] = []
    per: dict[str, float] = {}
    for g, fields in GROUPS.items():
        a = set().union(*(_norm(mine.get(f)) for f in fields))
        tv = [f for f in fields if (visible is None or visible.get(f, True))]
        b = set().union(*(_norm(theirs.get(f)) for f in tv)) if tv else set()
        if not a or not b:
            continue
        inter = a & b
        # Overlap relative to the smaller list, so someone with a short list isn't penalised.
        frac = len(inter) / min(len(a), len(b))
        per[g] = round(frac, 3)
        total += w[g]
        got += w[g] * frac
        for f in tv:
            for x in theirs.get(f) or []:
                if str(x).strip().lower() in inter and x not in shared:
                    shared.append(x)
    pct = round(100 * got / total) if total else 0
    return Score(percent=pct, shared=shared[:12], groups=per)


def headline(shared: list[str]) -> str:
    s = {x.lower() for x in shared}
    if s & {"coffee shops", "sunsets", "beach mornings", "cooking", "reading", "walks"}:
        return "Looks like you both appreciate the little things."
    if len(shared) >= 6:
        return "You two have a lot in common."
    return "A few things in common is a lovely place to start."
