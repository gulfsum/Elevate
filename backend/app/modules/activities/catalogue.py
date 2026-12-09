"""Everyday activities EUNOIA can suggest. Supportive wellness ideas, not treatments.

effort: 1 low, 2 moderate, 3 higher.  social: solo | either | together.  cost: free | low | paid.
novel: something new or adventurous.  mobility: needs walking or physical movement.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Activity:
    key: str
    title: str
    text: str
    category: str
    effort: int
    minutes: int
    social: str = "solo"
    cost: str = "free"
    outdoor: bool = False
    novel: bool = False
    mobility: bool = False


CATEGORIES = {
    "outside": "Get outside", "pleasures": "Simple pleasures", "connection": "Connection", "growth": "Personal growth",
    "relax": "Relaxation", "movement": "Movement", "solo_adventure": "Solo adventures",
}

A = Activity
CATALOGUE: list[Activity] = [
    A("morning_walk", "A peaceful walk", "Step outside for a slow walk. No destination, no rush.", "outside", 1, 15, outdoor=True, mobility=True),
    A("beach_visit", "Visit the beach", "Spend a little time by the water. Notice the sound of the waves.", "outside", 2, 60, "either", outdoor=True),
    A("watch_sunset", "Watch the sunset", "Find a spot with a view and watch the sky change colour.", "outside", 1, 20, "either", outdoor=True),
    A("park_sit", "Sit in a park", "Find a bench or patch of grass and simply be there for a while.", "outside", 1, 20, outdoor=True),
    A("scenic_drive", "Take a scenic drive", "Put on music you love and take the long way somewhere.", "outside", 1, 45, "either", "low", True),
    A("new_walk", "Walk somewhere new", "Pick a street or area you've never walked and explore it.", "outside", 2, 30, outdoor=True, novel=True, mobility=True),
    A("sunlight", "Fifteen minutes of sunlight", "Sit or stand in natural light for fifteen minutes, ideally earlier in the day.", "outside", 1, 15, outdoor=True),
    A("coffee", "Go grab a coffee", "Treat yourself to your favourite drink, somewhere you like.", "pleasures", 1, 20, "either", "low", True),
    A("new_cafe", "Try a new café", "Pick a café you've never been to and take your time there.", "pleasures", 2, 45, "either", "low", True, True),
    A("book_somewhere", "Read somewhere peaceful", "Take a book to a quiet spot and read a few pages.", "pleasures", 1, 30, outdoor=True),
    A("small_treat", "Buy yourself something small", "Something simple that would make today a little nicer.", "pleasures", 1, 20, cost="low"),
    A("bookstore", "Visit a bookstore", "Browse without needing to buy. Let something catch your eye.", "pleasures", 1, 30, cost="free", novel=True),
    A("playlist", "Listen to your favourite playlist", "Put on songs that feel like you. Let yourself enjoy them.", "pleasures", 1, 20),
    A("postponed_movie", "Watch that film you keep postponing", "Make it an event: a drink, a blanket, phone away.", "pleasures", 1, 120),
    A("call_someone", "Call someone you miss", "A short call can be enough. Just to hear their voice.", "connection", 1, 15, "together"),
    A("coffee_friend", "Coffee with a friend", "Is there someone you enjoy talking to? Maybe today is a good day for a coffee together.", "connection", 2, 60, "together", "low", True),
    A("dinner_together", "Dinner with someone you like", "Share a meal with someone whose company feels easy.", "connection", 2, 90, "together", "paid"),
    A("family_time", "Spend time with family", "Even a short visit or a meal together counts.", "connection", 2, 60, "together"),
    A("message_trusted", "Message someone you trust", "Send a simple message. It doesn't need to be deep.", "connection", 1, 5, "together"),
    A("read_ten", "Read ten pages", "Just ten pages of something you're curious about.", "growth", 1, 15),
    A("learn_something", "Learn one new thing", "A short video, article or lesson about something that interests you.", "growth", 1, 20, novel=True),
    A("new_hobby", "Try a new hobby", "Sketching, a puzzle, an instrument. Something just for fun, not for being good at it.", "growth", 2, 45, novel=True),
    A("three_things", "Write three things you appreciate", "Three small things from today. They can be very ordinary.", "growth", 1, 5),
    A("tidy_corner", "Tidy one small corner", "One drawer, one shelf or one surface. Stop when it's done.", "growth", 1, 15),
    A("cook_new", "Cook something new", "Pick a simple recipe you've never made and enjoy the process.", "growth", 2, 60, cost="low", novel=True),
    A("warm_shower", "Take a warm shower", "Let it be slow. Notice the warmth.", "relax", 1, 15),
    A("no_social", "An evening without social media", "Put your phone in another room for the evening.", "relax", 1, 120),
    A("calming_music", "Listen to calming music", "Something slow and gentle, with your eyes closed if you like.", "relax", 1, 15),
    A("comfort_film", "Watch a comforting film", "Something familiar that feels like a warm blanket.", "relax", 1, 100),
    A("quiet_spot", "Sit somewhere quiet", "Find a quiet place and give yourself a few minutes of stillness.", "relax", 1, 10),
    A("few_breaths", "Take a few slow breaths", "Breathe out a little longer than you breathe in, a few times.", "relax", 1, 3),
    A("favourite_drink", "Make your favourite drink", "Make it slowly, find somewhere comfortable and give yourself permission to slow down.", "relax", 1, 15),
    A("gentle_walk", "A gentle walk", "A short, easy walk around the block.", "movement", 1, 10, outdoor=True, mobility=True),
    A("stretching", "Beginner-friendly stretching", "A few gentle stretches. Move only in ways that feel good.", "movement", 1, 10),
    A("swim", "Go for a swim", "If it's available and right for you, a relaxed swim can feel freeing.", "movement", 2, 45, cost="low", mobility=True),
    A("cycling", "Try a bike ride", "An easy ride at your own pace.", "movement", 2, 30, outdoor=True, mobility=True),
    A("light_workout", "A light workout", "Something short you enjoy. Stop whenever you want.", "movement", 2, 20, mobility=True),
    A("explore_foot", "Explore on foot", "Wander somewhere interesting with no plan.", "movement", 2, 45, outdoor=True, novel=True, mobility=True),
    A("solo_breakfast", "Take yourself out for breakfast", "A table for one can be a lovely thing.", "solo_adventure", 2, 45, cost="low", outdoor=True, novel=True),
    A("museum", "Visit a museum or gallery", "Wander and stop at whatever draws you in.", "solo_adventure", 2, 90, "either", "low", novel=True, mobility=True),
    A("new_neighbourhood", "Explore a new neighbourhood", "Go somewhere you've never been and look around.", "solo_adventure", 3, 90, "either", outdoor=True, novel=True, mobility=True),
    A("sunrise", "Watch the sunrise", "Set an early alarm and watch the day begin.", "solo_adventure", 2, 30, outdoor=True, novel=True),
    A("hour_for_you", "An hour doing something you love", "Whatever you genuinely enjoy. No productivity required.", "solo_adventure", 1, 60),
]
BY_KEY = {a.key: a for a in CATALOGUE}
