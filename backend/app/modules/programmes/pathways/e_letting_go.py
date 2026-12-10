"""Pathway E: Learning to Let Go. Rumination, acceptance, self-compassion and boundaries. Draft, pending clinical review."""
from app.modules.programmes.pathways.model import Outside, Pathway, Session

PATHWAY = Pathway(
    key="letting_go", letter="E", name="Learning to Let Go",
    short="Overthinking, acceptance and boundaries",
    objective="Over six weeks, notice when thinking goes in circles, shift from 'why' to 'how', let thoughts pass, accept "
              "what you can't control with kindness, and protect your peace with boundaries.",
    for_whom="Anyone who replays conversations, dwells on the past, or finds it hard to let things go.",
    expect="One core session a week (10 to 15 minutes), one small real-world activity, and a short weekly reflection.",
    boundary="A self-guided wellbeing pathway. It is not therapy. If you're grieving or dwelling on something very "
             "painful, a counsellor or therapist can help.",
    sessions=[
        Session(
            id="E.1", week=1, title="When thinking goes in circles",
            objective="Tell the difference between helpful thinking and going in circles.",
            intro="Thinking things through can be helpful. Sometimes, though, it turns into going round and round. This week "
                  "you'll learn to tell the difference.",
            learn=["Helpful vs unhelpful repetitive thinking", "Signs you're going in circles", "One question that helps"],
            understand="Researchers distinguish between repetitive thinking that helps, such as planning or working through a "
                       "problem, and repetitive thinking that keeps us stuck, such as asking 'why did this happen to me?' "
                       "over and over, replaying conversations, or comparing how things are with how they should be. The "
                       "unhelpful kind tends to be abstract, judgemental and leaves us feeling worse without a plan.",
            recognize="You're probably going in circles if you've been thinking about the same thing for a long time, haven't "
                      "reached any new conclusions, and feel worse rather than clearer.",
            examples=["Replaying an argument and what you should have said.",
                      "Asking 'why am I like this?' again and again.",
                      "Going over a decision long after it was made."],
            recognize_prompt="What topic does your mind return to most often?",
            technique="rumination_noticing",
            how="When you notice yourself dwelling, ask: 'Is this thinking helping me solve something, or am I going in "
                "circles?' If it's helping, carry on and make a plan. If it's going in circles, it's time to try something "
                "different, which you'll learn over the coming weeks.",
            practice=["Think of a topic your mind keeps returning to.",
                      "Write what you usually think about it, in a sentence or two.",
                      "Ask: has thinking about this led to a plan or new understanding?",
                      "Ask: how do I usually feel after thinking about it?",
                      "Decide: is this helpful thinking or going in circles?"],
            minutes=10,
            short=["Name one topic your mind keeps returning to.",
                   "Ask: is this helping me solve something?",
                   "Decide: helpful thinking or going in circles?"],
            apply="Three times this week, when you notice yourself dwelling, ask: 'Is this helping, or going in circles?'",
            reflect="What did you notice about your dwelling?",
            carry="Not every thought needs to be solved. Some just need to be noticed.",
            closing="Noticing dwelling is the first skill. You don't need to stop it yet.",
            outside=Outside("Catch a circle",
                            "Once today, notice when your mind starts going over the same ground, and ask the question.",
                            "Catching it in real time is the skill.",
                            "What was the topic, and what did you decide?"),
            review_lead="When did you notice yourself going in circles this week?",
        ),
        Session(
            id="E.2", week=2, title="From 'why' to 'how'",
            objective="Shift from abstract 'why' questions to concrete, practical thinking.",
            intro="'Why' questions often keep us stuck. This week you'll practise asking different ones.",
            learn=["Why 'why' keeps us stuck", "Concrete questions that help", "Turning dwelling into a next step"],
            understand="Questions like 'Why does this always happen to me?' or 'Why can't I just be happy?' rarely have "
                       "satisfying answers, so the mind keeps asking. Research suggests that thinking in a more concrete, "
                       "specific way, such as 'What exactly happened? What can I do next?', tends to be more constructive "
                       "and less upsetting than abstract dwelling.",
            recognize="Abstract questions are usually 'why' questions about yourself or life in general. Concrete questions "
                      "ask 'what', 'how', 'when' about a specific situation.",
            examples=["Abstract: 'Why do I always mess things up?' Concrete: 'What exactly went wrong in that meeting, and "
                      "what could I try next time?'",
                      "Abstract: 'Why does nobody like me?' Concrete: 'Who did I enjoy seeing recently, and when could I see "
                      "them again?'",
                      "Abstract: 'Why am I so tired all the time?' Concrete: 'What time did I go to bed this week?'"],
            recognize_prompt="What's a 'why' question you often ask yourself?",
            technique="why_to_how",
            how="Take a 'why' question and turn it into three concrete questions: What exactly happened? How did it unfold, "
                "step by step? What is one small thing I can do next? Answer each briefly.",
            practice=["Write one 'why' question you often ask yourself.",
                      "Rewrite it as: 'What exactly happened?' Answer in one or two sentences.",
                      "Then: 'How did it unfold, step by step?' Answer briefly.",
                      "Then: 'What is one small thing I can do next?'"],
            minutes=10,
            short=["Write one 'why' question.",
                   "Turn it into: 'What can I do next?'",
                   "Write one small next step."],
            apply="When you notice a 'why' question this week, swap it for 'what can I do next?'",
            reflect="How did it feel to switch from 'why' to 'how'?",
            carry="'What can I do next?' usually helps more than 'why?'",
            closing="Some questions, like grief, don't have quick answers. It's okay to bring those to someone you trust.",
            outside=Outside("One concrete step",
                            "Take the small next step you wrote down.",
                            "Action turns dwelling into progress.",
                            "What did you do?"),
            review_lead="Which 'why' question did you turn into a next step this week?",
        ),
        Session(
            id="E.3", week=3, title="Letting thoughts pass",
            objective="Practise watching thoughts come and go without holding on.",
            intro="Thoughts come and go on their own, unless we grab hold of them. This week is about loosening your grip.",
            learn=["Thoughts as passing events", "A visualisation for letting thoughts pass", "What to do when you get caught"],
            understand="Our minds produce thousands of thoughts a day. Most pass by without us noticing. Some we grab hold of "
                       "and turn over again and again. Letting thoughts pass means observing them like cars passing on a "
                       "road, or clouds moving across the sky: noticing them, but not jumping in. "
                       "You don't need to empty your mind or stop thinking; the aim is to hold thoughts more lightly.",
            recognize="You've grabbed hold of a thought when you're arguing with it, analysing it, or feeling pulled along by it.",
            examples=["Noticing a thought about tomorrow and then twenty minutes later still planning.",
                      "Trying hard not to think about something and thinking about it more.",
                      "Getting caught up in a story about what someone meant."],
            recognize_prompt="What kind of thought is hardest for you to let pass?",
            technique="unhooking",
            how="Sit comfortably and imagine thoughts as cars passing on a road, or clouds drifting by. When a thought comes, "
                "notice it, perhaps label it ('planning', 'worrying', 'remembering'), and let it pass. When you notice you've "
                "followed a thought, gently come back to watching. Getting caught is part of the practice.",
            practice=["Sit comfortably. Eyes open or closed, whatever feels right.",
                      "Imagine sitting by a road, watching cars pass, or watching clouds drift.",
                      "When a thought comes, give it a one-word label, like 'planning' or 'worry'.",
                      "Let it pass by, like a car or a cloud.",
                      "When you notice you've followed a thought, gently come back. Continue for three to five minutes."],
            practice_alt="If visualising is hard, write each thought on a piece of paper as it arrives, label it, and put it "
                         "aside.",
            minutes=7,
            short=["Notice a thought.",
                   "Label it with one word.",
                   "Let it pass and return to what you're doing."],
            apply="Practise letting thoughts pass for three minutes on three days this week.",
            reflect="What happened when you let thoughts pass instead of holding them?",
            carry="You can notice a thought without having to follow it.",
            closing="If your mind was busy, that's normal. Coming back is the practice.",
            outside=Outside("Clouds on a walk",
                            "On a short walk, notice thoughts as they come, label them, and return your attention to what "
                            "you can see.",
                            "Letting go is easier when there's something to come back to.",
                            "What did you notice?"),
            review_lead="Which thoughts were easiest and hardest to let pass this week?",
        ),
        Session(
            id="E.4", week=4, title="Accepting what you can't change",
            objective="Separate what you can control from what you can't, and meet the second with kindness.",
            intro="Some of what we dwell on is out of our hands. This week is about accepting that, gently.",
            learn=["What acceptance is and isn't", "Sorting what you can and can't control", "Meeting the hard parts with kindness"],
            understand="Acceptance doesn't mean approving of what happened, giving up, or tolerating harm. It means "
                       "acknowledging what is true right now, including what you can't change, so you can put your energy "
                       "where it can make a difference. Often what we can't change still hurts, and that's where "
                       "self-compassion helps: being kind to yourself about a situation you wish were different.",
            recognize="Signs you're fighting something you can't change: thinking 'it shouldn't be like this' over and over, "
                      "feeling exhausted by it, or waiting for someone else to change.",
            examples=["Replaying how a past decision should have gone.",
                      "Waiting for a family member to apologise.",
                      "Being frustrated that a situation at work is unfair."],
            recognize_prompt="What's one situation you keep wishing were different?",
            technique="control_sorting",
            how="Draw two circles. In the inner circle, write what you can influence: your actions, words, choices. In the "
                "outer circle, write what you can't control: other people's choices, the past, outcomes. Choose one action "
                "from the inner circle. For the outer circle, offer yourself a kind sentence.",
            practice=["Think of the situation you keep wishing were different.",
                      "Write what parts of it you can influence.",
                      "Write what parts are outside your control.",
                      "Choose one small action from what you can influence.",
                      "For what you can't control, say: 'This is hard, and I wish it were different. I can be kind to "
                      "myself about it.'"],
            minutes=10,
            short=["Name one thing you can't control in this situation.",
                   "Name one thing you can.",
                   "Offer yourself a kind sentence about the rest."],
            apply="Take the one action you chose this week, and use the kind sentence when you notice yourself fighting the rest.",
            reflect="What changed when you separated what you can and can't control?",
            carry="Put your energy where it can make a difference, and your kindness where it can't.",
            closing="Acceptance is a practice, not a single decision. Be patient with yourself.",
            outside=Outside("One thing in your control",
                            "Do the one small action you chose from your circle of influence.",
                            "Acting on what you can control is freeing.",
                            "What did you do, and how did it feel?"),
            review_lead="What did you manage to let go of this week, even a little?",
        ),
        Session(
            id="E.5", week=5, title="Boundaries that protect your peace",
            objective="Practise saying no or setting a limit, kindly and clearly.",
            intro="Some of what we dwell on comes from situations where our limits weren't respected, by others or by "
                  "ourselves. This week is about boundaries.",
            learn=["What boundaries are", "How to say no kindly", "Handling guilt after setting a limit"],
            understand="Boundaries are the limits we set on what we will and won't do, and how we're willing to be treated. "
                       "Without them, we can end up resentful, exhausted, and replaying situations where we said yes but "
                       "meant no. A boundary is about your own actions, not controlling others. Feeling guilty after setting "
                       "one is common and doesn't mean it was wrong. If someone in your life is controlling or violent, "
                       "boundaries can be risky: please contact a specialist support service instead.",
            recognize="You might need a boundary if you often feel resentful, say yes when you mean no, or feel drained after "
                      "certain interactions.",
            examples=["Agreeing to extra work every time, then resenting it.",
                      "Answering messages late at night because you feel you must.",
                      "Lending money you can't afford to lend."],
            recognize_prompt="Where in your life do you most need a boundary?",
            technique="assertive_boundaries",
            how="A kind, clear boundary has three parts: acknowledge the other person ('Thanks for asking'), state your limit "
                "simply ('I can't take that on this week'), and, if you want, offer an alternative ('I could help next "
                "month'). You don't need a long explanation.",
            practice=["Choose one small situation where you'd like to set a limit. Start small.",
                      "Write a short acknowledgement.",
                      "Write your limit in one sentence.",
                      "Add an alternative if you want to.",
                      "Read it aloud to yourself once or twice."],
            minutes=10,
            short=["Choose one small situation.",
                   "Write your limit in one sentence.",
                   "Say it aloud once."],
            apply="Set one small boundary this week. Notice any guilt, and remind yourself that protecting your peace is okay.",
            reflect="What feelings came up when you set a boundary?",
            carry="Saying no to some things is saying yes to yourself.",
            closing="Boundaries get easier with practice. Start with the small ones.",
            outside=Outside("One small no",
                            "Set one small boundary today, using the words you practised.",
                            "Small boundaries build the confidence for bigger ones.",
                            "How did the other person respond, and how did you feel?"),
            review_lead="Which boundary did you set this week, and how did it feel afterwards?",
        ),
        Session(
            id="E.6", week=6, title="Carrying lightness forward",
            objective="Bring your letting-go skills into a plan you can keep.",
            intro="This last core session brings together everything you've practised.",
            learn=["Which skills help you let go", "Your early signs of dwelling", "Your personal plan for staying well"],
            understand="Dwelling and overthinking can return, especially during stress or uncertainty. That's normal. What "
                       "changes is how quickly you notice and what you do next. A plan reminds you of the skills that help "
                       "most, so that when your mind starts going over the same ground again, you don't have to work out "
                       "what to do from scratch. It also notes when to talk to someone, because some things are easier to "
                       "let go of once they've been said out loud.",
            recognize="Early signs might include replaying conversations at night, more 'why' questions, or saying yes when "
                      "you mean no.",
            examples=["Lying awake replaying the day.",
                      "Asking 'why me?' more often.",
                      "Feeling resentful after agreeing to things."],
            recognize_prompt="What's your earliest sign of getting stuck again?",
            technique="maintenance_planning",
            how="Your plan pairs your early signs with the skills that help: the 'is this helping?' question, 'why to how', "
                "letting thoughts pass, the control circles, or a boundary.",
            practice=["Write your two earliest signs of dwelling.",
                      "For each, choose the skill that helps most.",
                      "Name one person you can talk things through with.",
                      "Note where you'd find a counsellor or therapist if you needed one.",
                      "Open 'My plan for staying well' to save it."],
            minutes=12,
            short=["Name your earliest sign of dwelling.",
                   "Name the skill that helps.",
                   "Save it in your plan."],
            apply="Use one skill from your plan this week, without being reminded.",
            reflect="What feels lighter than six weeks ago?",
            carry="You can't stop every thought, but you can choose which ones to follow.",
            closing="Thank you for this time. Your plan is yours to keep.",
            outside=Outside("Something light",
                            "Do something today just because it brings you lightness or joy.",
                            "Letting go makes room for what matters.",
                            "What did you choose?"),
            review_lead="Over six weeks, what has helped you let go?",
        ),
    ],
    techniques=["rumination_noticing", "why_to_how", "unhooking", "control_sorting", "assertive_boundaries",
                "maintenance_planning"],
)
