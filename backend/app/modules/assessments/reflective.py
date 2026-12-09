"""Reflective self-exploration modules.

THESE ARE NOT VALIDATED INSTRUMENTS. They were written for Project Elevate as prompts for
self-reflection, informed by concepts described in the clinical literature (e.g. CBT models of
rumination, self-compassion, emotion regulation). They produce descriptive themes, never scores,
bands, diagnoses or attachment "styles". They require clinical review before launch.

Each item is answered on a 5-point frequency scale. Each item belongs to a theme. A theme is
reported as "a pattern worth exploring" when the user's average answer for it is 'Often' or more,
and as "a possible strength" when protective items are endorsed often.
"""
from dataclasses import dataclass, field

from app.modules.assessments.instruments import Option

FREQ5 = [Option("Never", 0), Option("Rarely", 1), Option("Sometimes", 2), Option("Often", 3), Option("Very often", 4)]


@dataclass(frozen=True)
class RItem:
    key: str
    text: str
    theme: str
    protective: bool = False  # endorsing it indicates a strength


@dataclass(frozen=True)
class ReflectiveModule:
    key: str
    name: str
    category: str
    description: str
    items: list[RItem]
    themes: dict[str, str] = field(default_factory=dict)  # theme -> plain-language explanation
    options: list[Option] = field(default_factory=lambda: FREQ5)
    validated: bool = False
    version: str = "0.1-draft"


SELF_ESTEEM = ReflectiveModule(
    key="reflect_self_esteem", name="Self-perception patterns", category="self_esteem",
    description="Explore how you speak to yourself, compare yourself with others and handle mistakes.",
    items=[
        RItem("se_1", "When I make a mistake, I'm much harsher on myself than I would be on a friend.", "self_criticism"),
        RItem("se_2", "I find myself comparing my life or appearance with other people's.", "comparison"),
        RItem("se_3", "When someone compliments me, I brush it off or doubt they mean it.", "accepting_positives"),
        RItem("se_4", "I avoid trying new things because I'm afraid I'll fail.", "fear_of_failure"),
        RItem("se_5", "I say yes to things I don't want to do so that others won't be disappointed.", "people_pleasing"),
        RItem("se_6", "I find it hard to say no or to tell people when something isn't okay for me.", "boundaries"),
        RItem("se_7", "I feel that I'm not good enough, even when things are going well.", "inadequacy"),
        RItem("se_8", "I worry a lot about what other people think of me.", "fear_of_judgment"),
        RItem("se_9", "I can recognise things I do well.", "self_recognition", protective=True),
        RItem("se_10", "I can treat myself with kindness when I'm struggling.", "self_kindness", protective=True),
    ],
    themes={
        "self_criticism": "A harsh inner critic, especially after mistakes",
        "comparison": "Frequent comparison with others",
        "accepting_positives": "Difficulty accepting positive feedback",
        "fear_of_failure": "Fear of failure holding you back",
        "people_pleasing": "Putting others' expectations before your own needs",
        "boundaries": "Difficulty setting personal boundaries",
        "inadequacy": "Persistent feelings of not being good enough",
        "fear_of_judgment": "Strong concern about others' judgement",
        "self_recognition": "Recognising your own strengths",
        "self_kindness": "Treating yourself with kindness",
    },
)

RELATIONSHIPS = ReflectiveModule(
    key="reflect_relationships", name="Relationships and connection", category="relationships",
    description="Reflect on closeness, trust and communication in your important relationships. "
                "This does not assign an attachment style.",
    items=[
        RItem("rel_1", "I worry that people I'm close to will leave me.", "fear_of_abandonment"),
        RItem("rel_2", "When someone doesn't reply quickly, I assume something is wrong between us.", "relationship_anxiety"),
        RItem("rel_3", "I feel I need constant reassurance from people I care about.", "reassurance_need"),
        RItem("rel_4", "I find it hard to trust people, even when they haven't let me down.", "trust"),
        RItem("rel_5", "When things get emotionally close, I pull away or keep people at a distance.", "withdrawal"),
        RItem("rel_6", "I find it hard to tell people what I need from them.", "communicating_needs"),
        RItem("rel_7", "I avoid expressing disagreement because I'm afraid of rejection.", "fear_of_rejection"),
        RItem("rel_8", "My sense of being okay depends heavily on one person.", "emotional_dependency"),
        RItem("rel_9", "I have at least one person I can turn to when things are hard.", "support_network", protective=True),
        RItem("rel_10", "I can stay connected to people even when we disagree.", "repair", protective=True),
    ],
    themes={
        "fear_of_abandonment": "Fear that close people will leave",
        "relationship_anxiety": "Anxiety about the state of relationships",
        "reassurance_need": "A strong need for reassurance",
        "trust": "Difficulty trusting others",
        "withdrawal": "Pulling away when closeness increases",
        "communicating_needs": "Difficulty communicating your needs",
        "fear_of_rejection": "Fear of rejection shaping what you say",
        "emotional_dependency": "Relying heavily on one person for emotional security",
        "support_network": "Having someone to turn to",
        "repair": "Staying connected through disagreement",
    },
)

OVERTHINKING = ReflectiveModule(
    key="reflect_overthinking", name="Worry and overthinking", category="anxiety",
    description="Notice how worry, rumination and 'what ifs' show up for you.",
    items=[
        RItem("ot_1", "I go over past conversations or events again and again in my head.", "rumination"),
        RItem("ot_2", "My mind jumps to the worst possible outcome.", "catastrophising"),
        RItem("ot_3", "I find it hard to switch off my thoughts at night.", "night_time_worry"),
        RItem("ot_4", "I ask others for reassurance about the same worry more than once.", "reassurance_seeking"),
        RItem("ot_5", "I feel physical tension, a racing heart or an upset stomach when I'm worried.", "physical_anxiety"),
        RItem("ot_6", "I avoid social situations because I'm worried about embarrassing myself.", "social_fear"),
        RItem("ot_7", "I find it hard to relax, even when I have time to.", "difficulty_relaxing"),
        RItem("ot_8", "I can notice a worry and let it pass without acting on it.", "letting_go", protective=True),
        RItem("ot_9", "I can focus on what's happening right now when I choose to.", "present_focus", protective=True),
    ],
    themes={
        "rumination": "Replaying past events (rumination)",
        "catastrophising": "Expecting the worst (catastrophic thinking)",
        "night_time_worry": "Night-time worry",
        "reassurance_seeking": "Seeking reassurance repeatedly",
        "physical_anxiety": "Physical signs of anxiety",
        "social_fear": "Fear of embarrassment in social situations",
        "difficulty_relaxing": "Difficulty relaxing",
        "letting_go": "Letting worries pass",
        "present_focus": "Focusing on the present moment",
    },
)

EMOTION_REGULATION = ReflectiveModule(
    key="reflect_emotions", name="Understanding emotions", category="emotional_regulation",
    description="Explore how you notice, express and recover from strong emotions.",
    items=[
        RItem("er_1", "I find it hard to name what I'm feeling.", "identifying_emotions"),
        RItem("er_2", "I push my feelings down rather than let myself feel them.", "suppression"),
        RItem("er_3", "My anger comes out more strongly than I'd like.", "anger"),
        RItem("er_4", "Strong emotions feel overwhelming, as if they'll never pass.", "overwhelm"),
        RItem("er_5", "I do or say things in the moment that I later regret.", "impulsivity"),
        RItem("er_6", "After something stressful happens, it takes me a long time to feel settled again.", "recovery"),
        RItem("er_7", "I feel ashamed or guilty about things long after they've happened.", "shame_guilt"),
        RItem("er_8", "I have ways of calming myself that usually work.", "self_soothing", protective=True),
        RItem("er_9", "I can let people know how I feel when it matters.", "expression", protective=True),
    ],
    themes={
        "identifying_emotions": "Difficulty identifying emotions",
        "suppression": "Holding emotions in (suppression)",
        "anger": "Anger that feels hard to manage",
        "overwhelm": "Feeling overwhelmed by emotions",
        "impulsivity": "Acting on emotions in the moment",
        "recovery": "Taking a long time to recover after stress",
        "shame_guilt": "Lingering shame or guilt",
        "self_soothing": "Effective ways of calming yourself",
        "expression": "Expressing feelings when it matters",
    },
)

SAFETY_AND_TRUST = ReflectiveModule(
    key="reflect_safety", name="Feeling safe and settled", category="trauma",
    description="A gentle check on how safe and settled you feel day to day. You won't be asked about past events.",
    items=[
        RItem("sf_1", "I feel on guard, as if something bad could happen at any moment.", "hypervigilance"),
        RItem("sf_2", "I feel numb or disconnected from my emotions.", "numbness"),
        RItem("sf_3", "I feel detached, as if I'm watching myself from outside or things aren't real.", "detachment"),
        RItem("sf_4", "Certain sounds, places or situations bring on strong reactions I don't fully understand.", "triggers"),
        RItem("sf_5", "I keep away from things that might bring up difficult feelings.", "avoidance"),
        RItem("sf_6", "There are places or people with whom I feel safe.", "safe_places", protective=True),
        RItem("sf_7", "When I feel unsettled, I can bring myself back to the present.", "grounding", protective=True),
    ],
    themes={
        "hypervigilance": "Feeling constantly on guard",
        "numbness": "Emotional numbness",
        "detachment": "Feeling detached or unreal",
        "triggers": "Strong reactions to reminders",
        "avoidance": "Avoiding difficult feelings or reminders",
        "safe_places": "Having safe places and people",
        "grounding": "Bringing yourself back to the present",
    },
)

REFLECTIVE: dict[str, ReflectiveModule] = {m.key: m for m in (SELF_ESTEEM, RELATIONSHIPS, OVERTHINKING, EMOTION_REGULATION, SAFETY_AND_TRUST)}
