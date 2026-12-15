"""Curated starter catalogue of real songs by real artists.

Rules for this file:
- Only well-known, released recordings. Title and artist exactly as commonly released.
- `explicit` is True only where we are confident the main release is explicit, None where unknown. With a
  connected provider, official metadata (including explicit flags and artwork) comes from the provider and wins.
- No audio, no previews, no artwork stored here. We only link out to search pages on legitimate services.
- The AI never adds tracks. New tracks are added here by people, then verified through the provider.
"""
from dataclasses import dataclass
from urllib.parse import quote

METADATA_STATUS = "Curated starter metadata. Verified against the music provider when an account is connected."

CATEGORIES = {
    "peaceful_morning": {"title": "Peaceful Morning", "chip": "Peaceful", "line": "For gentle mornings, clarity and a fresh start."},
    "quiet_evenings": {"title": "Quiet Evenings", "chip": "Late night", "line": "For slowing down and enjoying a peaceful evening."},
    "confidence": {"title": "Confidence & Self-worth", "chip": "Confident", "line": "For feeling confident, motivated and powerful."},
    "hope": {"title": "When You Need a Little Hope", "chip": "Hopeful", "line": "For encouragement and emotional uplift."},
    "nostalgia": {"title": "Nostalgia", "chip": "Nostalgic", "line": "For memories, familiar sounds and connection."},
    "main_character": {"title": "Main Character Energy", "chip": "Motivated", "line": "For drives, adventures and enjoying life."},
    "arabic_soul": {"title": "Arabic Soul", "chip": "Arabic soul", "line": "Timeless voices and modern classics."},
    "deep_reflection": {"title": "Deep Reflection", "chip": "Reflective", "line": "For thoughtful moments and introspection."},
}

GENRES = {"pop": "Pop", "rnb": "R&B", "alternative": "Alternative", "indie": "Indie", "hiphop": "Hip-hop", "rock": "Rock",
          "soul": "Soul", "folk": "Folk & acoustic", "jazz": "Jazz", "electronic": "Electronic", "arabic": "Arabic",
          "classical": "Classical & instrumental"}
LANGUAGES = {"en": "English", "ar": "Arabic", "instrumental": "Instrumental"}


@dataclass(frozen=True)
class Track:
    key: str
    title: str
    artist: str
    genre: str
    moods: tuple[str, ...]
    language: str = "en"
    energy: int = 3            # 1 calm .. 5 high
    familiar: bool = True      # a widely known hit (used for "familiar vs discover")
    explicit: bool | None = None

    @property
    def query(self) -> str:
        return f"{self.title} {self.artist.split(' feat.')[0]}"

    def links(self) -> dict:
        q = quote(self.query)
        return {"spotify": f"https://open.spotify.com/search/{q}",
                "apple_music": f"https://music.apple.com/search?term={q}",
                "youtube_music": f"https://music.youtube.com/search?q={q}"}


_T = Track
TRACKS: tuple[Track, ...] = (
    # Peaceful Morning
    _T("coldplay-yellow", "Yellow", "Coldplay", "alternative", ("peaceful_morning", "nostalgia"), energy=2, explicit=False),
    _T("frank-ocean-pink-white", "Pink + White", "Frank Ocean", "rnb", ("peaceful_morning",), energy=2),
    _T("sza-good-days", "Good Days", "SZA", "rnb", ("peaceful_morning", "confidence", "hope"), energy=2),
    _T("norah-jones-sunrise", "Sunrise", "Norah Jones", "jazz", ("peaceful_morning",), energy=1, explicit=False),
    _T("billie-eilish-ocean-eyes", "ocean eyes", "Billie Eilish", "pop", ("peaceful_morning", "quiet_evenings"), energy=1, explicit=False),
    _T("beatles-here-comes-the-sun", "Here Comes the Sun", "The Beatles", "rock", ("peaceful_morning", "hope"), energy=2, explicit=False),
    _T("jack-johnson-banana-pancakes", "Banana Pancakes", "Jack Johnson", "folk", ("peaceful_morning",), energy=2, explicit=False),
    _T("paper-kites-bloom", "Bloom", "The Paper Kites", "folk", ("peaceful_morning",), energy=1, familiar=False, explicit=False),
    _T("corinne-bailey-rae-put-your-records-on", "Put Your Records On", "Corinne Bailey Rae", "soul", ("peaceful_morning", "nostalgia"), energy=2, explicit=False),
    _T("bill-withers-lovely-day", "Lovely Day", "Bill Withers", "soul", ("peaceful_morning", "hope"), energy=3, explicit=False),
    _T("vance-joy-riptide", "Riptide", "Vance Joy", "indie", ("peaceful_morning", "main_character"), energy=3, explicit=False),
    _T("jvke-golden-hour", "golden hour", "JVKE", "pop", ("peaceful_morning", "quiet_evenings"), energy=2, explicit=False),
    # Quiet Evenings
    _T("frank-ocean-self-control", "Self Control", "Frank Ocean", "rnb", ("quiet_evenings", "deep_reflection"), energy=1),
    _T("weeknd-die-for-you", "Die For You", "The Weeknd", "rnb", ("quiet_evenings",), energy=2),
    _T("lana-young-and-beautiful", "Young and Beautiful", "Lana Del Rey", "alternative", ("quiet_evenings", "deep_reflection"), energy=1, explicit=False),
    _T("arctic-monkeys-i-wanna-be-yours", "I Wanna Be Yours", "Arctic Monkeys", "indie", ("quiet_evenings",), energy=2, explicit=False),
    _T("cas-apocalypse", "Apocalypse", "Cigarettes After Sex", "indie", ("quiet_evenings",), energy=1, familiar=False, explicit=False),
    _T("cas-sweet", "Sweet", "Cigarettes After Sex", "indie", ("quiet_evenings",), energy=1, familiar=False),
    _T("khalid-location", "Location", "Khalid", "rnb", ("quiet_evenings",), energy=2),
    _T("sza-snooze", "Snooze", "SZA", "rnb", ("quiet_evenings",), energy=2),
    _T("daniel-caesar-best-part", "Best Part", "Daniel Caesar feat. H.E.R.", "rnb", ("quiet_evenings",), energy=1, explicit=False),
    _T("daniel-caesar-japanese-denim", "Japanese Denim", "Daniel Caesar", "rnb", ("quiet_evenings",), energy=1, familiar=False),
    _T("norah-jones-come-away-with-me", "Come Away With Me", "Norah Jones", "jazz", ("quiet_evenings",), energy=1, explicit=False),
    _T("childish-gambino-redbone", "Redbone", "Childish Gambino", "rnb", ("quiet_evenings", "main_character"), energy=2),
    _T("lana-love", "Love", "Lana Del Rey", "alternative", ("quiet_evenings", "hope"), energy=2, explicit=False),
    # Confidence & Self-worth
    _T("beyonce-run-the-world", "Run the World (Girls)", "Beyoncé", "pop", ("confidence",), energy=5),
    _T("rihanna-diamonds", "Diamonds", "Rihanna", "pop", ("confidence", "main_character"), energy=3, explicit=False),
    _T("kendrick-i", "i", "Kendrick Lamar", "hiphop", ("confidence", "hope"), energy=4),
    _T("lizzo-good-as-hell", "Good as Hell", "Lizzo", "pop", ("confidence",), energy=5),
    _T("lizzo-about-damn-time", "About Damn Time", "Lizzo", "pop", ("confidence", "main_character"), energy=5),
    _T("kelly-clarkson-stronger", "Stronger (What Doesn't Kill You)", "Kelly Clarkson", "pop", ("confidence", "hope"), energy=5, explicit=False),
    _T("guetta-titanium", "Titanium", "David Guetta feat. Sia", "electronic", ("confidence", "hope"), energy=4, explicit=False),
    _T("sia-unstoppable", "Unstoppable", "Sia", "pop", ("confidence",), energy=4, explicit=False),
    _T("miley-flowers", "Flowers", "Miley Cyrus", "pop", ("confidence", "main_character"), energy=4),
    _T("destinys-child-survivor", "Survivor", "Destiny's Child", "rnb", ("confidence", "nostalgia"), energy=4, explicit=False),
    _T("eminem-lose-yourself", "Lose Yourself", "Eminem", "hiphop", ("confidence", "main_character"), energy=5, explicit=True),
    # A Little Hope
    _T("coldplay-fix-you", "Fix You", "Coldplay", "alternative", ("hope", "deep_reflection"), energy=2, explicit=False),
    _T("florence-shake-it-out", "Shake It Out", "Florence + The Machine", "alternative", ("hope",), energy=4, explicit=False),
    _T("florence-dog-days", "Dog Days Are Over", "Florence + The Machine", "alternative", ("hope", "main_character"), energy=4, explicit=False),
    _T("bedingfield-unwritten", "Unwritten", "Natasha Bedingfield", "pop", ("hope", "nostalgia"), energy=4, explicit=False),
    _T("onerepublic-good-life", "Good Life", "OneRepublic", "pop", ("hope", "main_character"), energy=4, explicit=False),
    _T("andra-day-rise-up", "Rise Up", "Andra Day", "soul", ("hope",), energy=2, explicit=False),
    _T("bob-marley-three-little-birds", "Three Little Birds", "Bob Marley & The Wailers", "soul", ("hope", "peaceful_morning"), energy=2, explicit=False),
    _T("bruno-mars-count-on-me", "Count on Me", "Bruno Mars", "pop", ("hope",), energy=2, explicit=False),
    _T("sara-bareilles-brave", "Brave", "Sara Bareilles", "pop", ("hope", "confidence"), energy=4, explicit=False),
    _T("bill-withers-lean-on-me", "Lean on Me", "Bill Withers", "soul", ("hope", "nostalgia"), energy=2, explicit=False),
    _T("sleeping-at-last-saturn", "Saturn", "Sleeping At Last", "folk", ("hope", "deep_reflection"), energy=1, familiar=False, explicit=False),
    # Nostalgia
    _T("weeknd-i-feel-it-coming", "I Feel It Coming", "The Weeknd feat. Daft Punk", "rnb", ("nostalgia", "peaceful_morning"), energy=3, explicit=False),
    _T("adele-someone-like-you", "Someone Like You", "Adele", "pop", ("nostalgia", "deep_reflection"), energy=1, explicit=False),
    _T("coldplay-the-scientist", "The Scientist", "Coldplay", "alternative", ("nostalgia", "deep_reflection"), energy=1, explicit=False),
    _T("fleetwood-mac-dreams", "Dreams", "Fleetwood Mac", "rock", ("nostalgia", "quiet_evenings"), energy=2, explicit=False),
    _T("rihanna-stay", "Stay", "Rihanna feat. Mikky Ekko", "pop", ("nostalgia", "deep_reflection"), energy=1, explicit=False),
    _T("oasis-wonderwall", "Wonderwall", "Oasis", "rock", ("nostalgia",), energy=3, explicit=False),
    _T("killers-mr-brightside", "Mr. Brightside", "The Killers", "rock", ("nostalgia", "main_character"), energy=5, explicit=False),
    _T("beyonce-halo", "Halo", "Beyoncé", "pop", ("nostalgia", "hope"), energy=3, explicit=False),
    _T("goo-goo-dolls-iris", "Iris", "Goo Goo Dolls", "rock", ("nostalgia",), energy=3, explicit=False),
    _T("tears-for-fears-everybody-wants", "Everybody Wants to Rule the World", "Tears for Fears", "rock", ("nostalgia", "main_character"), energy=3, explicit=False),
    _T("sixpence-kiss-me", "Kiss Me", "Sixpence None the Richer", "pop", ("nostalgia", "peaceful_morning"), energy=2, explicit=False),
    # Main Character Energy
    _T("weeknd-blinding-lights", "Blinding Lights", "The Weeknd", "pop", ("main_character",), energy=5, explicit=False),
    _T("arctic-monkeys-do-i-wanna-know", "Do I Wanna Know?", "Arctic Monkeys", "indie", ("main_character", "quiet_evenings"), energy=3, explicit=False),
    _T("dua-lipa-levitating", "Levitating", "Dua Lipa", "pop", ("main_character",), energy=5, explicit=False),
    _T("dua-lipa-dont-start-now", "Don't Start Now", "Dua Lipa", "pop", ("main_character", "confidence"), energy=5),
    _T("drake-passionfruit", "Passionfruit", "Drake", "hiphop", ("main_character", "quiet_evenings"), energy=3),
    _T("tame-impala-less-i-know", "The Less I Know the Better", "Tame Impala", "alternative", ("main_character",), energy=4),
    _T("m83-midnight-city", "Midnight City", "M83", "electronic", ("main_character",), energy=4, explicit=False),
    _T("mgmt-electric-feel", "Electric Feel", "MGMT", "indie", ("main_character",), energy=4, explicit=False),
    _T("gorillaz-feel-good-inc", "Feel Good Inc.", "Gorillaz", "alternative", ("main_character", "nostalgia"), energy=4),
    _T("ronson-uptown-funk", "Uptown Funk", "Mark Ronson feat. Bruno Mars", "pop", ("main_character", "confidence"), energy=5),
    _T("harry-styles-as-it-was", "As It Was", "Harry Styles", "pop", ("main_character", "nostalgia"), energy=4),
    _T("elo-mr-blue-sky", "Mr. Blue Sky", "Electric Light Orchestra", "rock", ("main_character", "hope"), energy=4, explicit=False),
    # Arabic Soul
    _T("fairuz-nassam-alayna", "Nassam Alayna El Hawa", "Fairuz", "arabic", ("arabic_soul", "nostalgia"), language="ar", energy=2, explicit=False),
    _T("fairuz-kifak-inta", "Kifak Inta", "Fairuz", "arabic", ("arabic_soul", "deep_reflection"), language="ar", energy=1, explicit=False),
    _T("fairuz-ana-la-habibi", "Ana La Habibi", "Fairuz", "arabic", ("arabic_soul", "peaceful_morning"), language="ar", energy=2, explicit=False),
    _T("abdel-halim-ahwak", "Ahwak", "Abdel Halim Hafez", "arabic", ("arabic_soul", "nostalgia"), language="ar", energy=1, explicit=False),
    _T("umm-kulthum-enta-omri", "Enta Omri", "Umm Kulthum", "arabic", ("arabic_soul", "deep_reflection"), language="ar", energy=1, explicit=False),
    _T("abdel-wahab-kol-da-kan-leh", "Kol Da Kan Leh", "Mohamed Abdel Wahab", "arabic", ("arabic_soul", "nostalgia"), language="ar", energy=1, familiar=False, explicit=False),
    _T("amr-diab-tamally-maak", "Tamally Maak", "Amr Diab", "arabic", ("arabic_soul", "quiet_evenings"), language="ar", energy=3, explicit=False),
    _T("amr-diab-nour-el-ain", "Habibi Ya Nour El Ain", "Amr Diab", "arabic", ("arabic_soul", "main_character"), language="ar", energy=4, explicit=False),
    _T("sherine-sabry-aalil", "Sabry Aalil", "Sherine", "arabic", ("arabic_soul", "deep_reflection"), language="ar", energy=1, explicit=False),
    _T("elissa-aa-bali-habibi", "Aa Bali Habibi", "Elissa", "arabic", ("arabic_soul",), language="ar", energy=3, explicit=False),
    _T("nancy-ajram-akhasmak-ah", "Akhasmak Ah", "Nancy Ajram", "arabic", ("arabic_soul", "main_character"), language="ar", energy=4, explicit=False),
    _T("hussain-al-jassmi-boshret-kheir", "Boshret Kheir", "Hussain Al Jassmi", "arabic", ("arabic_soul", "hope"), language="ar", energy=5, explicit=False),
    _T("mohammed-abdu-al-amaken", "Al Amaken", "Mohammed Abdu", "arabic", ("arabic_soul", "deep_reflection"), language="ar", energy=1, familiar=False, explicit=False),
    # Deep Reflection
    _T("radiohead-no-surprises", "No Surprises", "Radiohead", "alternative", ("deep_reflection", "quiet_evenings"), energy=1, explicit=False),
    _T("radiohead-motion-picture", "Motion Picture Soundtrack", "Radiohead", "alternative", ("deep_reflection",), energy=1, familiar=False, explicit=False),
    _T("bon-iver-holocene", "Holocene", "Bon Iver", "indie", ("deep_reflection", "peaceful_morning"), energy=1, explicit=False),
    _T("bon-iver-skinny-love", "Skinny Love", "Bon Iver", "indie", ("deep_reflection",), energy=1),
    _T("bon-iver-re-stacks", "re: stacks", "Bon Iver", "indie", ("deep_reflection",), energy=1, familiar=False),
    _T("lana-ride", "Ride", "Lana Del Rey", "alternative", ("deep_reflection", "main_character"), energy=2),
    _T("sam-smith-stay-with-me", "Stay With Me", "Sam Smith", "pop", ("deep_reflection",), energy=1, explicit=False),
    _T("lord-huron-night-we-met", "The Night We Met", "Lord Huron", "indie", ("deep_reflection", "nostalgia"), energy=1, explicit=False),
    _T("gary-jules-mad-world", "Mad World", "Gary Jules", "alternative", ("deep_reflection",), energy=1, explicit=False),
    _T("lorde-liability", "Liability", "Lorde", "pop", ("deep_reflection",), energy=1, familiar=False, explicit=False),
    _T("sia-breathe-me", "Breathe Me", "Sia", "pop", ("deep_reflection",), energy=1, familiar=False, explicit=False),
    _T("frank-ocean-nights", "Nights", "Frank Ocean", "rnb", ("deep_reflection", "quiet_evenings"), energy=2, familiar=False, explicit=True),
    _T("einaudi-nuvole-bianche", "Nuvole Bianche", "Ludovico Einaudi", "classical", ("deep_reflection", "peaceful_morning"), language="instrumental", energy=1, explicit=False),
    _T("einaudi-experience", "Experience", "Ludovico Einaudi", "classical", ("deep_reflection", "hope"), language="instrumental", energy=2, explicit=False),
    _T("debussy-clair-de-lune", "Clair de Lune", "Claude Debussy", "classical", ("deep_reflection", "quiet_evenings"), language="instrumental", energy=1, explicit=False),
    _T("satie-gymnopedie-1", "Gymnopédie No. 1", "Erik Satie", "classical", ("peaceful_morning", "quiet_evenings"), language="instrumental", energy=1, explicit=False),
)
BY_KEY = {t.key: t for t in TRACKS}


def primary_artist(t: Track) -> str:
    return t.artist.split(" feat.")[0]


ARTISTS = sorted({primary_artist(t) for t in TRACKS})
