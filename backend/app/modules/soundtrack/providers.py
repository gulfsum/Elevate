"""Music provider abstraction.

- LinkProvider (always available): no account needed. Opens legitimate search pages on Spotify, Apple Music and
  YouTube Music. No streaming, no downloads, no previews, no scraping.
- SpotifyProvider (when configured): Authorization Code with PKCE. Verifies track metadata through Search and can
  save today's playlist to the person's own account. Endpoints follow Spotify's February 2026 Web API changes
  (POST /me/playlists, POST /playlists/{id}/items, search limit max 10). Development-mode apps are limited to
  allow-listed users; a public launch needs Spotify's extended quota approval.

Tokens never leave the server: they are stored encrypted and never returned or logged.
"""
import base64
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings

SPOTIFY_AUTH = "https://accounts.spotify.com/authorize"
SPOTIFY_TOKEN = "https://accounts.spotify.com/api/token"
SPOTIFY_API = "https://api.spotify.com/v1"
SPOTIFY_SCOPES = "playlist-modify-private user-read-private"


class ProviderError(Exception):
    pass


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)[:96]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


class SpotifyProvider:
    name = "spotify"

    def __init__(self, client: httpx.Client | None = None):
        s = get_settings()
        self.client_id, self.secret, self.redirect = s.spotify_client_id, s.spotify_client_secret, s.spotify_redirect_uri
        self.http = client or httpx.Client(timeout=10)

    @staticmethod
    def configured() -> bool:
        s = get_settings()
        return bool(s.spotify_client_id and s.spotify_redirect_uri)

    def authorize_url(self, state: str, challenge: str) -> str:
        return SPOTIFY_AUTH + "?" + urlencode({"client_id": self.client_id, "response_type": "code", "redirect_uri": self.redirect,
                                               "state": state, "scope": SPOTIFY_SCOPES, "code_challenge_method": "S256",
                                               "code_challenge": challenge})

    def _token(self, data: dict) -> dict:
        data = {**data, "client_id": self.client_id}
        r = self.http.post(SPOTIFY_TOKEN, data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})
        if r.status_code != 200:
            raise ProviderError("Spotify didn't accept the connection.")
        j = r.json()
        return {"access_token": j["access_token"], "refresh_token": j.get("refresh_token"), "scope": j.get("scope"),
                "expires_at": datetime.now(timezone.utc) + timedelta(seconds=int(j.get("expires_in", 3600)) - 60)}

    def exchange(self, code: str, verifier: str) -> dict:
        return self._token({"grant_type": "authorization_code", "code": code, "redirect_uri": self.redirect, "code_verifier": verifier})

    def refresh(self, refresh_token: str) -> dict:
        return self._token({"grant_type": "refresh_token", "refresh_token": refresh_token})

    def _get(self, token: str, path: str, **params) -> dict:
        r = self.http.get(SPOTIFY_API + path, params=params, headers={"Authorization": f"Bearer {token}"})
        if r.status_code != 200:
            raise ProviderError(f"Spotify request failed ({r.status_code}).")
        return r.json()

    def me(self, token: str) -> dict:
        j = self._get(token, "/me")
        return {"id": j.get("id"), "display_name": j.get("display_name")}

    def find(self, token: str, title: str, artist: str) -> dict | None:
        """Official metadata for one catalogue track, or None if Spotify has no confident match."""
        j = self._get(token, "/search", q=f'track:"{title}" artist:"{artist}"', type="track", limit=5)
        for it in j.get("tracks", {}).get("items", []):
            names = [a["name"].lower() for a in it.get("artists", [])]
            if it["name"].lower().startswith(title.lower()[:20]) and any(artist.lower() in n or n in artist.lower() for n in names):
                imgs = it.get("album", {}).get("images") or []
                return {"uri": it["uri"], "url": it.get("external_urls", {}).get("spotify"), "title": it["name"],
                        "artist": ", ".join(a["name"] for a in it["artists"]), "explicit": it.get("explicit"),
                        "artwork_url": imgs[0]["url"] if imgs else None, "album": it.get("album", {}).get("name")}
        return None

    def create_playlist(self, token: str, name: str, description: str, uris: list[str]) -> str:
        h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        r = self.http.post(SPOTIFY_API + "/me/playlists", json={"name": name, "description": description, "public": False}, headers=h)
        if r.status_code not in (200, 201):
            raise ProviderError("Spotify couldn't create the playlist.")
        pl = r.json()
        if uris:
            r2 = self.http.post(SPOTIFY_API + f"/playlists/{pl['id']}/items", json={"uris": uris[:100]}, headers=h)
            if r2.status_code not in (200, 201):
                raise ProviderError("Spotify couldn't add songs to the playlist.")
        return pl.get("external_urls", {}).get("spotify") or ""


PROVIDERS = {"spotify": SpotifyProvider}


def available() -> list[dict]:
    return [{"key": "spotify", "name": "Spotify", "configured": SpotifyProvider.configured()},
            {"key": "apple_music", "name": "Apple Music", "configured": False, "note": "Coming later. Links work today."}]
