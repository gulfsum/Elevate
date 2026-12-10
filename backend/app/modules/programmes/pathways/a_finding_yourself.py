"""Pathway A: Finding Yourself Again. Draft, pending clinical review."""
from app.modules.programmes.pathways.model import Outside, Pathway, Session

PATHWAY = Pathway(
    key="finding_yourself", letter="A", name="Finding Yourself Again",
    short="Self-esteem, self-compassion and confidence",
    objective="Over six weeks, notice your inner critic, answer it more fairly and kindly, reconnect with what you value "
              "about yourself, and build confidence through small actions you choose.",
    for_whom="Anyone who is hard on themselves, doubts their worth, or feels they've lost touch with who they are.",
    expect="One core session a week (about 15 minutes), one small real-world activity, and a short weekly reflection.",
    boundary="A self-guided wellbeing pathway. It is not therapy and does not treat depression or any other condition.",
    sessions=[
        Session(
            id="A.1", week=1, title="The voice in your head",
            objective="Hear your inner voice clearly, without having to change it yet.",
            intro="Most of us talk to ourselves all day. For many people that voice is harsher than anything they would say to "
                  "someone else. This week is only about listening.",
            learn=["Where self-talk comes from", "How to catch it in the moment", "Why noticing comes before changing"],
            understand="Self-talk is the running commentary in your mind: 'that went fine', 'you always mess this up', "
                       "'nobody noticed'. It forms over years, from what we heard growing up, from setbacks and from comparing "
                       "ourselves with others. Because it is so familiar, it sounds like the truth rather than one voice among "
                       "many. Noticing it, word for word, is the first step to having a choice about how much to believe it.",
            recognize="Harsh self-talk often shows up after small mistakes, before something new, or when you compare yourself "
                      "with someone else. It tends to use words like 'always', 'never', 'should' and 'stupid'.",
            examples=["After sending an email with a typo: 'You're so careless. Everyone will think you're incompetent.'",
                      "Looking in the mirror before going out: 'There's no point, you look awful.'",
                      "After a friend didn't reply: 'They're probably sick of you.'"],
            recognize_prompt="Which of these sounds most like your own inner voice, or what does yours say instead?",
            technique="self_talk_noticing",
            how="Noticing self-talk means pausing, catching the exact words, and writing them down without arguing with them. "
                "Writing turns a blur of feeling into a sentence you can look at. You're not trying to fix anything yet.",
            practice=["Think back over the last day or two to a moment you felt bad about yourself.",
                      "Write down, as closely as you can, the exact words your mind said.",
                      "Next to it, note the tone: was it angry, disappointed, mocking, worried?",
                      "Ask yourself, gently: would I say this to a friend in the same situation?"],
            minutes=8,
            short=["Recall one recent moment you felt bad about yourself.",
                   "Write the exact words your mind used.",
                   "Ask: would I say this to a friend?"],
            apply="Three times this week, when you notice a drop in how you feel about yourself, pause and catch the words. "
                  "A note on your phone is enough.",
            reflect="What did you notice about the tone of your inner voice?",
            carry="You are the one hearing the voice, which means you are more than the voice.",
            closing="That's all for this session. Listening honestly to yourself takes courage.",
            outside=Outside("Catch it in the wild",
                            "Once today, when your inner voice is critical, write the sentence down exactly. Nothing else.",
                            "Catching self-talk in real moments is more useful than remembering it later.",
                            "Was it easier or harder to catch than you expected?"),
            review_lead="What did your inner voice say most often this week?",
        ),
        Session(
            id="A.2", week=2, title="Thoughts are not verdicts",
            objective="Weigh up one harsh thought and find a fairer view.",
            intro="Last week you listened. This week you'll take one harsh thought and look at it the way a fair judge would.",
            learn=["Common thinking traps", "How to weigh up a thought", "What a balanced thought sounds like"],
            understand="Our minds take shortcuts, especially when we feel low or stressed. Some common ones: all-or-nothing "
                       "thinking ('if it's not perfect, it's a failure'), mind-reading ('they think I'm boring'), and "
                       "labelling ('I'm useless'). These shortcuts feel true because they come with strong feelings. Looking "
                       "at the evidence on both sides doesn't mean forcing positive thinking. It means being as fair to "
                       "yourself as you would be to anyone else.",
            recognize="A thought is probably a thinking trap when it is a sweeping label, when it predicts what others think "
                      "without evidence, or when it ignores everything that went reasonably well.",
            examples=["'I'm useless at my job' after one difficult meeting (labelling, ignoring the rest of the year).",
                      "'She thinks I'm annoying' when she was quiet (mind-reading).",
                      "'I didn't finish everything, so today was a waste' (all-or-nothing)."],
            recognize_prompt="Is there a thinking trap you fall into more than others?",
            technique="balanced_thinking",
            how="Pick one thought and rate how much you believe it, from 0 to 100. List the facts that support it, then the "
                "facts that don't. Then write a sentence that takes both lists into account. A balanced thought is usually "
                "longer and less dramatic than the original. That's a good sign.",
            practice=["Choose one harsh thought from last week. Write it down and rate how strongly you believe it (0 to 100).",
                      "List the facts that support it. Facts only, not feelings.",
                      "List the facts that don't fit it, including things a friend might point out.",
                      "Write a more balanced sentence that includes both sides.",
                      "Re-rate how strongly you believe the original thought now."],
            minutes=12,
            short=["Write one harsh thought.",
                   "Write one fact that doesn't fit it.",
                   "Write a fairer version in one sentence."],
            apply="When a harsh thought shows up this week, ask one question: 'What would I say to a friend who thought this?'",
            reflect="Did your belief in the original thought change, even a little?",
            carry="A feeling of certainty is not the same as evidence.",
            closing="If the balanced thought didn't feel true yet, that's normal. Fairness grows with practice.",
            outside=Outside("Ask someone you trust",
                            "If it feels okay, ask someone who knows you to name one thing they appreciate about you. Write "
                            "it down exactly as they said it, and don't argue with it.",
                            "Other people's views are evidence your inner critic tends to leave out.",
                            "What was it like to hear it?"),
            review_lead="Which thinking trap did you catch most this week?",
        ),
        Session(
            id="A.3", week=3, title="A kinder voice",
            objective="Practise responding to difficulty the way you would respond to a friend.",
            intro="This week is about building a second voice: one that is warm and honest at the same time.",
            learn=["What self-compassion is, and isn't", "The three parts of a self-compassion break", "Why kindness helps you grow"],
            understand="Self-compassion means treating yourself with the care you'd offer someone you love when they are "
                       "struggling. Many people worry it will make them lazy or self-indulgent. Research suggests the opposite: "
                       "people who are kinder to themselves after setbacks tend to try again, while harsh self-criticism often "
                       "leads to avoidance. Self-compassion is not pretending things are fine. It's acknowledging they're hard "
                       "and responding with support.",
            recognize="You might need a kinder voice when you replay a mistake, when you feel ashamed, or when you're pushing "
                      "yourself to keep going while exhausted.",
            examples=["Replaying something awkward you said hours ago.",
                      "Telling yourself to 'get over it' when you're upset.",
                      "Feeling you don't deserve a break until everything is done."],
            recognize_prompt="When do you find it hardest to be kind to yourself?",
            technique="self_compassion_break",
            how="A self-compassion break has three short steps. First, name the moment: 'this is hard right now'. Second, "
                "remember you're not alone: 'other people feel this too'. Third, offer yourself a kind sentence, the kind of "
                "thing you'd say to a friend. Some people like to place a hand somewhere comforting; that part is optional.",
            practice=["Bring to mind a small difficulty, not the hardest thing in your life.",
                      "Say to yourself, silently or aloud: 'This is a hard moment.'",
                      "Then: 'Struggling is part of being human. I'm not the only one.'",
                      "Then offer one kind sentence, such as 'It makes sense I feel this way' or 'I'll get through this, one "
                      "step at a time.'",
                      "Notice how that felt, even if it felt strange."],
            minutes=7,
            short=["Name it: 'This is hard right now.'",
                   "Remember: 'Other people feel this too.'",
                   "Offer one kind sentence to yourself."],
            apply="Use the three steps once this week, in a real moment of difficulty. It can take less than a minute.",
            reflect="What did the kinder voice say? What did it feel like to hear it?",
            carry="You can be honest with yourself and kind to yourself at the same time.",
            closing="If kindness felt uncomfortable, that's common. It often gets easier with repetition.",
            outside=Outside("A small act of care",
                            "Do one small, ordinary thing that takes care of you today: a proper lunch break, a walk, an early "
                            "night. Do it on purpose, as an act of kindness to yourself.",
                            "Self-compassion is also something you do, not only something you say.",
                            "What did you choose, and how did it feel?"),
            review_lead="When did you manage to be a little kinder to yourself this week?",
        ),
        Session(
            id="A.4", week=4, title="Who you are beyond the critic",
            objective="Name the qualities you value in yourself and want to live by.",
            intro="When the inner critic has been loud for a long time, it can be hard to remember who you are underneath it.",
            learn=["The difference between values and goals", "How values support a steadier sense of self",
                   "Finding your values in everyday moments"],
            understand="Goals are things you can finish, such as getting a job or losing weight. Values are qualities you can "
                       "live by every day, such as kindness, curiosity, honesty or courage. When self-worth depends only on "
                       "goals and other people's approval, it rises and falls with every result. Values give a steadier "
                       "foundation, because you can act on them today, whatever is happening.",
            recognize="Your values often show up in what makes you proud, what upsets you when it's missing, and what you "
                      "admire in others.",
            examples=["Feeling angry when someone is treated unfairly may point to fairness.",
                      "Being the friend people call in a crisis may point to loyalty or care.",
                      "Losing track of time learning something may point to curiosity."],
            recognize_prompt="What's one moment you felt quietly proud of how you acted?",
            technique="values_clarification",
            how="Look at moments that mattered to you and ask what quality you were showing. Choose two or three values that "
                "feel most like you. Then describe what living by one of them would look like on an ordinary day.",
            practice=["Write down two moments in your life when you felt most like yourself.",
                      "For each, ask: what quality was I showing? (for example kindness, courage, creativity, loyalty, faith, "
                      "curiosity)",
                      "Pick the two or three qualities that matter most to you right now.",
                      "For one of them, write one small way you could show it this week."],
            minutes=12,
            short=["Recall one moment you felt most like yourself.",
                   "Name the quality you were showing.",
                   "Choose one small way to show it this week."],
            apply="Do the small value-based action you wrote down, however small, and notice how it feels to act from your "
                  "values rather than from fear of judgement.",
            reflect="Which value feels most like the real you?",
            carry="Your worth isn't a score. It shows up in how you choose to live.",
            closing="Keep your values somewhere you'll see them. They'll come back in the final week.",
            outside=Outside("Live one value for a day",
                            "Choose one value from this session and look for one moment today to act on it.",
                            "Acting on a value is how it becomes part of who you are, rather than an idea.",
                            "What did you do, and what did you notice?"),
            review_lead="Which value did you act on this week, and what happened?",
        ),
        Session(
            id="A.5", week=5, title="Confidence follows action",
            objective="Test one self-doubting prediction with a small step you choose.",
            intro="Many people wait to feel confident before they act. Often it works the other way round.",
            learn=["Why confidence usually comes after action", "How to plan a small experiment",
                   "How to learn from the result, whatever it is"],
            understand="Self-doubt makes predictions: 'I'll embarrass myself', 'I won't be able to', 'they'll say no'. If we "
                       "always avoid the situation, we never find out whether the prediction was right, so the doubt stays. "
                       "A small, planned experiment gives your mind new evidence. The aim is not to prove you're brilliant, "
                       "but to find out what actually happens.",
            recognize="Self-doubt often shows up as putting things off, over-preparing, or saying 'maybe later' to things "
                      "you'd quite like to do.",
            examples=["Not speaking in meetings because 'my idea is probably stupid'.",
                      "Not applying for something because 'they'd never pick me'.",
                      "Not asking a question because 'I should already know this'."],
            recognize_prompt="What's one thing you'd like to do but keep holding back from?",
            technique="behavioural_experiment",
            how="Choose something small and safe that your self-doubt says will go badly. Write down exactly what you predict, "
                "and how strongly you believe it. Do it. Then compare what happened with what you predicted. Whatever the "
                "result, you learn something real.",
            practice=["Choose one small, safe thing your self-doubt says you can't do or will go badly. Keep it small.",
                      "Write your prediction: 'If I do this, I think ... will happen.' Rate your belief from 0 to 100.",
                      "Decide when you'll try it this week.",
                      "Afterwards, write what actually happened and re-rate your belief."],
            minutes=10,
            short=["Pick one small thing self-doubt says you can't do.",
                   "Write what you fear will happen.",
                   "Choose when you'll try it."],
            apply="Carry out your experiment this week. If it feels too big when the moment comes, make it smaller rather "
                  "than dropping it.",
            reflect="How did what happened compare with what you predicted?",
            carry="You don't need to feel confident to take a small step. The step builds the confidence.",
            closing="Whatever happens with your experiment, trying it is the achievement.",
            outside=Outside("Your experiment",
                            "Carry out the small experiment you planned. If it's too much today, choose an even smaller "
                            "version.",
                            "Real experience changes beliefs more than thinking alone.",
                            "What happened, and what did you learn about your prediction?"),
            review_lead="What did your experiment teach you about your self-doubt?",
        ),
        Session(
            id="A.6", week=6, title="Carrying yourself forward",
            objective="Bring together what helped into a plan you own, so you can keep going without the app.",
            intro="This is the last core session of this pathway. It's about keeping what you've built.",
            learn=["Which skills helped you most", "How to spot early signs of the old patterns",
                   "How to build your personal plan for staying well"],
            understand="Old patterns of self-criticism often return under stress, tiredness or big changes. That isn't "
                       "failure; it's how habits work. What matters is noticing early and knowing what helps. A short written "
                       "plan makes that easier, because when you're struggling it's hard to remember what used to work. "
                       "The plan is also a way of trusting yourself: you are the person who knows what helps you.",
            recognize="Early signs that the critic is getting louder again might include more 'shoulds', avoiding things you'd "
                      "enjoy, or replaying conversations.",
            examples=["Starting to cancel plans because 'I'm not good company'.",
                      "Comparing yourself on social media more than usual.",
                      "Working late again to prove you're good enough."],
            recognize_prompt="What would be your earliest sign that the old voice is getting louder?",
            technique="maintenance_planning",
            how="Your plan has a few short parts: the skills that helped, your early signs, what you'll do when you notice "
                "them, who you can talk to, and where to get professional help if you need it. You'll fill it in on the next "
                "screen and can change it any time.",
            practice=["Look back at the last five weeks. Which one or two skills helped most?",
                      "Write two early signs that the old patterns are returning.",
                      "For each sign, write one thing you'll do.",
                      "Name one person you could talk to, and one place to find professional support if needed.",
                      "Open 'My plan for staying well' to save it. You can edit it whenever you like."],
            minutes=15,
            short=["Name the one skill that helped most.",
                   "Name one early sign of old patterns.",
                   "Write one thing you'll do when you notice it."],
            apply="Put your plan somewhere easy to find. Try one of your skills this week without being prompted by the app.",
            reflect="What do you want to remember about yourself from these six weeks?",
            carry="You found these skills once. You can come back to them whenever you need.",
            closing="Thank you for taking this time for yourself. You don't need EUNOIA to keep going; your plan is yours.",
            outside=Outside("Tell someone, or tell yourself",
                            "Share one thing you learned in this pathway with someone you trust, or write yourself a short "
                            "note to read in a month.",
                            "Saying what you learned helps it stick.",
                            "What did you choose to say?"),
            review_lead="Looking back over six weeks, what has changed in how you speak to yourself?",
        ),
    ],
    techniques=["self_talk_noticing", "balanced_thinking", "self_compassion_break", "values_clarification",
                "behavioural_experiment", "maintenance_planning"],
)
