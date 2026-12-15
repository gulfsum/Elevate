"""Pathway D: Understanding Your Past. Trauma-informed education and stabilisation ONLY.

Hard limits (tested): no trauma processing, no exposure, no memory retrieval, no trauma narrative, no EMDR or
trauma-focused CBT. No exercise asks the person to describe, recall or write about what happened.
Draft, pending clinical review.
"""
from app.modules.programmes.pathways.model import Outside, Pathway, Session

PATHWAY = Pathway(
    key="understanding_past", letter="D", name="Understanding Your Past",
    short="Feeling safer after difficult experiences",
    objective="Over six weeks, understand common reactions to very difficult experiences, build skills for feeling safer "
              "and steadier in the present, and learn which professional treatments can help and how to reach them.",
    for_whom="Adults affected by difficult or frightening experiences who want to feel steadier, whether or not they have "
             "spoken to anyone about it.",
    expect="One core session a week (10 to 15 minutes), one gentle real-world activity, and a short weekly reflection. You "
           "will never be asked to describe or remember what happened.",
    boundary="This pathway offers education and stabilisation skills only. It is not trauma therapy and does not process "
             "memories. Trauma-focused treatments are delivered by trained professionals, and this pathway helps you find "
             "them.",
    professional_note="If difficult experiences are affecting your daily life, a professional assessment is strongly "
                      "recommended. Effective trauma-focused treatments exist. This pathway is best used alongside that "
                      "support.",
    sessions=[
        Session(
            id="D.1", week=1, title="Safety in the present comes first",
            objective="Understand common reactions after very hard experiences, and strengthen safety today.",
            intro="This pathway starts with the present, not the past. You won't be asked about what happened, now or later.",
            learn=["Common reactions after very hard experiences", "Why safety comes first", "What helps you feel safer today"],
            understand="After frightening or overwhelming experiences, many people notice changes: feeling on edge, sleeping "
                       "badly, being easily startled, avoiding certain places, feeling numb, or having memories that arrive "
                       "uninvited. These are common human reactions to events that were too much, not signs of weakness or "
                       "being 'broken'. For many people they ease with time and support. Whatever your experience, the first "
                       "step in recovery is feeling as safe and steady as possible in the present.",
            recognize="Feeling safer can mean many things: a safe place to live, people you trust, predictable routines, and "
                      "ways to calm your body and mind.",
            examples=["Knowing that the door is locked at night.",
                      "Having one person you can call.",
                      "A comforting object, song or prayer."],
            recognize_prompt="What helps you feel even a little safer today?",
            technique="present_safety",
            how="A present-day safety list gathers what helps you feel safer and calmer right now: people, places, objects, "
                "activities. It's something to turn to when you need it. If you are not safe right now, for example someone "
                "is hurting or threatening you, please use 'Need a moment' → 'I might not be safe' or call emergency services.",
            practice=["Write down people who help you feel safe or calm, even one.",
                      "Write down places where you feel calmer.",
                      "Write down objects, sounds, smells or activities that soothe you.",
                      "Choose where to keep this list so it's easy to find."],
            minutes=10,
            short=["Name one person who helps you feel safe.",
                   "Name one place or object that soothes you.",
                   "Keep them somewhere easy to find."],
            apply="Keep your safety list close this week. Notice one moment each day when you feel even slightly safe.",
            reflect="What did you notice about what helps you feel safe?",
            carry="Your reactions make sense. Safety in the present is where healing starts.",
            closing="Thank you for starting here. Go gently with yourself.",
            outside=Outside("A safe moment",
                            "Spend a few minutes somewhere you feel comfortable, doing something soothing from your list.",
                            "Noticing safety is as important as noticing threat.",
                            "What did you choose, and how did it feel?"),
            review_lead="When did you feel even a little safer this week?",
        ),
        Session(
            id="D.2", week=2, title="Grounding when things feel too close",
            objective="Practise a grounding skill for moments that feel overwhelming.",
            intro="Sometimes strong feelings or reminders can make the present feel far away. Grounding helps you come back.",
            learn=["Why grounding helps after hard experiences", "Outward and inward grounding", "Choosing what suits you"],
            understand="After difficult experiences, strong feelings can arrive suddenly, sometimes triggered by a sound, smell "
                       "or situation. It can feel as if the danger is happening now. Grounding reminds your mind and body "
                       "that you are here, now, and that this moment is different. It's a way to steady yourself; it doesn't "
                       "require you to think about the past.",
            recognize="You might benefit from grounding if you suddenly feel very afraid, numb, far away, or as if you're "
                      "somewhere else.",
            examples=["Feeling panicky after an unexpected loud noise.",
                      "Feeling spaced out or 'not really here'.",
                      "Feeling suddenly unsafe in a crowded place."],
            recognize_prompt="What kind of moments might grounding help with for you?",
            technique="grounding",
            how="Outward grounding uses your surroundings: name what you see, describe an object, say where you are and what "
                "the date is. Inward grounding uses the body, such as feeling your feet on the floor. Outward grounding is "
                "often easier after difficult experiences. Choose whatever feels safest.",
            practice=["Look around and say where you are, and today's date.",
                      "Name five things you can see, describing one in detail.",
                      "Name three sounds you can hear right now.",
                      "If it feels okay, press your feet into the floor and notice it holding you.",
                      "Say to yourself: 'I am here, it is today, and I am getting through this moment.'"],
            practice_alt="Skip any part that involves your body. Hold or describe a comforting object instead, or name "
                         "categories (five colours, five animals) to steady your attention.",
            minutes=6,
            short=["Say where you are and today's date.",
                   "Name five things you can see.",
                   "Say: 'I am here, it is today.'"],
            apply="Practise grounding once a day when you're calm, so it's familiar when you need it.",
            reflect="Which grounding method felt safest for you?",
            carry="However strong the feeling, you are here, today.",
            closing="Grounding is a skill. Practising when you're calm makes it easier to use when it counts.",
            outside=Outside("A grounding object",
                            "Choose a small object you can carry, such as a smooth stone, a ring or a keyring, to hold when "
                            "you need to ground yourself.",
                            "A physical reminder can help you reach for the skill.",
                            "What did you choose?"),
            review_lead="Which grounding method did you use this week?",
        ),
        Session(
            id="D.3", week=3, title="Your window of tolerance",
            objective="Notice when you're becoming overwhelmed or shut down, and what brings you back.",
            intro="This week you'll learn a simple way to understand your own stress responses.",
            learn=["The window of tolerance", "Signs of 'too much' and 'too little'", "What brings you back to steady"],
            understand="The 'window of tolerance' is a way clinicians describe the zone in which we can cope with feelings "
                       "and think clearly. Above the window, we can feel overwhelmed, panicky, angry or on high alert. Below "
                       "it, we can feel numb, frozen, flat or far away. After difficult experiences, the window can feel "
                       "narrower, so we leave it more easily. Knowing your signs helps you respond early.",
            recognize="Above the window might look like a racing heart or snapping at people. Below might look like numbness "
                      "or losing track of time.",
            examples=["Above: heart pounding, can't sit still, easily irritated.",
                      "Below: numb, foggy, hard to speak or move.",
                      "Inside: able to feel things and still think."],
            recognize_prompt="Do you tend to go above the window, below it, or both?",
            technique="window_of_tolerance",
            how="Write your own signs for each zone, and what helps bring you back. For 'too much', calming things often help, "
                "like grounding or slower breathing. For 'too little', gently activating things often help, like moving, "
                "cold water on your hands, or talking to someone.",
            practice=["Write two signs that you're above your window (too much).",
                      "Write two signs that you're below your window (too little).",
                      "Write one thing that helps you come down when it's too much.",
                      "Write one thing that helps you come up when it's too little."],
            minutes=10,
            short=["Name one sign of 'too much'.",
                   "Name one sign of 'too little'.",
                   "Name one thing that helps for each."],
            apply="This week, check in once a day: am I above, inside or below my window? If outside, try one thing from your list.",
            reflect="What helps you come back into your window?",
            carry="Leaving your window isn't failure. Noticing it is how you find your way back.",
            closing="Your window can widen with time, support and practice.",
            outside=Outside("A daily window check",
                            "Three times today, pause and ask: am I above, inside or below my window?",
                            "Regular check-ins help you notice early.",
                            "What did you notice?"),
            review_lead="When did you notice yourself leaving your window this week, and what helped?",
        ),
        Session(
            id="D.4", week=4, title="Why avoidance makes sense, and what it costs",
            objective="Understand avoidance with compassion, and know how professionals help with it safely.",
            intro="This session is about understanding, not changing anything. You won't be asked to face reminders.",
            learn=["Why we avoid reminders", "What avoidance can cost over time", "How trained therapists help, safely"],
            understand="After difficult experiences, avoiding reminders makes complete sense: it protects us from pain. In the "
                       "short term, it can help us get through the day. Over time, though, avoidance can shrink life, as more "
                       "places, people or activities are avoided, and it can keep fear going. Trauma-focused therapies help "
                       "with this gradually and safely, with a trained therapist, at a pace you agree. That work belongs "
                       "with a professional, not in an app.",
            recognize="Avoidance can be obvious, like not going to certain places, or subtle, like keeping very busy or "
                      "changing the subject.",
            examples=["Taking a much longer route to avoid a particular street.",
                      "Staying constantly busy so there's no quiet time.",
                      "Turning off the TV when certain topics come up."],
            recognize_prompt="Without going into any details, has avoidance made your life smaller in some way?",
            technique="avoidance_education",
            how="Understanding avoidance with kindness, rather than criticising yourself for it, is the goal this week. If "
                "you notice that avoidance is limiting your life, that's useful information to bring to a professional. You "
                "don't need to do anything about it on your own.",
            practice=["Read this sentence slowly: 'Avoiding things that remind me of painful times made sense. It was a way "
                      "to protect myself.'",
                      "Without describing any reminders, write how avoidance has helped you cope.",
                      "Write whether avoidance has made anything harder, such as places you miss or things you'd like to do.",
                      "Write one sentence of kindness to yourself about this."],
            minutes=8,
            short=["Read: 'Avoiding things made sense. It protected me.'",
                   "Write one way it has helped you cope.",
                   "Write one kind sentence to yourself."],
            apply="If you notice avoidance this week, respond with kindness rather than criticism. Note it for a future "
                  "conversation with a professional if you'd like.",
            reflect="What did you notice about how you speak to yourself about avoidance?",
            carry="Avoidance protected you. When you're ready, a trained professional can help you get your life back.",
            closing="This was a gentle session about a difficult topic. Take a moment for something soothing before moving on.",
            outside=Outside("Something soothing",
                            "Do one thing from your safety list today, just for comfort.",
                            "After thinking about difficult topics, it's important to steady yourself.",
                            "What did you do?"),
            review_lead="How did it feel to understand avoidance with kindness this week?",
        ),
        Session(
            id="D.5", week=5, title="Sleep, body and steadiness",
            objective="Build calming routines for evenings and sleep.",
            intro="Sleep is often affected after difficult experiences. This week focuses on steadier evenings.",
            learn=["Why sleep is affected", "A calming evening routine", "What to do when you can't sleep"],
            understand="When the mind has been on high alert, it can be hard to switch off at night. Sleep might be light, "
                       "disrupted, or troubled by bad dreams. A predictable, calming evening routine tells your body it's "
                       "safe to rest. If nightmares or poor sleep carry on for weeks, it's worth telling a doctor, because "
                       "there are effective treatments.",
            recognize="Signs your evenings need support: dreading bedtime, lying awake on alert, or needing the TV on to sleep.",
            examples=["Checking locks several times before bed.",
                      "Scrolling until very late to avoid lying in the dark.",
                      "Waking at the same time every night."],
            recognize_prompt="What's the hardest part of evenings or nights for you?",
            technique="routine_rhythm",
            how="Choose a wind-down time about an hour before bed. Include things that feel safe and soothing: dim lights, a "
                "warm drink without caffeine, a familiar show or music, prayer, or reading. Keep it similar each night. If you "
                "can't sleep, get up and do something calm in low light, then return to bed when sleepy.",
            practice=["Choose a wind-down start time.",
                      "Choose two or three calming activities for that hour.",
                      "Decide what will help you feel safe at bedtime, such as a light, a sound or an object.",
                      "Decide what you'll do if you wake and can't get back to sleep."],
            minutes=10,
            short=["Choose a wind-down time.",
                   "Choose one calming activity.",
                   "Choose one thing that helps you feel safe at bedtime."],
            apply="Follow your wind-down routine on at least four nights this week.",
            reflect="What helped your evenings feel steadier?",
            carry="Rest is part of healing. A steady evening is a kind thing to give yourself.",
            closing="If nightmares or sleep problems continue, a doctor can help; you don't have to manage them alone.",
            outside=Outside("Your wind-down hour",
                            "Tonight, follow the wind-down routine you planned.",
                            "Routines work through repetition.",
                            "How did the evening feel?"),
            review_lead="How were your evenings and sleep this week?",
        ),
        Session(
            id="D.6", week=6, title="Finding the right professional help",
            objective="Know which treatments can help, how to ask for them, and bring your skills into a plan.",
            intro="In this final core session you'll learn about professional treatment and put together your plan.",
            learn=["Which treatments are recommended", "How to find and ask for help", "Your personal plan for staying steady"],
            understand="International guidelines, including from NICE in the UK and the US VA/DoD, recommend trauma-focused "
                       "psychological therapies, such as trauma-focused CBT and EMDR, for post-traumatic stress. These are "
                       "delivered by trained therapists, often over several months, and many people find real relief. A good "
                       "therapist will start with safety and stabilisation, the skills you've practised here. You can ask a "
                       "doctor for an assessment, contact a licensed psychologist or psychiatrist, or use a support line to "
                       "find services where you live.",
            recognize="Signs it's time to seek professional support: reactions that disrupt work, sleep or relationships; "
                      "frequent nightmares or flashbacks; using alcohol or drugs to cope; or thoughts of harming yourself.",
            examples=["Struggling to work because of poor sleep and constant alertness.",
                      "Avoiding so many places that daily life is hard.",
                      "Feeling that nothing helps."],
            recognize_prompt="What would you want a professional to know about how things are for you now?",
            technique="treatment_pathway",
            how="Your plan brings together your safety list, grounding, window-of-tolerance signs, evening routine, the "
                "people you trust, and the professional help you'd like to look into. You can share it with a therapist if "
                "you choose.",
            practice=["Note the skills from this pathway that helped most.",
                      "Write your early signs of leaving your window.",
                      "Write who you can contact when things are hard.",
                      "Write one step towards professional help, such as booking a doctor's appointment or looking up a "
                      "licensed therapist.",
                      "Open 'My plan for staying well' to save it."],
            minutes=15,
            short=["Name the skill that helped most.",
                   "Name one person you can contact.",
                   "Write one step towards professional help."],
            apply="Take your one step towards professional help this week, if you feel ready. If not, keep it in your plan.",
            reflect="What do you want to carry with you from this pathway?",
            carry="You deserve support. Healing is possible, and you don't have to do it alone.",
            closing="Thank you for the courage it took to be here. Your plan is yours to keep, and to share if you choose.",
            outside=Outside("One step towards support",
                            "If you feel ready, take your step towards professional help today, or tell one trusted person "
                            "you're thinking about it.",
                            "Reaching out is a strong, practical act of care for yourself.",
                            "What step did you take, or what's holding you back?"),
            review_lead="Over six weeks, what has helped you feel steadier?",
        ),
    ],
    techniques=["present_safety", "grounding", "window_of_tolerance", "avoidance_education", "routine_rhythm",
                "treatment_pathway"],
)
