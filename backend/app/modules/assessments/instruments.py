"""Validated screening instruments.

Every instrument here was checked for licensing before inclusion (Dec 2026). See
docs/CLINICAL_EVIDENCE_REGISTER.md for sources, intended populations and limitations.

Item wording is reproduced verbatim from the published instruments. Do NOT edit item
wording, response options or scoring: altering a validated instrument invalidates it.
Translations must be published, validated translations, never machine translations.

Excluded after licence review:
- DASS-21: UNSW DASS FAQ states public-facing websites/apps that return results to
  respondents are not permitted.
- ACE questionnaire: population research tool, not validated for individual screening;
  requires explicit abuse disclosure. Pending clinical decision.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Option:
    label: str
    value: int


@dataclass(frozen=True)
class Item:
    key: str
    text: str
    reverse: bool = False
    safety_item: bool = False  # positive answer triggers the safety protocol


@dataclass(frozen=True)
class Band:
    min: int
    max: int
    label: str
    description: str


@dataclass(frozen=True)
class Instrument:
    key: str
    name: str
    short_name: str
    version: str
    category: str
    validated: bool
    instructions: str
    options: list[Option]
    items: list[Item]
    bands: list[Band] = field(default_factory=list)
    timeframe: str = ""
    citation: str = ""
    licence: str = ""
    licence_status: str = "cleared"  # cleared | requires_permission
    intended_use: str = ""
    limitations: str = ""
    default_enabled: bool = True
    opt_in_warning: str | None = None
    subscales: dict[str, list[str]] = field(default_factory=dict)
    meaningful_change: int | None = None
    meaningful_change_note: str | None = None
    reassess_days: int = 14


FREQ_2WK = [Option("Not at all", 0), Option("Several days", 1), Option("More than half the days", 2), Option("Nearly every day", 3)]

PHQ9 = Instrument(
    key="phq9", name="Patient Health Questionnaire-9", short_name="PHQ-9", version="1.0", category="depression",
    validated=True, timeframe="Over the last 2 weeks",
    instructions="Over the last 2 weeks, how often have you been bothered by any of the following problems?",
    options=FREQ_2WK,
    items=[
        Item("phq9_1", "Little interest or pleasure in doing things"),
        Item("phq9_2", "Feeling down, depressed, or hopeless"),
        Item("phq9_3", "Trouble falling or staying asleep, or sleeping too much"),
        Item("phq9_4", "Feeling tired or having little energy"),
        Item("phq9_5", "Poor appetite or overeating"),
        Item("phq9_6", "Feeling bad about yourself — or that you are a failure or have let yourself or your family down"),
        Item("phq9_7", "Trouble concentrating on things, such as reading the newspaper or watching television"),
        Item("phq9_8", "Moving or speaking so slowly that other people could have noticed? Or the opposite — being so fidgety "
                       "or restless that you have been moving around a lot more than usual"),
        Item("phq9_9", "Thoughts that you would be better off dead or of hurting yourself in some way", safety_item=True),
    ],
    bands=[
        Band(0, 4, "Minimal", "Scores in this range are described by the authors as minimal symptoms."),
        Band(5, 9, "Mild", "Scores in this range are described by the authors as mild symptoms."),
        Band(10, 14, "Moderate", "Scores in this range are described by the authors as moderate symptoms."),
        Band(15, 19, "Moderately severe", "Scores in this range are described by the authors as moderately severe symptoms."),
        Band(20, 27, "Severe", "Scores in this range are described by the authors as severe symptoms."),
    ],
    citation="Kroenke K, Spitzer RL, Williams JBW. The PHQ-9: validity of a brief depression severity measure. "
             "J Gen Intern Med. 2001;16(9):606-613.",
    licence="Developed by Drs Spitzer, Williams, Kroenke and colleagues with an educational grant from Pfizer Inc. "
            "No permission required to reproduce, translate, display or distribute.",
    intended_use="Screening and monitoring the severity of depressive symptoms in adults.",
    limitations="A screening tool, not a diagnosis. Diagnosis requires a clinical assessment. Validated in adults; "
                "cultural and language validity varies by translation.",
    meaningful_change=5,
    meaningful_change_note="A change of 5 or more points is commonly used as a clinically meaningful change "
                           "(Löwe et al., Med Care 2004).",
)

GAD7 = Instrument(
    key="gad7", name="Generalized Anxiety Disorder-7", short_name="GAD-7", version="1.0", category="anxiety",
    validated=True, timeframe="Over the last 2 weeks",
    instructions="Over the last 2 weeks, how often have you been bothered by the following problems?",
    options=FREQ_2WK,
    items=[
        Item("gad7_1", "Feeling nervous, anxious, or on edge"),
        Item("gad7_2", "Not being able to stop or control worrying"),
        Item("gad7_3", "Worrying too much about different things"),
        Item("gad7_4", "Trouble relaxing"),
        Item("gad7_5", "Being so restless that it is hard to sit still"),
        Item("gad7_6", "Becoming easily annoyed or irritable"),
        Item("gad7_7", "Feeling afraid, as if something awful might happen"),
    ],
    bands=[
        Band(0, 4, "Minimal", "Scores in this range are described by the authors as minimal anxiety."),
        Band(5, 9, "Mild", "Scores in this range are described by the authors as mild anxiety."),
        Band(10, 14, "Moderate", "Scores in this range are described by the authors as moderate anxiety."),
        Band(15, 21, "Severe", "Scores in this range are described by the authors as severe anxiety."),
    ],
    citation="Spitzer RL, Kroenke K, Williams JBW, Löwe B. A brief measure for assessing generalized anxiety disorder: "
             "the GAD-7. Arch Intern Med. 2006;166(10):1092-1097.",
    licence="Developed with an educational grant from Pfizer Inc. No permission required to reproduce, translate, "
            "display or distribute.",
    intended_use="Screening and monitoring the severity of generalised anxiety symptoms in adults.",
    limitations="Not a diagnosis. Less sensitive to some anxiety presentations (e.g. specific phobias, social anxiety).",
)

PCL5_OPTIONS = [Option("Not at all", 0), Option("A little bit", 1), Option("Moderately", 2), Option("Quite a bit", 3), Option("Extremely", 4)]

PCL5 = Instrument(
    key="pcl5", name="PTSD Checklist for DSM-5", short_name="PCL-5", version="1.0", category="trauma",
    validated=True, timeframe="In the past month",
    instructions="Below is a list of problems that people sometimes have in response to a very stressful experience. "
                 "Keeping your worst event in mind, please read each problem carefully and then select one of the options "
                 "to indicate how much you have been bothered by that problem in the past month.",
    options=PCL5_OPTIONS,
    items=[
        Item("pcl5_1", "Repeated, disturbing, and unwanted memories of the stressful experience?"),
        Item("pcl5_2", "Repeated, disturbing dreams of the stressful experience?"),
        Item("pcl5_3", "Suddenly feeling or acting as if the stressful experience were actually happening again "
                       "(as if you were actually back there reliving it)?"),
        Item("pcl5_4", "Feeling very upset when something reminded you of the stressful experience?"),
        Item("pcl5_5", "Having strong physical reactions when something reminded you of the stressful experience "
                       "(for example, heart pounding, trouble breathing, sweating)?"),
        Item("pcl5_6", "Avoiding memories, thoughts, or feelings related to the stressful experience?"),
        Item("pcl5_7", "Avoiding external reminders of the stressful experience (for example, people, places, "
                       "conversations, activities, objects, or situations)?"),
        Item("pcl5_8", "Trouble remembering important parts of the stressful experience?"),
        Item("pcl5_9", "Having strong negative beliefs about yourself, other people, or the world (for example, having "
                       "thoughts such as: I am bad, there is something seriously wrong with me, no one can be trusted, "
                       "the world is completely dangerous)?"),
        Item("pcl5_10", "Blaming yourself or someone else for the stressful experience or what happened after it?"),
        Item("pcl5_11", "Having strong negative feelings such as fear, horror, anger, guilt, or shame?"),
        Item("pcl5_12", "Loss of interest in activities that you used to enjoy?"),
        Item("pcl5_13", "Feeling distant or cut off from other people?"),
        Item("pcl5_14", "Trouble experiencing positive feelings (for example, being unable to feel happiness or have "
                        "loving feelings for people close to you)?"),
        Item("pcl5_15", "Irritable behavior, angry outbursts, or acting aggressively?"),
        Item("pcl5_16", "Taking too many risks or doing things that could cause you harm?"),
        Item("pcl5_17", "Being \"superalert\" or watchful or on guard?"),
        Item("pcl5_18", "Feeling jumpy or easily startled?"),
        Item("pcl5_19", "Having difficulty concentrating?"),
        Item("pcl5_20", "Trouble falling or staying asleep?"),
    ],
    # The VA notes a cut-point of 31-33 indicates probable PTSD in research samples. We deliberately do NOT
    # show a "probable PTSD" label to consumers; we describe the score and recommend professional assessment.
    bands=[
        Band(0, 30, "Below commonly used threshold",
             "This score is below the range that research has associated with a higher likelihood of PTSD. "
             "It can still reflect real distress worth talking about."),
        Band(31, 80, "At or above commonly used threshold",
             "Research has found that scores in this range are often associated with trauma-related difficulties that "
             "benefit from a professional assessment. Only a qualified clinician can make a diagnosis."),
    ],
    subscales={
        "Intrusions (B)": [f"pcl5_{i}" for i in range(1, 6)],
        "Avoidance (C)": ["pcl5_6", "pcl5_7"],
        "Negative changes in thoughts and mood (D)": [f"pcl5_{i}" for i in range(8, 15)],
        "Arousal and reactivity (E)": [f"pcl5_{i}" for i in range(15, 21)],
    },
    citation="Weathers FW, Litz BT, Keane TM, Palmieri PA, Marx BP, Schnurr PP. The PTSD Checklist for DSM-5 (PCL-5). "
             "National Center for PTSD, 2013. Psychometrics: Blevins CA et al. J Trauma Stress. 2015;28(6):489-498.",
    licence="Public domain (U.S. Department of Veterans Affairs, National Center for PTSD). The VA states the "
            "instrument is intended for use by qualified health professionals and researchers.",
    intended_use="Monitoring and screening PTSD symptoms. Interpretation should be made by a clinician.",
    limitations="Not a diagnosis; the gold standard is a structured clinical interview (e.g. CAPS-5). Cut-points vary by "
                "population. Asks the user to keep a stressful event in mind, which can be distressing.",
    opt_in_warning="This questionnaire asks you to keep a very stressful experience in mind. You never need to describe "
                   "what happened. You can pause or stop at any time, and grounding exercises are available. If you're "
                   "currently feeling unsafe, please use the support options instead.",
    meaningful_change=10,
    meaningful_change_note="The National Center for PTSD suggests a 10-point change as a minimum threshold for "
                           "meaningful change; evidence on clinically meaningful change is limited.",
    reassess_days=30,
)

RSES_OPTIONS = [Option("Strongly agree", 3), Option("Agree", 2), Option("Disagree", 1), Option("Strongly disagree", 0)]

RSES = Instrument(
    key="rses", name="Rosenberg Self-Esteem Scale", short_name="RSES", version="1.0", category="self_esteem",
    validated=True, timeframe="In general",
    instructions="Below is a list of statements dealing with your general feelings about yourself. "
                 "Please indicate how strongly you agree or disagree with each statement.",
    options=RSES_OPTIONS,
    items=[
        Item("rses_1", "On the whole, I am satisfied with myself."),
        Item("rses_2", "At times I think I am no good at all.", reverse=True),
        Item("rses_3", "I feel that I have a number of good qualities."),
        Item("rses_4", "I am able to do things as well as most other people."),
        Item("rses_5", "I feel I do not have much to be proud of.", reverse=True),
        Item("rses_6", "I certainly feel useless at times.", reverse=True),
        Item("rses_7", "I feel that I'm a person of worth, at least on an equal plane with others."),
        Item("rses_8", "I wish I could have more respect for myself.", reverse=True),
        Item("rses_9", "All in all, I am inclined to feel that I am a failure.", reverse=True),
        Item("rses_10", "I take a positive attitude toward myself."),
    ],
    bands=[],  # No authoritative clinical cut-offs; we report the score on its 0-30 range only.
    citation="Rosenberg M. Society and the Adolescent Self-Image. Princeton University Press; 1965.",
    licence="Public domain; may be used without charge (University of Maryland, Department of Sociology).",
    intended_use="Measuring global self-esteem (research and general populations).",
    limitations="Not a clinical screening tool and has no diagnostic cut-off. Higher scores indicate higher self-esteem.",
    reassess_days=30,
)

WHO5_OPTIONS = [Option("All of the time", 5), Option("Most of the time", 4), Option("More than half of the time", 3),
                Option("Less than half of the time", 2), Option("Some of the time", 1), Option("At no time", 0)]

WHO5 = Instrument(
    key="who5", name="WHO-5 Well-Being Index", short_name="WHO-5", version="1.0", category="wellbeing",
    validated=True, timeframe="Over the last two weeks",
    instructions="Please indicate for each of the five statements which is closest to how you have been feeling over the "
                 "last two weeks.",
    options=WHO5_OPTIONS,
    items=[
        Item("who5_1", "I have felt cheerful and in good spirits"),
        Item("who5_2", "I have felt calm and relaxed"),
        Item("who5_3", "I have felt active and vigorous"),
        Item("who5_4", "I woke up feeling fresh and rested"),
        Item("who5_5", "My daily life has been filled with things that interest me"),
    ],
    bands=[
        Band(0, 12, "Lower wellbeing", "A raw score below 13 has been suggested as indicating poor wellbeing and a reason "
                                        "for further assessment."),
        Band(13, 25, "Typical range", "This score is above the commonly suggested threshold for poor wellbeing."),
    ],
    citation="World Health Organization. WHO-5 Well-Being Index (2024). Topp CW et al. Psychother Psychosom. "
             "2015;84(3):167-176.",
    licence="CC BY-NC-SA 3.0 IGO. Non-commercial licence: a paid product needs permission from WHO before enabling.",
    licence_status="requires_permission",
    intended_use="Brief measure of current mental wellbeing.",
    limitations="Not a diagnosis. Disabled until commercial permission is obtained.",
    default_enabled=False,
)

INSTRUMENTS: dict[str, Instrument] = {i.key: i for i in (PHQ9, GAD7, PCL5, RSES, WHO5)}
