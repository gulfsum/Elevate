"""Your Soundtrack: catalogue integrity, mood-aware engine, daily playlist, saving, replacing, providers."""
from unittest.mock import MagicMock

from sqlalchemy import text

from app.modules.soundtrack import engine
from app.modules.soundtrack.catalogue import BY_KEY, CATEGORIES, TRACKS
from app.modules.soundtrack.providers import SPOTIFY_API, SpotifyProvider, pkce_pair


def test_catalogue_contains_the_requested_real_songs_with_correct_artists():
    want = {("Yellow", "Coldplay"), ("Pink + White", "Frank Ocean"), ("Good Days", "SZA"), ("Sunrise", "Norah Jones"),
            ("Self Control", "Frank Ocean"), ("I Wanna Be Yours", "Arctic Monkeys"), ("Run the World (Girls)", "Beyoncé"),
            ("Fix You", "Coldplay"), ("Rise Up", "Andra Day"), ("Dreams", "Fleetwood Mac"), ("Blinding Lights", "The Weeknd"),
            ("Tamally Maak", "Amr Diab"), ("Ahwak", "Abdel Halim Hafez"), ("Holocene", "Bon Iver"), ("The Night We Met", "Lord Huron")}
    have = {(t.title, t.artist.split(" feat.")[0]) for t in TRACKS}
    assert want <= have
    assert len(BY_KEY) == len(TRACKS) >= 90
    for c in CATEGORIES:
        assert sum(c in t.moods for t in TRACKS) >= 10
    for t in TRACKS:  # links are legitimate search pages only: no audio, no previews
        assert set(t.links()) == {"spotify", "apple_music", "youtube_music"}
        assert t.links()["spotify"].startswith("https://open.spotify.com/search/")


def test_low_mood_respects_match_or_lift_and_never_treats_sad_music_as_wrong():
    lift = engine.MusicPrefs(mood_goal="lift")
    match = engine.MusicPrefs(mood_goal="match")
    top_lift = engine.pick(engine.rank("not_great", [], lift, seed="s"), 7)
    top_match = engine.pick(engine.rank("not_great", [], match, seed="s"), 7)
    assert sum("hope" in t.moods for t in top_lift) >= 4
    assert sum(("deep_reflection" in t.moods or "quiet_evenings" in t.moods) for t in top_match) >= 4
    energetic = engine.pick(engine.rank("great", ["energetic"], engine.MusicPrefs(), seed="s"), 7)
    assert sum(t.energy >= 4 for t in energetic) >= 4
    calm = engine.pick(engine.rank("okay", ["overwhelmed"], engine.MusicPrefs(discovery="familiar"), seed="s"), 7)
    assert all(t.energy <= 4 for t in calm)


def test_filters_dislikes_language_clean_and_artist_cap():
    p = engine.MusicPrefs(disliked_artists=["Coldplay"], disliked_genres=["hiphop"], clean_only=True, languages=["ar"])
    ranked = engine.rank(None, [], p, seed="x")
    assert ranked and all(t.language in ("ar", "instrumental") and "Coldplay" not in t.artist and t.genre != "hiphop" and t.explicit is not True for t in ranked)
    picked = engine.pick(engine.rank(None, [], engine.MusicPrefs(artists=["Frank Ocean"]), seed="x"), 7)
    assert sum(t.artist.startswith("Frank Ocean") for t in picked) == 2  # favourite artist boosted, but capped


def test_daily_playlist_without_any_account(user_client):
    r = user_client.get("/api/soundtrack")
    assert r.status_code == 200
    d = r.json()
    assert d["setup"]["done"] is False and d["connections"] == []
    t = d["today"]
    assert 5 <= t["count"] <= 10 and t["title"] and t["line"] and t["description"].startswith("A personalised mix")
    for tr in t["tracks"]:
        assert tr["key"] in BY_KEY and tr["links"]["spotify"] and tr["artwork_url"] is None
    assert user_client.get("/api/soundtrack/today").json()["tracks"] == t["tracks"]  # stable for the day


def test_preferences_save_replace_and_moods(user_client):
    assert user_client.put("/api/soundtrack/preferences", json={"preferences": {"genres": ["polka"]}}).status_code == 422
    r = user_client.put("/api/soundtrack/preferences", json={"preferences": {"genres": ["rnb"], "artists": ["SZA"], "mood_goal": "lift"}})
    assert r.status_code == 200
    today = user_client.get("/api/soundtrack/today").json()
    assert any(x["artist"] == "SZA" for x in today["tracks"])
    k = today["tracks"][0]["key"]
    assert user_client.put(f"/api/soundtrack/saved/{k}").json()["saved"] is True
    assert [s["key"] for s in user_client.get("/api/soundtrack/saved").json()] == [k]
    assert user_client.get("/api/soundtrack/today").json()["tracks"][0]["saved"] is True
    after = user_client.post(f"/api/soundtrack/today/replace/{k}").json()
    keys = [x["key"] for x in after["tracks"]]
    assert k not in keys and len(keys) == today["count"]
    assert user_client.post("/api/soundtrack/today/replace/not-in-list").status_code == 404
    m = user_client.get("/api/soundtrack/moods/arabic_soul").json()
    assert m["title"] == "Arabic Soul" and all("Arabic soul" in t["moods"] for t in m["tracks"])
    assert user_client.get("/api/soundtrack/moods/nope").status_code == 404
    disc = user_client.get("/api/soundtrack/discover").json()["tracks"]
    assert disc and not ({t["key"] for t in disc} & set(keys))
    assert user_client.delete(f"/api/soundtrack/saved/{k}").json()["saved"] is False


def test_skip_setup_and_spotify_not_configured(user_client):
    assert user_client.post("/api/soundtrack/preferences/skip").status_code == 200
    assert user_client.get("/api/soundtrack").json()["setup"] == {"done": True, "completed": False}
    assert user_client.post("/api/soundtrack/connect/spotify").status_code == 503


def test_spotify_provider_uses_current_endpoints_and_pkce(monkeypatch):
    from app.core import config
    monkeypatch.setattr(config.get_settings(), "spotify_client_id", "cid")
    monkeypatch.setattr(config.get_settings(), "spotify_redirect_uri", "https://api.example/cb")
    v, c = pkce_pair()
    assert 43 <= len(v) <= 128 and "=" not in c
    http = MagicMock()
    p = SpotifyProvider(client=http)
    url = p.authorize_url("st", c)
    assert "code_challenge_method=S256" in url and "playlist-modify-private" in url
    http.post.side_effect = [MagicMock(status_code=201, json=lambda: {"id": "pl1", "external_urls": {"spotify": "https://open.spotify.com/playlist/pl1"}}),
                             MagicMock(status_code=201, json=lambda: {})]
    assert p.create_playlist("tok", "n", "d", ["spotify:track:1"]).endswith("pl1")
    assert http.post.call_args_list[0].args[0] == SPOTIFY_API + "/me/playlists"
    assert http.post.call_args_list[1].args[0] == SPOTIFY_API + "/playlists/pl1/items"
    http.get.return_value = MagicMock(status_code=200, json=lambda: {"tracks": {"items": [
        {"name": "Yellow", "uri": "spotify:track:y", "explicit": False, "artists": [{"name": "Coldplay"}],
         "album": {"name": "Parachutes", "images": [{"url": "https://i.scdn.co/x"}]}, "external_urls": {"spotify": "u"}}]}})
    m = p.find("tok", "Yellow", "Coldplay")
    assert m["uri"] == "spotify:track:y" and m["artwork_url"]
    assert http.get.call_args.kwargs["params"]["limit"] <= 10
    assert p.find("tok", "Fix You", "Coldplay") is None  # no confident match: never guessed


def test_connected_account_flow_keeps_tokens_server_side(user_client, db, monkeypatch):
    from app.core import config
    from app.modules.soundtrack import router as sr
    monkeypatch.setattr(config.get_settings(), "spotify_client_id", "cid")
    monkeypatch.setattr(config.get_settings(), "spotify_redirect_uri", "https://api.example/cb")
    fake = MagicMock()
    fake.authorize_url.return_value = "https://accounts.spotify.com/authorize?x"
    from datetime import datetime, timedelta, timezone
    fake.exchange.return_value = {"access_token": "SECRET-ACCESS", "refresh_token": "SECRET-REFRESH", "scope": "s",
                                  "expires_at": datetime.now(timezone.utc) + timedelta(hours=1)}
    fake.me.return_value = {"id": "u", "display_name": "Sam S"}
    fake.find.side_effect = lambda tok, title, artist: {"uri": f"spotify:track:{title}"} if title != "Yellow" else None
    fake.create_playlist.return_value = "https://open.spotify.com/playlist/abc"
    monkeypatch.setattr(sr, "_provider", lambda name: fake)
    url = user_client.post("/api/soundtrack/connect/spotify").json()["url"]
    assert url.startswith("https://accounts.spotify.com/")
    state = db.execute(text("SELECT state FROM music_oauth_states")).scalar()
    r = user_client.get(f"/api/soundtrack/connect/spotify/callback?state={state}&code=c", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].endswith("connect=ok")
    over = user_client.get("/api/soundtrack").json()
    assert over["connections"][0]["display_name"] == "Sam S"
    assert "SECRET" not in str(over) and "SECRET" not in str(user_client.get("/api/users/me/export").json())
    raw = db.execute(text("SELECT access_token FROM music_connections")).scalar()
    assert "SECRET" not in raw
    res = user_client.post("/api/soundtrack/today/save-to/spotify").json()
    assert res["url"].endswith("abc") and res["added"] + len(res["not_found"]) == user_client.get("/api/soundtrack/today").json()["count"]
    assert user_client.get(f"/api/soundtrack/connect/spotify/callback?state={state}&code=c", follow_redirects=False).headers["location"].endswith("connect=failed")
    assert user_client.delete("/api/soundtrack/connect/spotify").status_code == 200
    assert user_client.get("/api/soundtrack").json()["connections"] == []


def test_today_shows_compact_soundtrack_after_week_one_reveal(user_client):
    user_client.put("/api/users/me/preferences", json={"show_all_features": True})
    t = user_client.get("/api/today").json()
    assert t["soundtrack"]["title"] and len(t["soundtrack"]["tracks"]) == 3
