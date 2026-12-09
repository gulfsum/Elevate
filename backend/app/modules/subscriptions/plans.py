"""Plan catalog and entitlements. Prices are HYPOTHESES from the product brief (AED), to be
validated with market testing. Annual = 10x monthly (two months free), also a hypothesis.

Safety features are deliberately absent from this table: they are never gated.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Plan:
    key: str
    name: str
    monthly_aed: int
    annual_aed: int
    features: list[str] = field(default_factory=list)
    limits: dict = field(default_factory=dict)


PLANS: dict[str, Plan] = {
    "free": Plan(
        "free", "Free", 0, 0,
        ["Wellness dashboard", "One daily check-in", "Introductory screenings (PHQ-9, GAD-7, WHO-5 when licensed)",
         "Basic educational content", "Basic progress tracking", "Crisis and safety resources, always"],
        {"checkins_per_day": 1, "companion_messages_per_month": 0, "programme_max_weeks": 0,
         "instruments": {"phq9", "gad7", "who5"}, "reflective_modules": False, "guided_journaling": False,
         "weekly_report": False, "monthly_report": False, "library_tier": "free", "ai_insights": False},
    ),
    "premium": Plan(
        "premium", "Premium", 49, 490,
        ["Everything in Free", "Extended screenings and reflective modules", "Personalised 4 to 12 week programmes",
         "AI companion (300 messages a month)", "Guided journaling", "Weekly progress reports", "Expanded library"],
        {"checkins_per_day": 10, "companion_messages_per_month": 300, "programme_max_weeks": 12,
         "instruments": {"phq9", "gad7", "who5", "rses", "pcl5"}, "reflective_modules": True, "guided_journaling": True,
         "weekly_report": True, "monthly_report": False, "library_tier": "premium", "ai_insights": False},
    ),
    "elite": Plan(
        "elite", "Elite", 99, 990,
        ["Everything in Premium", "24 week long-term programmes", "AI companion (1,000 messages a month)",
         "Comprehensive analytics and AI-written insights", "Personal goal planning", "Monthly wellness reports"],
        {"checkins_per_day": 10, "companion_messages_per_month": 1000, "programme_max_weeks": 24,
         "instruments": {"phq9", "gad7", "who5", "rses", "pcl5"}, "reflective_modules": True, "guided_journaling": True,
         "weekly_report": True, "monthly_report": True, "library_tier": "elite", "ai_insights": True},
    ),
}

TIER_ORDER = {"free": 0, "premium": 1, "elite": 2}


def plan_limits(plan_key: str) -> dict:
    return PLANS.get(plan_key, PLANS["free"]).limits


def public_catalog() -> list[dict]:
    return [
        {"key": p.key, "name": p.name, "monthly_aed": p.monthly_aed, "annual_aed": p.annual_aed, "features": p.features,
         "pricing_note": "Introductory pricing under test." if p.monthly_aed else None}
        for p in PLANS.values()
    ]
