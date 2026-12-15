"""Cycle estimates. Pure functions, unit-tested (tests/test_cycle.py).

Every output is an ESTIMATE from the person's own history. It is not medically precise, not suitable for
contraception or fertility decisions, and never used to explain or diagnose mood or mental health.
"""
from dataclasses import dataclass
from datetime import date, timedelta
from statistics import median

DISCLAIMER = ("These are estimates based only on what you've logged. Cycles naturally vary, so predictions can be off, "
              "and they aren't suitable for contraception or medical decisions.")
MIN_CYCLE, MAX_CYCLE = 15, 60


@dataclass
class Period:
    start: date
    end: date | None = None


def cycle_lengths(periods: list[Period]) -> list[int]:
    starts = sorted(p.start for p in periods)
    return [(b - a).days for a, b in zip(starts, starts[1:]) if MIN_CYCLE <= (b - a).days <= MAX_CYCLE]


def estimates(periods: list[Period], today: date, typical_cycle: int = 28, typical_period: int = 5) -> dict:
    if not periods:
        return {"has_data": False, "disclaimer": DISCLAIMER}
    ps = sorted(periods, key=lambda p: p.start)
    lengths = cycle_lengths(ps)[-6:]
    cycle = round(median(lengths)) if lengths else typical_cycle
    durations = [(p.end - p.start).days + 1 for p in ps if p.end and 1 <= (p.end - p.start).days + 1 <= 14][-6:]
    period_len = round(median(durations)) if durations else typical_period
    last = ps[-1]
    next_start = last.start + timedelta(days=cycle)
    late_by = (today - next_start).days if today > next_start else 0
    day_in_cycle = (today - last.start).days + 1
    in_period = last.end is None and day_in_cycle <= 10 or (last.end is not None and last.start <= today <= last.end)

    # Rough phase from the person's own average; ovulation is typically ~14 days before the next period.
    ovulation_day = cycle - 14
    if in_period or day_in_cycle <= period_len:
        phase = "menstrual"
    elif late_by:
        phase = "unknown"
    elif abs(day_in_cycle - ovulation_day) <= 1:
        phase = "ovulatory"
    elif day_in_cycle < ovulation_day:
        phase = "follicular"
    else:
        phase = "luteal"
    variability = (max(lengths) - min(lengths)) if len(lengths) >= 2 else None
    return {
        "has_data": True, "average_cycle_length": cycle, "average_period_length": period_len,
        "based_on_cycles": len(lengths), "last_period_start": last.start.isoformat(),
        "estimated_next_start": next_start.isoformat(), "days_until_next": max(0, (next_start - today).days),
        "late_by_days": late_by, "day_in_cycle": day_in_cycle if day_in_cycle <= cycle + 30 else None,
        "estimated_phase": phase, "phase_label": PHASES[phase],
        "irregular": variability is not None and variability > 7, "variability_days": variability,
        "confidence": "low" if len(lengths) < 3 or (variability or 0) > 7 else "moderate",
        "disclaimer": DISCLAIMER,
    }


PHASES = {
    "menstrual": "Period (estimated)", "follicular": "Follicular phase (estimated)", "ovulatory": "Around ovulation (estimated)",
    "luteal": "Luteal phase (estimated)", "unknown": "Your period may be later than estimated",
}
