"""Audio Companion scripts. Text first: every script is readable on screen, and 'Listen' uses the device's own voices.

No recorded audio ships until voices are recorded and the scripts are clinically reviewed. Durations are estimates
(about 120 spoken words a minute plus the written pauses).
"""

V = "1.0"


def _a(key: str, title: str, purpose: str, refs: list[str], segments: list[tuple[str, int]], free: bool = True) -> dict:
    words = sum(len(t.split()) for t, _ in segments)
    seconds = round(words / 120 * 60) + sum(p for _, p in segments)
    return {"key": key, "title": title, "purpose": purpose, "version": V, "references": refs, "free": free,
            "segments": [{"text": t, "pause": p} for t, p in segments], "minutes": max(1, round(seconds / 60)),
            "languages": ["en"], "review": "Draft, pending clinical review"}


SCRIPTS: dict[str, dict] = {s["key"]: s for s in [
    _a("grounding", "Grounding", "Come back to the present when things feel like too much.", ["who_dwm"], [
        ("Find a position that's comfortable for you. You can keep your eyes open.", 3),
        ("Look around and notice five things you can see. Take your time with each one.", 15),
        ("Now notice three things you can hear. Near, or far away.", 12),
        ("Notice where you are. Say the name of the place to yourself, and today's day.", 6),
        ("If it feels okay, notice your feet on the floor, or your hands resting. If not, simply keep looking around you.", 8),
        ("You are here, and this is now. When you're ready, carry on with your day.", 3),
    ]),
    _a("morning", "Morning reflection", "Start the day with a gentle intention.", ["atjak_2015", "who_dwm"], [
        ("Good morning. Before the day begins, take a moment for yourself.", 3),
        ("Notice how you're feeling right now. There's no right answer.", 6),
        ("Think about one quality you'd like to bring to today. Perhaps patience, kindness, or courage.", 10),
        ("Picture one small moment today where you could show it.", 10),
        ("Whatever the day brings, you can come back to that quality. Have a gentle day.", 2),
    ]),
    _a("evening", "Evening reflection", "Close the day kindly.", ["kirby_2017"], [
        ("The day is ending. Let's take a moment to look back, gently.", 3),
        ("Bring to mind one thing that went reasonably well today, however small.", 10),
        ("Bring to mind one thing that was hard. You don't need to fix it. Just notice it.", 8),
        ("Say to yourself: 'I did what I could today. That is enough for now.'", 6),
        ("Let tomorrow look after tomorrow. Rest well.", 2),
    ]),
    _a("self_compassion", "Self-compassion", "Offer yourself the kindness you'd offer a friend.", ["kirby_2017", "ferrari_2019", "neff_2003"], [
        ("Bring to mind something you've been finding difficult. Not the hardest thing, just something.", 6),
        ("Say to yourself: 'This is a hard moment.'", 5),
        ("And: 'I'm not the only one. Other people feel this too.'", 5),
        ("Now offer yourself a kind sentence. Perhaps: 'May I be patient with myself.' Or: 'I'm doing my best.'", 10),
        ("If it felt strange, that's okay. Kindness gets easier with practice.", 2),
    ]),
    _a("mindfulness", "Mindful minutes", "Rest your attention on the present for a few minutes.", ["who_dwm"], [
        ("Sit comfortably. Let your eyes rest on a point in front of you, or close them if you prefer.", 4),
        ("Choose an anchor: the sounds around you, or the feeling of your breath. Either is fine.", 6),
        ("Rest your attention on it.", 20),
        ("When your mind wanders, that's normal. Gently bring it back, without judging yourself.", 25),
        ("Stay with your anchor a little longer.", 25),
        ("When you're ready, notice the room around you again.", 2),
    ]),
    _a("difficult_day", "For a difficult day", "Steady yourself when the day has been hard.", ["who_dwm", "who_pfa"], [
        ("Today has been hard. You don't have to pretend otherwise.", 3),
        ("Look around you and name three things you can see.", 10),
        ("Say to yourself: 'This is a difficult day. It is one day, and I am getting through it.'", 6),
        ("Think of one small thing that might help, even a little. A drink of water. A message to someone. Rest.", 10),
        ("If you're not safe, please contact emergency services or a crisis line now. Otherwise, go gently.", 2),
    ]),
    _a("sleep", "Winding down for sleep", "Settle the mind before sleep.", ["trauer_2015"], [
        ("Get comfortable. Let the day begin to fall away.", 4),
        ("Notice the surface beneath you, holding you up. You don't need to do anything.", 8),
        ("If thoughts about tomorrow come, imagine putting them on a shelf for the morning.", 10),
        ("Let your attention rest on the sounds of the room, or on slow, easy breaths.", 20),
        ("If you can't sleep after a while, it's okay to get up and do something calm until you feel sleepy.", 4),
        ("Rest now.", 2),
    ]),
]}
