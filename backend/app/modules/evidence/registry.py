"""EUNOIA clinical evidence registry: every technique used by a pathway, flow or audio script.

Rules (from the 4.0 brief, and enforced by tests):
- Citations are real publications. They were located by the development team (AI-assisted) on 10 Dec 2026 and are
  stored as UNVERIFIED: a qualified reviewer must open each one and confirm it supports the claim before launch.
- `origin` keeps evidence-supported techniques apart from ones EUNOIA wrote:
    evidence_supported  the technique itself is a core component of approaches recommended in guidelines or
                        supported by systematic reviews/RCTs (usually when delivered with professional support).
    evidence_informed   drawn from an evidence-based approach, but the self-guided form used here has not itself been
                        trialled.
    eunoia_created      wording, structure or exercise written by EUNOIA; evidence is limited or indirect.
- No copyrighted manual is reproduced. Exercises are described in EUNOIA's own words.
- `review_status` starts as pending_clinical_review and `last_review_date` stays None until a clinician reviews it.
"""
from dataclasses import dataclass, field

AUTHORED = "EUNOIA content team (AI-assisted draft), 10 Dec 2026"
VERIFY_NOTE = "Citation located online on 10 Dec 2026 (AI-assisted). Needs human verification that it supports the claim."

# Key -> citation. Keys shared with knowledge_base.seed_data keep the same meaning.
SOURCES: dict[str, dict] = {
    "nice_ng222": {"citation": "National Institute for Health and Care Excellence. Depression in adults: treatment and management (NG222). 2022.",
                   "url": "https://www.nice.org.uk/guidance/ng222", "type": "guideline"},
    "nice_cg113": {"citation": "National Institute for Health and Care Excellence. Generalised anxiety disorder and panic disorder in adults: management (CG113). 2011.",
                   "url": "https://www.nice.org.uk/guidance/cg113", "type": "guideline"},
    "nice_ng116": {"citation": "National Institute for Health and Care Excellence. Post-traumatic stress disorder (NG116). 2018.",
                   "url": "https://www.nice.org.uk/guidance/ng116", "type": "guideline"},
    "vadod_ptsd_2023": {"citation": "U.S. Department of Veterans Affairs and Department of Defense. VA/DoD Clinical Practice Guideline for the Management of Posttraumatic Stress Disorder and Acute Stress Disorder, version 4.0. 2023.",
                        "url": "https://www.healthquality.va.gov/guidelines/MH/ptsd/", "type": "guideline"},
    "who_dwm": {"citation": "World Health Organization. Doing What Matters in Times of Stress: An Illustrated Guide. 2020.",
                "url": "https://www.who.int/publications/i/item/9789240003927", "type": "guideline"},
    "who_mhgap": {"citation": "World Health Organization. mhGAP Intervention Guide for mental, neurological and substance use disorders in non-specialized health settings, version 2.0. 2016.",
                  "url": "https://www.who.int/publications/i/item/9789241549790", "type": "guideline"},
    "who_pfa": {"citation": "World Health Organization, War Trauma Foundation and World Vision International. Psychological first aid: Guide for field workers. WHO; 2011.",
                "url": "https://www.who.int/publications/i/item/9789241548205", "type": "guideline"},
    "who_social_2025": {"citation": "World Health Organization. From loneliness to social connection: charting a path to healthier societies. Report of the WHO Commission on Social Connection. 2025.",
                        "url": "https://www.who.int/publications/i/item/978240112360", "type": "report"},
    "tol_2020": {"citation": "Tol WA, Leku MR, Lakin DP, et al. Guided self-help to reduce psychological distress in South Sudanese female refugees in Uganda: a cluster randomised trial. Lancet Glob Health. 2020;8(2):e254-e263.",
                 "type": "rct"},
    "purgato_2021": {"citation": "Purgato M, Carswell K, Tedeschi F, et al. Effectiveness of Self-Help Plus in preventing mental disorders in refugees and asylum seekers in Western Europe: a multinational randomized controlled trial. Psychother Psychosom. 2021.",
                     "type": "rct"},
    "hofmann_2012": {"citation": "Hofmann SG, Asnaani A, Vonk IJJ, Sawyer AT, Fang A. The efficacy of cognitive behavioral therapy: a review of meta-analyses. Cognit Ther Res. 2012;36(5):427-440.",
                     "type": "systematic_review"},
    "ekers_2014": {"citation": "Ekers D, Webster L, Van Straten A, Cuijpers P, Richards D, Gilbody S. Behavioural activation for depression; an update of meta-analysis of effectiveness and sub group analysis. PLoS One. 2014;9(6):e100100.",
                   "type": "meta_analysis"},
    "cuijpers_2007": {"citation": "Cuijpers P, van Straten A, Warmerdam L. Behavioral activation treatments of depression: a meta-analysis. Clin Psychol Rev. 2007;27(3):318-326.",
                      "type": "meta_analysis"},
    "richards_2016": {"citation": "Richards DA, Ekers D, McMillan D, et al. Cost and Outcome of Behavioural Activation versus Cognitive Behavioural Therapy for Depression (COBRA): a randomised, controlled, non-inferiority trial. Lancet. 2016;388(10047):871-880.",
                      "type": "rct"},
    "kirby_2017": {"citation": "Kirby JN, Tellegen CL, Steindl SR. A meta-analysis of compassion-based interventions: current state of knowledge and future directions. Behav Ther. 2017;48(6):778-792.",
                   "type": "meta_analysis"},
    "ferrari_2019": {"citation": "Ferrari M, Hunt C, Harrysunker A, Abbott MJ, Beath AP, Einstein DA. Self-compassion interventions and psychosocial outcomes: a meta-analysis of RCTs. Mindfulness. 2019;10:1455-1473.",
                     "type": "meta_analysis"},
    "neff_2003": {"citation": "Neff KD. Self-compassion: an alternative conceptualization of a healthy attitude toward oneself. Self Identity. 2003;2(2):85-101.",
                  "type": "peer_reviewed"},
    "atjak_2015": {"citation": "A-Tjak JGL, Davis ML, Morina N, Powers MB, Smits JAJ, Emmelkamp PMG. A meta-analysis of the efficacy of acceptance and commitment therapy for clinically relevant mental and physical health problems. Psychother Psychosom. 2015;84(1):30-36.",
                   "type": "meta_analysis"},
    "watkins_2008": {"citation": "Watkins ER. Constructive and unconstructive repetitive thought. Psychol Bull. 2008;134(2):163-206.",
                     "type": "systematic_review"},
    "trauer_2015": {"citation": "Trauer JM, Qian MY, Doyle JS, Rajaratnam SMW, Cunnington D. Cognitive behavioral therapy for chronic insomnia: a systematic review and meta-analysis. Ann Intern Med. 2015;163(3):191-204.",
                    "type": "meta_analysis"},
    "holt_lunstad_2010": {"citation": "Holt-Lunstad J, Smith TB, Layton JB. Social relationships and mortality risk: a meta-analytic review. PLoS Med. 2010;7(7):e1000316.",
                          "type": "meta_analysis"},
    "siegel_1999": {"citation": "Siegel DJ. The Developing Mind: Toward a Neurobiology of Interpersonal Experience. New York: Guilford Press; 1999.",
                    "type": "book"},
    "stanley_2012": {"citation": "Stanley B, Brown GK. Safety Planning Intervention: a brief intervention to mitigate suicide risk. Cogn Behav Pract. 2012;19(2):256-264.",
                     "type": "peer_reviewed"},
}

STANDARD_CONTRA = ("Not a substitute for assessment or treatment. If you might act on thoughts of harming yourself, use "
                   "'Need a moment' → 'I might not be safe', or call emergency services.")


@dataclass(frozen=True)
class Technique:
    id: str
    name: str
    approach: str
    purpose: str
    population: str
    sources: list[str]
    evidence_note: str
    limitations: str
    contraindications: str
    origin: str  # evidence_supported | evidence_informed | eunoia_created
    version: str = "1.0"
    review_status: str = "pending_clinical_review"
    last_review_date: str | None = None
    authored: str = AUTHORED
    alternatives: list[str] = field(default_factory=list)  # same-or-lower intensity swaps for the adaptive engine
    intensity: int = 1  # 1 gentle, 2 moderate. Nothing above 2 is self-guided in EUNOIA.


TECHNIQUES: dict[str, Technique] = {t.id: t for t in [
    Technique("self_talk_noticing", "Noticing self-talk", "Cognitive behavioural (CBT-informed)",
              "Help people hear their inner voice clearly before trying to change it.",
              "Adults who are hard on themselves; general wellbeing.",
              ["hofmann_2012", "nice_ng222"],
              "Self-monitoring of thoughts is a standard first step in CBT, which has broad meta-analytic support. The "
              "self-guided noticing exercise used here has not itself been trialled.",
              "Noticing alone does not change thoughts; some people feel worse at first when they see how harsh their "
              "inner voice is.", STANDARD_CONTRA, "evidence_informed", alternatives=["self_compassion_break"]),
    Technique("balanced_thinking", "Weighing up a thought", "Cognitive behavioural (cognitive restructuring)",
              "Look at the evidence for and against a harsh thought and find a fairer, more balanced view.",
              "Adults with self-critical or anxious thinking; general wellbeing.",
              ["hofmann_2012", "nice_ng222", "nice_cg113"],
              "Cognitive restructuring is a core component of CBT, recommended in NICE guidance for depression and "
              "anxiety when delivered as part of a structured treatment.", "Evidence comes mostly from therapist-led CBT. "
              "Self-guided use is less studied. Not suitable for thoughts that are realistic responses to real danger.",
              STANDARD_CONTRA + " Skip it if weighing evidence turns into arguing with yourself.", "evidence_supported",
              alternatives=["self_compassion_break", "unhooking"], intensity=2),
    Technique("self_compassion_break", "A kinder voice (self-compassion break)", "Compassion-focused / self-compassion",
              "Respond to difficulty and mistakes with the warmth you would offer a friend.",
              "Adults with self-criticism, shame or perfectionism; general wellbeing.",
              ["kirby_2017", "ferrari_2019", "neff_2003"],
              "Meta-analyses of compassion-based and self-compassion interventions report small-to-moderate benefits for "
              "self-criticism, distress and wellbeing.", "Most trials are short, use multi-week group courses and mixed "
              "populations. Some people find kindness towards themselves uncomfortable at first ('backdraft').",
              STANDARD_CONTRA + " If kind words bring up strong grief or shame, slow down and use grounding instead.",
              "evidence_informed", alternatives=["grounding"]),
    Technique("values_clarification", "Clarifying what matters", "Acceptance and commitment (ACT)",
              "Name the qualities you want to live by, separate from achievements or other people's opinions.",
              "Adults rebuilding identity, direction or motivation.",
              ["atjak_2015", "who_dwm"],
              "Values work is a core process in ACT, which has meta-analytic support across several conditions, and "
              "appears in WHO's Doing What Matters guide.", "Evidence is for ACT as a whole, not values exercises alone.",
              STANDARD_CONTRA, "evidence_informed", alternatives=["self_compassion_break"]),
    Technique("behavioural_experiment", "A small brave step", "Cognitive behavioural (behavioural experiment)",
              "Test a self-doubting prediction with a small, chosen action and compare the result with the fear.",
              "Adults whose self-doubt stops them doing things that matter to them.",
              ["hofmann_2012"],
              "Behavioural experiments are a standard CBT method. The small, self-chosen version used here has not "
              "itself been trialled.", "Should stay small and voluntary. Not used for situations that are genuinely "
              "unsafe, or as exposure to trauma reminders.", STANDARD_CONTRA + " Never used in Pathway D.",
              "evidence_informed", alternatives=["values_clarification"], intensity=2),
    Technique("maintenance_planning", "A plan for staying well", "Relapse-prevention planning",
              "Bring together what helped, early signs, coping and support into a written plan the person owns.",
              "Anyone finishing a pathway.",
              ["nice_ng222", "stanley_2012"],
              "Relapse-prevention planning is part of guideline-recommended care for depression. Written planning is "
              "also used in crisis care (safety planning), which this is NOT; EUNOIA's plan is a wellbeing plan in its "
              "own format.", "No trial of this specific plan. A wellbeing plan is not a crisis safety plan.",
              STANDARD_CONTRA, "eunoia_created"),
    Technique("stress_signals", "Knowing your stress signals", "Psychoeducation (WHO stress management)",
              "Recognise how stress shows up in body, thoughts, feelings and behaviour, early.",
              "Adults under everyday stress.", ["who_dwm", "who_mhgap"],
              "Psychoeducation about stress is part of WHO's Doing What Matters and of mhGAP guidance.",
              "Education alone has modest effects; it prepares for skills rather than replacing them.", STANDARD_CONTRA,
              "evidence_informed"),
    Technique("grounding", "Grounding: coming back to now", "Stabilisation / WHO stress management",
              "Use the senses and surroundings to reconnect with the present moment when emotions or memories feel strong.",
              "Adults feeling overwhelmed, anxious or pulled into the past.", ["who_dwm", "who_pfa"],
              "Grounding appears in WHO's Doing What Matters and is widely used in stabilisation work. Direct trial "
              "evidence for grounding as a stand-alone skill is limited (expert consensus).",
              "Helps in the moment; it does not address causes. Body-focused versions can be uncomfortable for some "
              "people, so EUNOIA always offers an outward-focused option.", STANDARD_CONTRA, "evidence_informed",
              alternatives=["paced_breathing"]),
    Technique("paced_breathing", "Slower breathing (optional)", "Relaxation",
              "Lengthen the out-breath gently to help the body settle.", "Adults with stress or anxiety.",
              ["nice_cg113", "who_dwm"],
              "Relaxation methods appear in NICE guidance for anxiety as part of applied relaxation, and slow breathing is "
              "a common self-help skill.", "Effects are short-term. Breath focus can increase anxiety for some people.",
              STANDARD_CONTRA + " Stop if you feel dizzy or breathless; always optional in EUNOIA.", "evidence_informed",
              alternatives=["grounding"]),
    Technique("unhooking", "Unhooking from difficult thoughts", "Acceptance and commitment (ACT) / WHO Self-Help Plus",
              "Notice and name a difficult thought so it has less grip, then return attention to what you're doing.",
              "Adults with stress, worry or rumination.", ["who_dwm", "tol_2020", "purgato_2021", "atjak_2015"],
              "Unhooking is a core skill in WHO's Doing What Matters / Self-Help Plus, which reduced distress in "
              "randomised trials with refugees and asylum seekers.", "Trials evaluated the whole guided course, not this "
              "skill alone, and in specific populations.", STANDARD_CONTRA, "evidence_informed",
              alternatives=["grounding"]),
    Technique("worry_postponement", "Worry with a time and place", "Cognitive behavioural (worry management)",
              "Contain worry by postponing it to a set time, then sorting what can and can't be acted on.",
              "Adults whose worries spread through the day.", ["nice_cg113", "hofmann_2012"],
              "Worry management is part of CBT for generalised anxiety, recommended by NICE as part of structured "
              "treatment.", "Self-guided use is less studied. Not for worries about immediate safety, which need action now.",
              STANDARD_CONTRA, "evidence_informed", alternatives=["unhooking", "grounding"]),
    Technique("making_room", "Making room for difficult feelings", "Acceptance and commitment (ACT) / WHO Self-Help Plus",
              "Allow a feeling to be there, without fighting it or obeying it, while you carry on with what matters.",
              "Adults struggling against unwanted feelings.", ["who_dwm", "atjak_2015", "tol_2020"],
              "Acceptance skills are part of ACT and of WHO's Doing What Matters.", "Evidence is for packages, not the skill "
              "alone. Acceptance does not mean accepting harm or unsafe situations.", STANDARD_CONTRA, "evidence_informed",
              alternatives=["grounding", "self_compassion_break"]),
    Technique("behavioural_activation", "Doing a little more of what matters", "Behavioural activation",
              "Notice the link between activity and mood, then schedule small activities that bring pleasure, connection or a sense of achievement.",
              "Adults feeling flat, low in energy or withdrawn (wellbeing support).",
              ["nice_ng222", "ekers_2014", "cuijpers_2007", "richards_2016"],
              "Behavioural activation is recommended by NICE for depression and performed as well as CBT in the COBRA "
              "trial when delivered by trained workers. Meta-analyses support it.", "EUNOIA offers a self-guided "
              "wellbeing version; it is NOT depression treatment and has not been trialled in this form.",
              STANDARD_CONTRA + " If low mood has lasted most days for two weeks or more, speak to a doctor.",
              "evidence_supported", alternatives=["self_compassion_break"]),
    Technique("routine_rhythm", "Steadier daily rhythm", "Behavioural activation and sleep health",
              "Anchor waking, meals, daylight and wind-down at regular times.", "Adults with disrupted routines or sleep.",
              ["trauer_2015", "nice_ng222"],
              "Regular routines are part of behavioural activation; sleep scheduling is a component of CBT for insomnia, "
              "which has meta-analytic support.", "Simple sleep-hygiene advice alone has weaker evidence than full CBT-I. "
              "Persistent insomnia deserves a professional assessment.", STANDARD_CONTRA, "evidence_informed"),
    Technique("present_safety", "Safety in the present", "Trauma-informed psychoeducation / psychological first aid",
              "Understand common reactions after very hard experiences and strengthen safety and steadiness today.",
              "Adults affected by difficult past experiences.", ["nice_ng116", "vadod_ptsd_2023", "who_pfa"],
              "Guidelines describe the importance of safety and stabilisation and recommend trauma-focused treatment "
              "delivered by trained professionals for PTSD. Psychological first aid principles (safety, calm, connection) "
              "are WHO guidance.", "Education and stabilisation are not trauma treatment.",
              STANDARD_CONTRA + " Not a substitute for a trauma assessment. If you are not safe now, use emergency help.",
              "eunoia_created", alternatives=["grounding"]),
    Technique("window_of_tolerance", "Your window of tolerance", "Stabilisation (clinical concept)",
              "Recognise when you are becoming overwhelmed or shut down, and what brings you back to steady.",
              "Adults affected by stress or difficult experiences.", ["siegel_1999"],
              "A widely used clinical teaching concept. Empirical evidence for the concept itself is limited.",
              "A model, not a measurement. Used here only to help people notice and respond early.", STANDARD_CONTRA,
              "eunoia_created", alternatives=["grounding"]),
    Technique("avoidance_education", "Understanding avoidance", "Trauma-informed psychoeducation",
              "Understand why avoiding reminders makes sense, what it can cost, and how professionals help with it safely.",
              "Adults affected by difficult past experiences.", ["nice_ng116", "vadod_ptsd_2023"],
              "Guidelines explain that avoidance maintains PTSD symptoms and that trauma-focused therapies address it with "
              "a trained therapist.", "Education only. EUNOIA does not ask anyone to approach reminders or memories.",
              STANDARD_CONTRA + " No exposure or memory work is done in EUNOIA.", "eunoia_created",
              alternatives=["grounding"]),
    Technique("treatment_pathway", "Finding the right professional help", "Psychoeducation",
              "Know which treatments are recommended for trauma-related difficulties and how to ask for them.",
              "Adults affected by difficult experiences, and anyone considering therapy.", ["nice_ng116", "vadod_ptsd_2023"],
              "NICE and VA/DoD recommend trauma-focused psychological treatments such as trauma-focused CBT and EMDR, "
              "delivered by trained practitioners.", "Availability and cost differ by country; EUNOIA cannot refer people "
              "directly.", STANDARD_CONTRA, "evidence_informed"),
    Technique("rumination_noticing", "Is this thinking helping?", "Rumination-focused, CBT-informed",
              "Tell the difference between useful problem-solving and repetitive thinking that goes in circles.",
              "Adults who overthink, dwell or replay events.", ["watkins_2008"],
              "Research distinguishes constructive from unconstructive repetitive thought; abstract, evaluative "
              "dwelling is linked with worse outcomes.", "The noticing exercise has not itself been trialled.",
              STANDARD_CONTRA, "evidence_informed", alternatives=["unhooking"]),
    Technique("why_to_how", "From 'why' to 'how'", "Rumination-focused, CBT-informed",
              "Shift from abstract 'why' questions to concrete 'how, what next' thinking.",
              "Adults who overthink.", ["watkins_2008"],
              "Concrete, specific processing is associated with more constructive outcomes than abstract dwelling.",
              "Self-guided form not trialled. Some questions do need time and support, such as grief.", STANDARD_CONTRA,
              "evidence_informed", alternatives=["unhooking"]),
    Technique("control_sorting", "Sorting what you can and can't control", "Acceptance-based (EUNOIA framing)",
              "Separate what is in your hands from what isn't, act on the first, and practise accepting the second.",
              "Adults stuck on situations they cannot change.", ["who_dwm", "atjak_2015"],
              "Acceptance and action on values are ACT processes; the sorting exercise is EUNOIA's own.",
              "Acceptance never means accepting abuse or danger.", STANDARD_CONTRA, "eunoia_created",
              alternatives=["making_room"]),
    Technique("assertive_boundaries", "Kind, clear boundaries", "Communication skills (EUNOIA wording)",
              "Say no or set a limit clearly and respectfully.", "Adults who over-give or find it hard to say no.", [],
              "Assertiveness and boundary skills are common in therapy and skills training; direct evidence for "
              "self-guided boundary practice is limited (expert consensus).", "In relationships where someone is "
              "controlling or violent, setting boundaries can increase risk; safety comes first and specialist support "
              "is needed.", STANDARD_CONTRA + " If someone hurts or threatens you, contact a domestic-abuse service or "
              "emergency services instead.", "eunoia_created"),
    Technique("connection_mapping", "Mapping your connections", "Social connection (EUNOIA exercise)",
              "See who is in your life, who you'd like more contact with, and one small step towards them.",
              "Adults feeling lonely or disconnected.", ["who_social_2025", "holt_lunstad_2010"],
              "Social connection is strongly linked with health and wellbeing in large reviews and in WHO's 2025 "
              "Commission report. The mapping exercise itself is EUNOIA's own.", "Association is not causation; the "
              "exercise has not been trialled.", STANDARD_CONTRA, "eunoia_created"),
    Technique("reflective_listening", "Listening that helps people feel heard", "Communication skills (EUNOIA wording)",
              "Reflect back what someone said before replying, so they feel understood.", "Adults wanting closer relationships.",
              [], "Reflective listening is a widely taught communication skill; evidence for self-guided practice in "
              "relationships is limited (expert consensus).", "Not a fix for relationships where there is abuse or control.",
              STANDARD_CONTRA, "eunoia_created"),
    Technique("clear_request", "Saying what you need", "Communication skills (EUNOIA wording)",
              "Describe the situation, name how you feel and make one specific request.", "Adults who hint rather than ask.",
              [], "Based on common assertive-communication practice; direct evidence is limited (expert consensus).",
              "Requests can still be refused; the skill is about clarity, not control.", STANDARD_CONTRA, "eunoia_created"),
    Technique("repair_conversation", "Repair after conflict", "Communication skills (EUNOIA wording)",
              "Reconnect after a disagreement by owning your part, naming the impact and agreeing a next step.",
              "Adults in ordinary relationship conflict.", [],
              "Repair is widely discussed in relationship research and therapy; this self-guided exercise is EUNOIA's "
              "own and has not been trialled, so direct evidence is limited (expert consensus).", "Not for relationships where there is violence, threats or coercion.",
              STANDARD_CONTRA, "eunoia_created"),
]}

ORIGIN_LABEL = {"evidence_supported": "Evidence-supported technique",
                "evidence_informed": "Evidence-informed (self-guided form not yet trialled)",
                "eunoia_created": "Created by EUNOIA (limited direct evidence)"}
REVIEW_LABEL = {"pending_clinical_review": "Draft, pending clinical review", "approved": "Clinically reviewed",
                "withdrawn": "Withdrawn for revision", "draft": "Draft"}


def technique_view(tid: str) -> dict:
    from app.modules.programmes.pathways import SESSIONS
    t = TECHNIQUES[tid]
    first = next((s for s in SESSIONS.values() if s.technique == tid), None)
    return {"quick_practice": first.short if first else [], "how": first.how if first else None,"id": t.id, "name": t.name, "approach": t.approach, "purpose": t.purpose, "population": t.population,
            "evidence": t.evidence_note, "limitations": t.limitations, "contraindications": t.contraindications,
            "origin": t.origin, "origin_label": ORIGIN_LABEL[t.origin], "version": t.version,
            "review_status": t.review_status, "review_label": REVIEW_LABEL[t.review_status],
            "last_review_date": t.last_review_date, "authored": t.authored,
            "references": [{"key": k, **SOURCES[k], "verification": "unverified", "note": VERIFY_NOTE} for k in t.sources]}
