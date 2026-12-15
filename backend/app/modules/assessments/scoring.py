"""Pure scoring functions. No I/O, fully unit-tested (tests/test_scoring.py)."""
from app.modules.assessments.instruments import Instrument
from app.modules.assessments.reflective import ReflectiveModule

DISCLAIMER = ("This is a screening result, not a diagnosis. Only a qualified health professional can diagnose a mental "
              "health condition. Scores describe how you answered at one point in time.")


def item_value(inst: Instrument, item_key: str, raw: int) -> int:
    """Map a stored option value to its scored value, applying reverse scoring."""
    max_v = max(o.value for o in inst.options)
    min_v = min(o.value for o in inst.options)
    item = next(i for i in inst.items if i.key == item_key)
    if raw not in {o.value for o in inst.options}:
        raise ValueError(f"Invalid answer {raw} for {item_key}")
    # RSES options already encode positive-direction values; reverse items flip within the range.
    return (max_v + min_v - raw) if item.reverse else raw


def score_instrument(inst: Instrument, answers: dict[str, int | None]) -> dict:
    missing = [i.key for i in inst.items if answers.get(i.key) is None]
    flags: list[str] = []
    for i in inst.items:
        if i.safety_item and (answers.get(i.key) or 0) > 0:
            flags.append("safety_item_positive")
    result: dict = {"instrument": inst.key, "validated": True, "complete": not missing, "missing_items": missing,
                    "flags": flags, "disclaimer": DISCLAIMER, "timeframe": inst.timeframe}
    max_total = len(inst.items) * max(o.value for o in inst.options)
    result["max_score"] = max_total
    if missing:
        # Validated scoring rules assume complete data; we don't prorate or guess.
        result.update(total=None, band=None, band_description=None, subscales={},
                      note="Some questions were skipped, so a validated total score can't be calculated.")
        return result
    values = {k: item_value(inst, k, answers[k]) for k in (i.key for i in inst.items)}
    total = sum(values.values())
    band = next((b for b in inst.bands if b.min <= total <= b.max), None)
    result.update(total=total, band=band.label if band else None, band_description=band.description if band else None,
                  subscales={name: sum(values[k] for k in keys) for name, keys in inst.subscales.items()})
    if inst.key == "phq9":
        # Functional/elevated-risk notes used by programme recommendation.
        result["recommend_professional"] = total >= 15 or "safety_item_positive" in flags
    elif inst.key == "gad7":
        result["recommend_professional"] = total >= 15
    elif inst.key == "pcl5":
        result["recommend_professional"] = total >= 31
    else:
        result["recommend_professional"] = False
    return result


def score_reflective(mod: ReflectiveModule, answers: dict[str, int | None]) -> dict:
    themes: dict[str, list[int]] = {}
    protective: set[str] = set()
    for it in mod.items:
        v = answers.get(it.key)
        if it.protective:
            protective.add(it.theme)
        if v is not None:
            themes.setdefault(it.theme, []).append(v)
    patterns, strengths, low_endorsement = [], [], []
    for theme, vals in themes.items():
        avg = sum(vals) / len(vals)
        entry = {"theme": theme, "label": mod.themes.get(theme, theme)}
        if theme in protective:
            if avg >= 3:
                strengths.append(entry)
            elif avg <= 1:
                low_endorsement.append(entry)
        elif avg >= 3:
            patterns.append(entry)
    return {
        "module": mod.key, "validated": False, "complete": all(answers.get(i.key) is not None for i in mod.items),
        "patterns_to_explore": patterns, "strengths": strengths,
        "protective_areas_to_build": low_endorsement,
        "note": "Reflective questions written for Project Elevate. They are not a validated measure and do not produce "
                "a score or diagnosis. Themes reflect what you told us you experience often.",
    }
