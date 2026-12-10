"""'I Need a Moment' flows. Deterministic, free on every plan, no sign-in needed.

Principles (pending clinical review):
- No diagnosis, no diagnostic questions, nothing stored except a safety event if danger is detected.
- Every screen can be stopped. Body-based steps are always optional and have an outward alternative.
- 'A difficult memory came up' never asks about the memory: orientation, grounding, soothing and support only.
- Danger (the 'I might not be safe' button, or risk words in anything typed) goes straight to the safety protocol.
Informed by WHO Psychological First Aid (look, listen, link) and WHO Doing What Matters.
"""

V = "1.0"
OUTWARD_GROUNDING = ["Look around and name five things you can see.", "Name three sounds you can hear.",
                     "Say where you are and what day it is."]
BODY_ALT = "If noticing your body doesn't feel right, skip this and describe one object near you instead: its colour, " \
           "shape and what it's for."
ONE_THING = ["Have a glass of water", "Step outside or open a window", "Wash your face or hands",
             "Put on a song you find soothing", "Message someone you trust", "Make a hot drink"]

FLOWS: dict[str, dict] = {f["key"]: f for f in [
    {"key": "overwhelmed", "label": "I feel overwhelmed", "version": V, "references": ["who_pfa", "who_dwm"],
     "steps": [
         {"type": "text", "title": "Let's slow things down", "text": "When everything feels like too much, you don't have to "
          "solve it all right now. For the next few minutes, the only job is this moment."},
         {"type": "grounding", "title": "Come back to where you are", "steps": OUTWARD_GROUNDING},
         {"type": "breathing", "title": "Slower breathing (optional)", "optional": True,
          "text": "If it feels okay, breathe in gently through your nose, and let the out-breath be a little longer than the "
                  "in-breath. Do this a few times. Stop if you feel dizzy.", "alternative": BODY_ALT},
         {"type": "one_thing", "title": "Choose one small thing", "text": "Pick one small thing you can do in the next ten "
          "minutes. Just one.", "options": ONE_THING},
         {"type": "contact", "title": "You don't have to do this alone", "text": "If someone you trust is around, it can help "
          "to tell them you're having a hard moment. You choose whether and how."},
         {"type": "end", "title": "You got through this moment", "text": "Things may still feel heavy, and that's okay. You "
          "can come back here whenever you need."},
     ]},
    {"key": "racing_thoughts", "label": "My thoughts won't stop", "version": V, "references": ["who_dwm", "watkins_2008"],
     "steps": [
         {"type": "text", "title": "A busy mind", "text": "When thoughts race, it can feel as if you have to follow every one. "
          "You don't. Let's give them somewhere to go."},
         {"type": "write", "title": "Empty your head (optional)", "prompt": "Write down whatever is spinning, as fast and messy "
          "as you like. This isn't saved: it disappears when you leave this screen.", "optional": True},
         {"type": "text", "title": "Name them", "text": "Try saying to yourself: 'I'm having the thought that...' in front of "
          "the loudest thought. Notice the thought, then let it be there in the background."},
         {"type": "grounding", "title": "Come back to now", "steps": OUTWARD_GROUNDING},
         {"type": "text", "title": "Park it for later", "text": "If a worry needs action, choose a time later today or tomorrow "
          "to think about it properly. Until then, it can wait."},
         {"type": "end", "title": "Your thoughts can wait", "text": "If racing thoughts come often, Pathway B (Finding Your "
          "Calm) and Pathway E (Learning to Let Go) have skills that can help."},
     ]},
    {"key": "anxious", "label": "I'm feeling anxious", "version": V, "references": ["who_dwm", "nice_cg113"],
     "steps": [
         {"type": "text", "title": "Anxiety rises, and it falls", "text": "Anxiety is very uncomfortable, but it is your "
          "body's alarm system, and it does pass. You don't have to make it go away. Let's help it settle."},
         {"type": "grounding", "title": "Notice where you are", "steps": OUTWARD_GROUNDING},
         {"type": "breathing", "title": "Slower breathing (optional)", "optional": True,
          "text": "Breathe in gently, and let the out-breath be longer. Some people count four in and six out. Stop if you "
                  "feel dizzy.", "alternative": BODY_ALT},
         {"type": "text", "title": "Make a little room", "text": "Try naming it: 'Here's anxiety.' Let it be there, like "
          "weather passing through, while you choose one thing to do next."},
         {"type": "one_thing", "title": "One small next step", "text": "What's one small thing you could do now?", "options": ONE_THING},
         {"type": "end", "title": "Well done for staying with it", "text": "If anxiety often stops you doing everyday things, "
          "talking to a doctor or therapist can really help."},
     ]},
    {"key": "lonely", "label": "I feel lonely", "version": V, "references": ["who_social_2025", "kirby_2017"],
     "steps": [
         {"type": "text", "title": "Loneliness is painful", "text": "Feeling lonely is a common, human experience, and it "
          "says nothing bad about you. It's a signal that you need connection, like hunger is a signal you need food."},
         {"type": "text", "title": "A kind word to yourself", "text": "Try saying: 'This is a lonely moment. Many people feel "
          "this way. I deserve connection and kindness, including from myself.'"},
         {"type": "contact", "title": "Reach out, in a small way", "text": "Is there anyone you could send a short message to? "
          "It doesn't need to be about how you feel. A simple 'thinking of you' counts."},
         {"type": "one_thing", "title": "Other small ways to feel connected",
          "options": ["Go somewhere with people around, like a café or park", "Call a family member",
                      "Join an online or local group about something you enjoy", "Talk to a neighbour or shopkeeper",
                      "Listen to a voice you love: a podcast, a recording, a prayer"]},
         {"type": "professional", "title": "Someone to talk to", "text": "Support lines are there for people who just need to "
          "talk, not only for emergencies."},
         {"type": "end", "title": "Connection grows in small steps", "text": "Pathway F (Building Better Connections) can help "
          "you grow your circle over time."},
     ]},
    {"key": "difficult_memory", "label": "A difficult memory came up", "version": V,
     "references": ["who_pfa", "nice_ng116", "vadod_ptsd_2023"],
     "steps": [
         {"type": "text", "title": "You're safe to stop here", "text": "You don't need to think about the memory or describe "
          "it. We'll focus only on the present, and on helping you feel steadier."},
         {"type": "orientation", "title": "This is now", "text": "Say to yourself: 'That was then. This is now.' Then say where "
          "you are, today's date, and one thing you'll do later today."},
         {"type": "grounding", "title": "Notice what's around you", "steps": OUTWARD_GROUNDING + ["Hold something "
          "comforting or with an interesting texture, if you have one."]},
         {"type": "one_thing", "title": "Something soothing", "text": "Choose one soothing thing to do next.",
          "options": ["A warm drink", "A soothing song or recitation", "Wrap yourself in a blanket", "Step outside",
                      "Open My Comfort List", "Message someone you trust"]},
         {"type": "contact", "title": "Someone you trust", "text": "You can tell someone you trust that you're having a hard "
          "moment. You don't need to explain why."},
         {"type": "professional", "title": "When memories keep returning", "text": "If difficult memories often intrude or "
          "affect sleep, work or relationships, effective treatments exist, delivered by trained professionals. Pathway D "
          "explains how to find them."},
         {"type": "end", "title": "You came back to the present", "text": "Go gently for the rest of the day."},
     ]},
    {"key": "unsure", "label": "I don't know what I'm feeling", "version": V, "references": ["who_dwm"],
     "steps": [
         {"type": "text", "title": "That's okay", "text": "Sometimes feelings are mixed, numb or hard to name. You don't have "
          "to work it out. Let's just take a moment."},
         {"type": "grounding", "title": "Arrive here", "steps": OUTWARD_GROUNDING},
         {"type": "feelings", "title": "Any words that fit? (optional)", "optional": True,
          "text": "Tap any words that feel close, or none. Nothing is saved.",
          "options": ["Tired", "Numb", "Restless", "Sad", "Tense", "Irritable", "Empty", "Worried", "Heavy", "Mixed"]},
         {"type": "text", "title": "Too much, or too little?", "text": "If it feels like too much, slowing down and grounding "
          "may help. If it feels like too little, gentle movement, fresh air or talking to someone may help."},
         {"type": "one_thing", "title": "One kind thing", "options": ONE_THING},
         {"type": "end", "title": "Thank you for checking in with yourself", "text": "Not knowing is allowed. Noticing is "
          "already something."},
     ]},
    {"key": "listen", "label": "I just need someone to listen", "version": V, "references": ["who_pfa"],
     "steps": [
         {"type": "text", "title": "Wanting to be heard is human", "text": "EUNOIA is an app, so it can't truly listen the way "
          "a person can. Here are ways to be heard."},
         {"type": "contact", "title": "Someone you trust", "text": "A friend, family member or someone from your faith "
          "community may be glad you reached out. You choose what to say."},
         {"type": "professional", "title": "A listening line", "text": "Support lines listen without judgement. You don't have "
          "to be in crisis to call."},
         {"type": "write", "title": "Or write it out (optional)", "prompt": "Write whatever you need to say. It isn't saved and "
          "nobody reads it.", "optional": True},
         {"type": "companion", "title": "Talk it through with the AI companion",
          "text": "If you've turned it on, the companion can help you put things into words. It's an AI, not a person or a "
                  "therapist."},
         {"type": "end", "title": "You deserve to be heard", "text": "Reaching out is a strength."},
     ]},
]}

ORDER = ["overwhelmed", "racing_thoughts", "anxious", "lonely", "difficult_memory", "unsure", "listen"]
QUESTION = "What would help you most right now?"
