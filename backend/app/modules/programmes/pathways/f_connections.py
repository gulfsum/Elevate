"""Pathway F: Building Better Connections. Communication, boundaries, relationships and social connection.
Draft, pending clinical review."""
from app.modules.programmes.pathways.model import Outside, Pathway, Session

PATHWAY = Pathway(
    key="better_connections", letter="F", name="Building Better Connections",
    short="Relationships and connection",
    objective="Over six weeks, map your connections, listen in ways that help people feel heard, ask for what you need, set "
              "kind boundaries, repair after conflict, and take small steps to grow your circle.",
    for_whom="Anyone feeling lonely or disconnected, or wanting healthier, closer relationships with family, friends or "
             "partners.",
    expect="One core session a week (10 to 15 minutes), one small real-world activity, and a short weekly reflection.",
    boundary="A self-guided wellbeing pathway. It is not couples or family therapy. If anyone in your life hurts, threatens "
             "or controls you, please contact a specialist support service; your safety comes first.",
    sessions=[
        Session(
            id="F.1", week=1, title="Why connection matters, and what gets in the way",
            objective="See the connections you have, and the ones you'd like more of.",
            intro="Connection is one of the strongest supports for wellbeing. This week you'll look at your own.",
            learn=["Why connection matters", "Different kinds of connection", "Mapping your circle"],
            understand="Large studies and a 2025 report by the World Health Organization link social connection with better "
                       "health and wellbeing, and loneliness with poorer health. Connection isn't only about having many "
                       "friends. It can be one close person, a few casual friendly faces, a community, a faith group, or "
                       "colleagues. Many things get in the way: busy lives, moving, shyness, past hurt, or simply losing touch.",
            recognize="Disconnection can show up as feeling lonely in a crowd, having no one to call with news, or realising "
                      "you haven't had a real conversation in a while.",
            examples=["Having many contacts but no one to talk to about something personal.",
                      "Losing touch with friends after moving or a new job.",
                      "Feeling close to family but having no friends of your own."],
            recognize_prompt="What kind of connection would you like more of?",
            technique="connection_mapping",
            how="A connection map has three rings. In the inner ring, put people you feel close to. In the middle, people you "
                "like and see sometimes. In the outer ring, friendly faces and communities. Then notice who you'd like more "
                "contact with.",
            practice=["Draw three rings, or make three lists: close, sometimes, friendly faces.",
                      "Add people and groups to each ring. Even one name counts.",
                      "Put a star next to anyone you'd like more contact with.",
                      "Choose one starred person or group for a small step this week."],
            minutes=10,
            short=["Name one person you feel close to.",
                   "Name one person you'd like more contact with.",
                   "Choose one small step towards them."],
            apply="Take one small step towards your starred person or group this week: a message, a comment, a hello.",
            reflect="What did you notice about your circle?",
            carry="Connection grows from small moments, repeated.",
            closing="Your map isn't a score. It's a starting point.",
            outside=Outside("A small hello",
                            "Send one short message to someone you've lost touch with, or say hello to a friendly face.",
                            "Small contacts keep connections alive.",
                            "Who did you reach out to, and how did it feel?"),
            review_lead="Which connection did you nurture this week?",
        ),
        Session(
            id="F.2", week=2, title="Listening that helps people feel heard",
            objective="Practise reflecting back what someone says before responding.",
            intro="Feeling heard is at the heart of feeling close. This week you'll practise a simple listening skill.",
            learn=["Why people often don't feel heard", "Reflective listening", "Listening without fixing"],
            understand="When someone shares something, we often jump to advice, reassurance, or our own story. These come from "
                       "good intentions but can leave the other person feeling unheard. Reflective listening means first "
                       "showing you understood: summarising what they said and how they might feel, before responding. "
                       "People who feel understood are more likely to feel close and to listen in return.",
            recognize="Signs you might not be listening fully: planning your reply while they talk, interrupting with advice, "
                      "or turning the conversation to yourself.",
            examples=["Friend: 'Work is awful.' Quick fix: 'You should quit.' Reflective: 'It sounds like work has been really "
                      "draining.'",
                      "Partner: 'You're always on your phone.' Defensive: 'No I'm not.' Reflective: 'You feel I'm not really "
                      "present.'",
                      "Parent: 'You never visit.' Reflective: 'You miss seeing me.'"],
            recognize_prompt="When do you find it hardest to listen without jumping in?",
            technique="reflective_listening",
            how="Listen to what someone says. Before replying, reflect it back in your own words: 'So it sounds like...' or "
                "'You feel...'. Then check: 'Is that right?' Only then share your thoughts, if they want them.",
            practice=["Choose one of the examples above.",
                      "Write your usual reply.",
                      "Write a reflective reply: 'It sounds like...' or 'You feel...'.",
                      "Add a check: 'Is that right?'",
                      "Plan one conversation this week where you'll try it."],
            minutes=10,
            short=["Think of a recent conversation.",
                   "Write what the person might have been feeling.",
                   "Write how you could reflect it back."],
            apply="In one conversation this week, reflect back what someone says before responding.",
            reflect="What happened when you reflected back before responding?",
            carry="Before fixing, show you've understood.",
            closing="Listening well is a gift. It's also a skill that gets easier.",
            outside=Outside("Reflect once",
                            "In one conversation today, reflect back what someone says before you reply.",
                            "One real try teaches more than reading about it.",
                            "How did the other person respond?"),
            review_lead="When did someone seem to feel heard by you this week?",
        ),
        Session(
            id="F.3", week=3, title="Saying what you need",
            objective="Practise making one clear, kind request.",
            intro="Hints and hopes are easy to miss. This week you'll practise asking for what you need, clearly.",
            learn=["Why hints don't work", "A simple structure for a request", "Handling a no"],
            understand="Many of us hint at what we need and hope others notice. When they don't, we feel hurt or resentful. A "
                       "clear request gives the other person a fair chance to respond. A useful structure is: describe the "
                       "situation without blame, say how you feel, and ask for one specific thing. A request can still be "
                       "refused; the goal is clarity, not control.",
            recognize="You might be hinting if you often feel disappointed others 'didn't notice', or say 'it's fine' when "
                      "it isn't.",
            examples=["Hint: sighing loudly at the dishes. Request: 'When the dishes pile up I feel overwhelmed. Could you do "
                      "them on weekdays?'",
                      "Hint: 'You're always busy.' Request: 'I miss our time together. Could we have dinner on Friday?'",
                      "Hint: going quiet. Request: 'I felt left out at lunch. Could you include me next time?'"],
            recognize_prompt="What's one need you've been hinting at rather than asking for?",
            technique="clear_request",
            how="Situation: describe what happens, without blame. Feeling: 'I feel...'. Request: one specific thing, starting "
                "with 'Could you...' or 'Would you be willing to...'. Keep it short.",
            practice=["Choose one need you'd like to express.",
                      "Write the situation in one sentence, without blame.",
                      "Write how you feel: 'I feel...'",
                      "Write one specific request: 'Could you...?'",
                      "Read it aloud. Would you feel okay hearing it?"],
            minutes=10,
            short=["Name one need.",
                   "Write: 'I feel...'",
                   "Write one request: 'Could you...?'"],
            apply="Make your request this week, in person or in a message.",
            reflect="How did it feel to ask clearly?",
            carry="People can't meet needs they don't know about.",
            closing="If the answer is no, you've still been honest and clear, and that matters.",
            outside=Outside("Make one request",
                            "Make the request you wrote, or a smaller one.",
                            "Asking is the skill. The outcome is partly up to the other person.",
                            "How did it go?"),
            review_lead="What did you ask for this week, and what happened?",
        ),
        Session(
            id="F.4", week=4, title="Boundaries in relationships",
            objective="Practise a kind, clear boundary with someone close.",
            intro="Close relationships need limits too. This week is about boundaries with the people you care about.",
            learn=["Why boundaries make relationships healthier", "Boundaries with people you love", "When boundaries aren't safe"],
            understand="Boundaries can feel unkind, especially with family or a partner, but healthy limits often make "
                       "relationships better. They prevent resentment and help both people know where they stand. A "
                       "boundary is about what you will do, not controlling the other person. If someone responds to "
                       "boundaries with threats, intimidation or violence, that's a sign of an unsafe relationship, and a "
                       "specialist service can help.",
            recognize="You might need a boundary if you feel drained after time with someone, often go along with things you "
                      "don't want, or feel you can't say no.",
            examples=["A relative who drops by unannounced every day.",
                      "A friend who only calls when they need something.",
                      "A partner who reads your messages."],
            recognize_prompt="With whom would a boundary help most?",
            technique="assertive_boundaries",
            how="Acknowledge the relationship ('I love seeing you'), state your limit ('I need you to call before coming over'), "
                "and if helpful, say what you'll do ('If you don't, I may not answer the door'). Keep it calm and short.",
            practice=["Choose one relationship and one small boundary.",
                      "Write an acknowledgement of the relationship.",
                      "Write your limit in one sentence.",
                      "Write what you'll do if the boundary isn't respected, if you want to.",
                      "Decide when you'll say it."],
            minutes=10,
            short=["Choose one boundary.",
                   "Write it in one sentence.",
                   "Decide when you'll say it."],
            apply="Set your boundary this week, if it feels safe to do so.",
            reflect="What did you notice before and after setting the boundary?",
            carry="Healthy limits make room for healthier closeness.",
            closing="If setting a boundary feels unsafe, trust that feeling and talk to a support service.",
            outside=Outside("One kind limit",
                            "Set your boundary, or a smaller version of it.",
                            "Practising with small limits builds confidence.",
                            "How did the other person respond?"),
            review_lead="Which boundary did you set this week, and how did the relationship feel afterwards?",
        ),
        Session(
            id="F.5", week=5, title="Repair after conflict",
            objective="Practise reconnecting after a disagreement.",
            intro="Every relationship has conflict. What matters most is how we repair.",
            learn=["Why repair matters more than avoiding conflict", "Three parts of a repair", "When repair isn't safe or possible"],
            understand="Disagreements are normal in any close relationship. What tends to matter is whether people can "
                       "reconnect afterwards. Repair isn't about deciding who was right. It's about acknowledging your part, "
                       "understanding the impact on the other person, and agreeing how to move forward. Repair is for "
                       "ordinary conflict; if a relationship involves fear, threats or violence, please seek specialist help.",
            recognize="Signs a repair might help: lingering tension after an argument, avoiding each other, or replaying it.",
            examples=["Still feeling cold towards a sibling after a disagreement last week.",
                      "Snapping at a colleague and then avoiding them.",
                      "An argument with a partner that was never talked about again."],
            recognize_prompt="Is there a conflict you'd like to repair?",
            technique="repair_conversation",
            how="A repair has three parts. Own your part: 'I'm sorry I raised my voice.' Name the impact: 'I imagine that felt "
                "hurtful.' Agree a next step: 'Can we talk about it calmly this weekend?' You can only own your own part.",
            practice=["Choose one ordinary conflict you'd like to repair.",
                      "Write what your part was, without excuses.",
                      "Write how it might have affected the other person.",
                      "Write one next step you could suggest.",
                      "Decide whether and when to reach out."],
            minutes=12,
            short=["Name your part in a conflict.",
                   "Name how it may have felt for them.",
                   "Write one next step."],
            apply="If it feels right and safe, try your repair this week.",
            reflect="What did you learn about yourself from thinking about repair?",
            carry="Repair builds trust more than never disagreeing.",
            closing="Not every repair goes as hoped. Offering it is still meaningful.",
            outside=Outside("Reach out to repair",
                            "If it feels right, send a message or have a short conversation to begin a repair.",
                            "Starting the repair is often the hardest part.",
                            "What happened?"),
            review_lead="What did you notice about conflict and repair this week?",
        ),
        Session(
            id="F.6", week=6, title="Growing your circle",
            objective="Plan small steps to keep connections growing, and bring your skills into a plan.",
            intro="In this final core session you'll plan how to keep building connection, and save your plan.",
            learn=["Small habits that keep connections alive", "Your early signs of withdrawing", "Your personal plan"],
            understand="Connections need regular, small attention: a message, a shared meal, showing up. When life gets hard, "
                       "many of us withdraw just when connection would help most. Knowing your early signs and having a few "
                       "easy steps ready makes it easier to stay connected. Your Support Circle in EUNOIA can hold the people "
                       "you'd turn to, and you decide everything about it.",
            recognize="Early signs of withdrawing might include not answering messages, cancelling plans, or feeling it's too "
                      "much effort.",
            examples=["Leaving messages unread for days.",
                      "Saying 'maybe next time' to every invitation.",
                      "Only talking to people online."],
            recognize_prompt="What's your earliest sign of pulling away from people?",
            technique="maintenance_planning",
            how="Your plan lists your connection habits, the skills that helped (listening, asking, boundaries, repair), your "
                "early signs of withdrawing, and who is in your Support Circle.",
            practice=["Write two small connection habits you'd like to keep, such as a weekly call or a monthly meal.",
                      "Note the skill from this pathway that helped most.",
                      "Write your early sign of withdrawing, and what you'll do.",
                      "If you'd like, add trusted people to your Support Circle. You decide who and what to share.",
                      "Open 'My plan for staying well' to save it."],
            minutes=12,
            short=["Name one connection habit to keep.",
                   "Name one sign of withdrawing.",
                   "Write what you'll do."],
            apply="Keep one connection habit going this week.",
            reflect="How do your relationships feel compared with six weeks ago?",
            carry="People need people. Small, steady steps keep you connected.",
            closing="Thank you for investing in your relationships. EUNOIA can support you, but it never replaces the people "
                    "in your life.",
            outside=Outside("Plan a shared moment",
                            "Arrange one shared moment for the coming week: a meal, a walk, a call.",
                            "Plans make connection happen.",
                            "What did you arrange?"),
            review_lead="Over six weeks, what has helped you feel more connected?",
        ),
    ],
    techniques=["connection_mapping", "reflective_listening", "clear_request", "assertive_boundaries",
                "repair_conversation", "maintenance_planning"],
)
