"""Pathway B: Finding Your Calm. Draws on WHO Doing What Matters, CBT and ACT. Draft, pending clinical review."""
from app.modules.programmes.pathways.model import Outside, Pathway, Session

PATHWAY = Pathway(
    key="finding_calm", letter="B", name="Finding Your Calm",
    short="Stress, worry and coping",
    objective="Over six weeks, recognise your stress early, learn to ground yourself, unhook from worrying thoughts, "
              "contain worry, and make room for difficult feelings while doing what matters.",
    for_whom="Anyone whose stress or worry is taking up more space than they'd like.",
    expect="One core session a week (10 to 15 minutes), one small real-world activity, and a short weekly reflection.",
    boundary="A self-guided wellbeing pathway. It is not treatment for an anxiety disorder. If anxiety stops you doing "
             "everyday things, please talk to a doctor or mental health professional.",
    sessions=[
        Session(
            id="B.1", week=1, title="What stress is doing",
            objective="Recognise how stress shows up in your body, thoughts, feelings and actions.",
            intro="Stress is a normal response to pressure. This week you'll get to know your own early signals.",
            learn=["What stress is for", "The four places stress shows up", "Why early signs matter"],
            understand="Stress is your body and mind getting ready to deal with a challenge. In short bursts it can help you "
                       "focus. When pressure goes on for a long time, or comes from many directions at once, the alarm can "
                       "stay switched on. Stress then shows up in four places: the body (tight shoulders, poor sleep), "
                       "thoughts (racing, catastrophising), feelings (irritable, tearful) and actions (snapping, withdrawing, "
                       "scrolling). Everyone's pattern is a little different.",
            recognize="Your first signs are often small and easy to dismiss: a clenched jaw, shorter replies, reaching for "
                      "your phone more often.",
            examples=["Body: a tight chest on Sunday evenings before the work week.",
                      "Thoughts: lying awake running through tomorrow's to-do list.",
                      "Actions: cancelling a walk because 'there's no time'."],
            recognize_prompt="Where do you usually notice stress first?",
            technique="stress_signals",
            how="A stress signal map is a short list of your own early signs in each of the four areas. Once you know your "
                "signals, you can respond earlier, when small things still help.",
            practice=["Think of a recent stressful day.",
                      "Write one or two signs you noticed in your body.",
                      "Write one or two in your thoughts.",
                      "Write one or two in your feelings and in what you did.",
                      "Circle the sign that usually comes first."],
            minutes=10,
            short=["Recall a recent stressful day.",
                   "Write one sign in your body and one in your thoughts.",
                   "Circle the one that comes first."],
            apply="This week, when you notice your first sign, simply name it: 'There's my stress signal.' Naming is enough.",
            reflect="What surprised you about your stress pattern?",
            carry="Stress is a signal, not a weakness. Noticing it early gives you more choices.",
            closing="Well done for looking at this honestly. Next week you'll learn a skill to use when you notice your signals.",
            outside=Outside("Signal spotting",
                            "Once today, when you feel pressure building, pause and name where you feel it.",
                            "Catching stress early is easier than calming it once it's at its peak.",
                            "Where did you notice it, and what was happening?"),
            review_lead="Which stress signal showed up most this week?",
        ),
        Session(
            id="B.2", week=2, title="Coming back to now",
            objective="Learn a grounding skill you can use anywhere.",
            intro="When stress or emotions are strong, it's easy to get pulled into a storm of thoughts. Grounding helps you "
                  "find your feet.",
            learn=["What grounding is", "Two ways to ground yourself", "When grounding helps most"],
            understand="When strong emotions hit, our attention gets pulled inward, into worries, memories or 'what ifs'. "
                       "Grounding gently brings attention back to the present: where you are, what you can see and hear, what "
                       "you're doing. It doesn't make difficult feelings disappear, but it can help you stay steady enough "
                       "to choose what to do next.",
            recognize="Grounding is useful when you feel swept away: heart racing, thoughts spinning, or feeling far away from "
                      "what's around you.",
            examples=["Feeling a wave of panic in a busy shop.",
                      "Being unable to stop thinking about an argument.",
                      "Feeling numb or 'not really there' after bad news."],
            recognize_prompt="When might grounding have helped you recently?",
            technique="grounding",
            how="One way to ground is to notice your surroundings: name what you can see, hear and touch. Another is to slow "
                "down and notice your feet on the floor and what you are doing right now. If focusing on your body feels "
                "uncomfortable, stay with what's around you instead. There's no wrong way.",
            practice=["Pause and look around. Name five things you can see.",
                      "Name three things you can hear, near or far.",
                      "Notice two things you can touch: your feet on the floor, the chair, your clothes.",
                      "Name where you are and what day it is.",
                      "Notice how you feel now, without needing it to be different."],
            practice_alt="If noticing your body doesn't feel right, describe one object near you in detail instead: its "
                         "colour, shape, texture and what it's used for.",
            minutes=5,
            short=["Name five things you can see.",
                   "Name three things you can hear.",
                   "Say where you are and what day it is."],
            apply="Use grounding once a day this week, ideally when you notice one of your stress signals.",
            reflect="Which part of grounding helped you most?",
            carry="You can always come back to the present, one thing you can see at a time.",
            closing="Grounding gets stronger with practice. Try it when you're calm, so it's familiar when you need it.",
            outside=Outside("Ground somewhere new",
                            "Try grounding once outside your home: on a walk, at work, in a queue.",
                            "Practising in different places makes the skill easier to use anywhere.",
                            "Where did you try it, and how did it go?"),
            review_lead="When did grounding help you this week, even a little?",
        ),
        Session(
            id="B.3", week=3, title="Unhooking from difficult thoughts",
            objective="Notice and name difficult thoughts so they have less grip.",
            intro="Some thoughts hook us and pull us away from what we're doing. This week you'll practise unhooking.",
            learn=["What it means to be 'hooked'", "Noticing and naming thoughts", "Returning to what you're doing"],
            understand="Everyone has difficult thoughts and feelings. We get 'hooked' when a thought grabs our attention and "
                       "starts steering what we do, like a fish on a line. Trying to push thoughts away often makes them "
                       "stronger. Unhooking is different: you notice the thought, name it, and gently turn your attention "
                       "back to what you were doing and who you're with.",
            recognize="You're probably hooked when you've stopped noticing what's around you, when you're replaying the same "
                      "thought, or when you're acting on a thought you didn't choose.",
            examples=["Missing what a friend is saying because you're thinking about work.",
                      "Refusing an invitation because the thought 'I'll be awkward' took over.",
                      "Scrolling for an hour to escape a worrying thought."],
            recognize_prompt="What kind of thought hooks you most often?",
            technique="unhooking",
            how="Unhooking has three steps. Notice: catch that you've been hooked. Name: say to yourself 'I'm having the "
                "thought that...' or 'here's worry again'. Return: bring your attention back to what you're doing, noticing "
                "where you are and who is with you. You may need to do this many times; that's the practice.",
            practice=["Bring to mind a thought that often hooks you.",
                      "Say it to yourself in its usual form, for example 'I'm going to fail'.",
                      "Now say: 'I'm having the thought that I'm going to fail.'",
                      "Then: 'I notice I'm having the thought that I'm going to fail.'",
                      "Look around and name one thing you're about to do next. Return your attention to it."],
            minutes=7,
            short=["Catch one thought that hooks you.",
                   "Say: 'I'm having the thought that...'",
                   "Return your attention to what's in front of you."],
            apply="This week, when you notice you're hooked, try naming it: 'there's that worry again'. Then return to what you "
                  "were doing.",
            reflect="What changed, if anything, when you put 'I'm having the thought that' in front?",
            carry="You don't have to win against a thought. You can notice it and carry on.",
            closing="Unhooking is a skill, not a switch. Every time you notice you've been hooked, you're practising.",
            outside=Outside("Unhook during something you enjoy",
                            "During one ordinary activity today (a meal, a conversation, a walk), notice when your mind "
                            "drifts and gently bring it back.",
                            "Unhooking matters most when it gives you back moments that matter.",
                            "What did you notice when you came back to the moment?"),
            review_lead="Which thought did you manage to unhook from this week?",
        ),
        Session(
            id="B.4", week=4, title="Worry with a time and place",
            objective="Contain worry so it takes less of your day, and act on what you can.",
            intro="Worry can feel like it needs your attention right now. This week you'll learn to give it a time and place.",
            learn=["Why worry spreads through the day", "Postponing worry", "Sorting worries you can act on from ones you can't"],
            understand="Worry tries to solve problems in advance. Sometimes that's helpful: it reminds us to pay a bill or "
                       "prepare for an interview. But a lot of worry is about things we can't control or that may never "
                       "happen, and it can take over whole days. Giving worry a set time teaches your mind that it doesn't "
                       "have to respond to every worry the moment it appears.",
            recognize="Unhelpful worry often starts with 'what if', jumps from one concern to the next, and leaves you more "
                      "tense rather than with a plan.",
            examples=["'What if I get ill? What if I can't work? What if I can't pay the rent?'",
                      "Checking the news over and over to feel prepared.",
                      "Lying in bed planning conversations that may never happen."],
            recognize_prompt="What do you tend to worry about most?",
            technique="worry_postponement",
            how="Choose a 15-minute worry time each day, not close to bedtime. When a worry comes up outside that time, jot "
                "it down and tell yourself 'I'll think about this later'. In your worry time, look at the list. For each "
                "worry, ask: can I do something about this? If yes, write the first small step. If not, practise letting it "
                "go, using unhooking from last week.",
            practice=["Choose your worry time: a time and place for 15 minutes each day.",
                      "Write down three worries on your mind right now.",
                      "For each, ask: is there something I can do about this?",
                      "If yes, write the first small step and when you'll do it.",
                      "If not, practise saying 'I'm having the thought that...' and returning to the present."],
            minutes=12,
            short=["Write your biggest worry right now.",
                   "Ask: can I do something about it?",
                   "If yes, write one small step. If not, unhook and return to now."],
            apply="Use your worry time on at least three days this week. Postpone worries that come up outside it.",
            reflect="What happened when you postponed a worry?",
            carry="Worry can wait for its time. Most of your day can belong to something else.",
            closing="If worry time felt hard to stick to, that's normal. The postponing is the skill, even if you only manage "
                    "it sometimes.",
            outside=Outside("One worry, one step",
                            "Pick one worry you can do something about, and take its first small step today.",
                            "Acting on solvable worries shrinks them more than thinking about them.",
                            "What step did you take, and how do you feel about that worry now?"),
            review_lead="How did giving worry its own time change your days?",
        ),
        Session(
            id="B.5", week=5, title="Making room for difficult feelings",
            objective="Practise allowing a feeling to be there while you carry on with what matters.",
            intro="Some feelings can't be fixed or switched off. This week is about making room for them.",
            learn=["Why fighting feelings often backfires", "How to make room for a feeling", "Doing what matters, with the feeling"],
            understand="When a painful feeling shows up, it's natural to fight it, avoid it, or try to distract from it. "
                       "Sometimes that helps briefly, but feelings that are fought often come back stronger, and avoiding "
                       "them can shrink our lives. Making room means letting the feeling be there, observing it with "
                       "curiosity, and continuing to act on what matters to you. It doesn't mean liking the feeling or "
                       "giving up on change.",
            recognize="You might be fighting a feeling if you're exhausted from keeping it down, if you're avoiding places or "
                      "people because of it, or if distraction has stopped working.",
            examples=["Staying home to avoid feeling anxious, and then feeling lonely.",
                      "Keeping busy all the time so sadness can't catch up.",
                      "Drinking or scrolling to numb stress."],
            recognize_prompt="Which feeling do you find yourself fighting most?",
            technique="making_room",
            how="Notice the feeling and name it: 'here's sadness'. Get curious about it: where is it, how big is it, does it "
                "move or change? Let it be there, as if making space for it, without needing it to go. Then bring your "
                "attention to one thing you care about doing next.",
            practice=["Bring to mind a mildly difficult feeling, not the hardest.",
                      "Name it: 'Here's ...' (worry, sadness, frustration).",
                      "Get curious: if this feeling had a shape, size or colour, what would it be?",
                      "Imagine making a little more room for it, without pushing it away.",
                      "Choose one small thing you care about doing next, and do it with the feeling there."],
            practice_alt="If noticing where a feeling sits in your body is uncomfortable, simply name the feeling and describe "
                         "it in words, like the weather: 'stormy', 'grey', 'heavy'.",
            minutes=8,
            short=["Name the feeling: 'Here's ...'",
                   "Let it be there without fighting it.",
                   "Do one small thing that matters, with the feeling present."],
            apply="Once this week, when a difficult feeling shows up, try making room for it rather than fighting it, and "
                  "carry on with something that matters.",
            reflect="What was it like to let a feeling be there?",
            carry="Feelings come and go like weather. You can keep walking in the rain.",
            closing="Making room is gentle work. Go at your own pace.",
            outside=Outside("Do what matters, feelings included",
                            "Do one thing you've been putting off because of how it makes you feel. Bring the feeling with you.",
                            "Doing what matters while feeling uncomfortable is how life grows bigger again.",
                            "What did you do, and what happened to the feeling?"),
            review_lead="What did you do this week even though a difficult feeling was there?",
        ),
        Session(
            id="B.6", week=6, title="Your calm toolkit",
            objective="Bring your skills together into a plan for staying steady.",
            intro="This final core session brings together your stress signals, grounding, unhooking, worry time and making "
                  "room into one plan.",
            learn=["Which skill fits which moment", "Your early warning signs", "Your personal plan for staying well"],
            understand="Stress will come and go. The skills you've practised work best when you know which one to reach for. "
                       "Grounding helps in the storm. Unhooking helps when a thought takes over. Worry time contains "
                       "worry. Making room helps with feelings that can't be fixed. A plan makes it easier to remember all "
                       "this when you're stressed.",
            recognize="Look back at your stress signals from week one. Those are your early warnings.",
            examples=["Signal: tight shoulders and short temper. Skill: grounding, then a short walk.",
                      "Signal: lying awake planning. Skill: write it down for tomorrow's worry time.",
                      "Signal: avoiding friends. Skill: make room for the anxiety and send one message."],
            recognize_prompt="Which skill do you think you'll use most?",
            technique="maintenance_planning",
            how="Your plan pairs your early signals with the skills that help, adds people you can talk to, and notes where to "
                "get professional help if stress becomes too much.",
            practice=["Write your two most common stress signals.",
                      "Match each with the skill that helps most.",
                      "Add one thing that helps you recover on hard days.",
                      "Name one person you can talk to, and one professional option if you need more support.",
                      "Open 'My plan for staying well' to save it."],
            minutes=12,
            short=["Name your most common stress signal.",
                   "Name the skill that helps most.",
                   "Save it in your plan."],
            apply="Use your plan at least once this week, without waiting for the app to remind you.",
            reflect="What has changed in how you respond to stress?",
            carry="Calm isn't the absence of stress. It's knowing how to find your feet.",
            closing="Thank you for this time. Your skills and your plan are yours to keep.",
            outside=Outside("Teach it to someone",
                            "Show someone you trust one skill you've learned, or explain it to them.",
                            "Teaching a skill is one of the best ways to remember it.",
                            "Which skill did you share?"),
            review_lead="Over six weeks, what has helped you most with stress?",
        ),
    ],
    techniques=["stress_signals", "grounding", "unhooking", "worry_postponement", "making_room", "maintenance_planning"],
)
