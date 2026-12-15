"""YOUR SOUNDTRACK — "Every feeling has a soundtrack."

Works fully without a connected account (external listening links). Spotify is optional and server-side only.
"""
import secrets
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.mood_tracking.router import latest_feeling
from app.modules.soundtrack import engine
from app.modules.soundtrack.catalogue import ARTISTS, BY_KEY, CATEGORIES, GENRES, LANGUAGES, METADATA_STATUS
from app.modules.soundtrack.models import (DailyPlaylist, MusicConnection, MusicOAuthState, MusicPreferences,
                                           MusicRecommendation, SavedTrack)
from app.modules.soundtrack.providers import PROVIDERS, ProviderError, SpotifyProvider, available, pkce_pair
from app.modules.users.models import User, audit

router = APIRouter(prefix="/soundtrack", tags=["soundtrack"])
NOTE = "Music here is about what you enjoy. It isn't a treatment, and any song is a fine choice."


def _prefs_row(db: Session, user: User) -> MusicPreferences | None:
    return db.get(MusicPreferences, user.id)


def load_prefs(db: Session, user: User) -> engine.MusicPrefs:
    row = _prefs_row(db, user)
    try:
        return engine.MusicPrefs.model_validate(row.prefs if row else {})
    except Exception:  # noqa: BLE001
        return engine.MusicPrefs()


def _saved(db: Session, user_id) -> set[str]:  # noqa: ANN001
    return {r.track_key for r in db.query(SavedTrack).filter_by(user_id=user_id)}


def _skipped(db: Session, user_id) -> set[str]:  # noqa: ANN001
    since = datetime.now(timezone.utc) - timedelta(days=30)
    return {r.track_key for r in db.query(MusicRecommendation).filter(
        MusicRecommendation.user_id == user_id, MusicRecommendation.action == "replaced", MusicRecommendation.created_at >= since)}


def _recent(db: Session, user_id, today: date) -> set[str]:  # noqa: ANN001
    rows = db.query(DailyPlaylist).filter(DailyPlaylist.user_id == user_id, DailyPlaylist.day < today,
                                          DailyPlaylist.day >= today - timedelta(days=14))
    return {k for r in rows for k in r.track_keys}


def _playlist_out(pl: DailyPlaylist, saved: set[str]) -> dict:
    tracks = [engine.track_out(BY_KEY[k], saved) for k in pl.track_keys if k in BY_KEY]
    return {"date": pl.day.isoformat(), **pl.meta, "mood_label": CATEGORIES.get(pl.meta.get("mood") or "", {}).get("chip"),
            "tracks": tracks, "count": len(tracks), "provider_playlist_url": pl.provider_playlist_url}


def daily_playlist(db: Session, user: User, hour: int | None = None) -> DailyPlaylist:
    today = date.today()
    e = latest_feeling(db, user.id)
    feeling, tags = (e.feeling, e.feeling_tags or []) if e else (None, [])
    pl = db.query(DailyPlaylist).filter_by(user_id=user.id, day=today).first()
    # Build once a day; rebuild only if the person has since checked in and hasn't touched the list yet.
    if pl and (pl.meta.get("feeling") == feeling or pl.meta.get("edited")):
        return pl
    prefs = load_prefs(db, user)
    ranked = engine.rank(feeling, tags, prefs, saved=_saved(db, user.id), skipped=_skipped(db, user.id),
                         recent=_recent(db, user.id, today), hour=hour, seed=f"{user.id}:{today}")
    tracks = engine.pick(ranked, 7)
    meta = {**engine.headline(feeling, tags, prefs, hour, tracks), "feeling": feeling}
    if pl:
        pl.track_keys, pl.meta = [t.key for t in tracks], meta
    else:
        pl = DailyPlaylist(user_id=user.id, day=today, track_keys=[t.key for t in tracks], meta=meta)
        db.add(pl)
    db.commit()
    return pl


def preview_for(db: Session, user: User) -> dict:
    """Compact card for Today: the mix title and three songs."""
    pl = daily_playlist(db, user)
    out = _playlist_out(pl, _saved(db, user.id))
    return {"title": out["title"], "line": "Music for wherever your mind is today.", "tracks": out["tracks"][:3], "count": out["count"]}


def _connections(db: Session, user_id) -> list[dict]:  # noqa: ANN001
    return [{"provider": c.provider, "display_name": c.display_name, "connected_at": c.created_at.isoformat()}
            for c in db.query(MusicConnection).filter_by(user_id=user_id)]


@router.get("")
def overview(hour: int | None = Query(None, ge=0, le=23), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = _prefs_row(db, user)
    saved = _saved(db, user.id)
    prefs = load_prefs(db, user)
    pl = daily_playlist(db, user, hour)
    fav_artists = prefs.artists or sorted({BY_KEY[k].artist.split(" feat.")[0] for k in saved if k in BY_KEY})[:8]
    return {"setup": {"done": bool(row), "completed": bool(row and row.set_up)}, "preferences": prefs.model_dump(),
            "today": _playlist_out(pl, saved), "moods": [{"key": k, **v} for k, v in CATEGORIES.items()],
            "favourite_artists": fav_artists, "saved": [engine.track_out(BY_KEY[k], saved) for k in sorted(saved) if k in BY_KEY],
            "connections": _connections(db, user.id), "providers": available(), "metadata_status": METADATA_STATUS, "note": NOTE}


@router.get("/options")
def options():
    return {"genres": GENRES, "languages": LANGUAGES, "artists": ARTISTS, "moods": CATEGORIES,
            "mood_goal": {"match": "Match how I feel", "lift": "Help change my mood", "either": "Either, surprise me"},
            "discovery": {"familiar": "Songs I know", "new": "Something new", "mix": "A bit of both"}}


class PrefsIn(BaseModel):
    preferences: engine.MusicPrefs
    completed: bool = True


@router.put("/preferences")
def set_prefs(body: PrefsIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = body.preferences
    if any(g not in GENRES for g in p.genres + p.disliked_genres) or any(lang not in LANGUAGES for lang in p.languages):
        raise HTTPException(422, "Unknown genre or language.")
    row = _prefs_row(db, user) or MusicPreferences(user_id=user.id)
    row.prefs, row.set_up = p.model_dump(), body.completed
    db.add(row)
    # New taste, fresh list (unless the person already edited today's).
    pl = db.query(DailyPlaylist).filter_by(user_id=user.id, day=date.today()).first()
    if pl and not pl.meta.get("edited"):
        db.delete(pl)
    db.commit()
    return {"ok": True, "preferences": p.model_dump()}


@router.post("/preferences/skip")
def skip_setup(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = _prefs_row(db, user) or MusicPreferences(user_id=user.id, prefs=engine.MusicPrefs().model_dump())
    row.set_up = False
    db.add(row)
    db.commit()
    return {"ok": True}


@router.get("/today")
def today(hour: int | None = Query(None, ge=0, le=23), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _playlist_out(daily_playlist(db, user, hour), _saved(db, user.id))


@router.post("/today/replace/{key}")
def replace(key: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pl = daily_playlist(db, user)
    if key not in pl.track_keys:
        raise HTTPException(404, "That song isn't in today's playlist.")
    db.add(MusicRecommendation(user_id=user.id, track_key=key, action="replaced"))
    db.flush()
    e = latest_feeling(db, user.id)
    ranked = engine.rank(e.feeling if e else None, (e.feeling_tags or []) if e else [], load_prefs(db, user),
                         saved=_saved(db, user.id), skipped=_skipped(db, user.id) | set(pl.track_keys),
                         recent=_recent(db, user.id, date.today()), seed=f"{user.id}:{date.today()}:r{len(pl.track_keys)}")
    current = [BY_KEY[k] for k in pl.track_keys if k != key and k in BY_KEY]
    nxt = next((t for t in engine.pick(current + ranked, len(current) + 1) if t.key not in pl.track_keys), None)
    keys = list(pl.track_keys)
    if nxt:
        keys[keys.index(key)] = nxt.key
    else:
        keys.remove(key)
    pl.track_keys, pl.meta = keys, {**pl.meta, "edited": True}
    db.commit()
    return _playlist_out(pl, _saved(db, user.id))


@router.get("/moods/{mood}")
def mood(mood: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if mood not in CATEGORIES:
        raise HTTPException(404, "Unknown mood.")
    saved = _saved(db, user.id)
    ranked = engine.rank(None, [], load_prefs(db, user), saved=saved, skipped=_skipped(db, user.id),
                         seed=f"{user.id}:{date.today()}:{mood}", focus=mood)
    return {"key": mood, **CATEGORIES[mood], "tracks": [engine.track_out(t, saved) for t in engine.pick(ranked, 8)]}


@router.get("/discover")
def discover(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Something new: lesser-known picks the person hasn't saved or been shown recently, within their filters."""
    saved = _saved(db, user.id)
    prefs = load_prefs(db, user).model_copy(update={"discovery": "new"})
    seen = saved | _recent(db, user.id, date.today()) | set(daily_playlist(db, user).track_keys)
    ranked = [t for t in engine.rank(None, [], prefs, skipped=_skipped(db, user.id), seed=f"{user.id}:{date.today()}:d")
              if t.key not in seen]
    return {"tracks": [engine.track_out(t, saved) for t in engine.pick(ranked, 6, per_artist=1)]}


@router.get("/saved")
def saved_list(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    saved = _saved(db, user.id)
    return [engine.track_out(BY_KEY[k], saved) for k in sorted(saved) if k in BY_KEY]


@router.put("/saved/{key}")
def save(key: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if key not in BY_KEY:
        raise HTTPException(404, "Unknown song.")
    if key not in _saved(db, user.id):
        db.add(SavedTrack(user_id=user.id, track_key=key))
        db.add(MusicRecommendation(user_id=user.id, track_key=key, action="saved"))
        db.commit()
    return {"ok": True, "saved": True}


@router.delete("/saved/{key}")
def unsave(key: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.query(SavedTrack).filter_by(user_id=user.id, track_key=key).delete()
    db.commit()
    return {"ok": True, "saved": False}


@router.post("/tracks/{key}/opened")
def opened(key: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if key in BY_KEY:
        db.add(MusicRecommendation(user_id=user.id, track_key=key, action="opened"))
        db.commit()
    return {"ok": True}


# ---- Provider connection (Spotify, optional) ----

def _provider(name: str) -> SpotifyProvider:
    cls = PROVIDERS.get(name)
    if not cls or not cls.configured():
        raise HTTPException(503, "This music service isn't set up yet. Your soundtrack still works with listening links.")
    return cls()


@router.post("/connect/{provider}")
def connect(provider: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _provider(provider)
    verifier, challenge = pkce_pair()
    state = secrets.token_urlsafe(32)
    db.add(MusicOAuthState(state=state, user_id=user.id, provider=provider, code_verifier=verifier,
                           expires_at=datetime.now(timezone.utc) + timedelta(minutes=10)))
    db.commit()
    return {"url": p.authorize_url(state, challenge)}


@router.get("/connect/{provider}/callback")
def callback(provider: str, state: str, code: str | None = None, error: str | None = None, db: Session = Depends(get_db)):
    """Spotify redirects the browser here. The one-time state identifies the person; tokens stay server-side."""
    back = get_settings().app_base_url.rstrip("/") + "/soundtrack"
    st = db.get(MusicOAuthState, state)
    if not st or st.provider != provider:
        return RedirectResponse(back + "?connect=failed", status_code=303)
    db.delete(st)
    db.commit()
    if error or not code or st.expires_at.replace(tzinfo=st.expires_at.tzinfo or timezone.utc) < datetime.now(timezone.utc):
        return RedirectResponse(back + "?connect=cancelled", status_code=303)
    p = _provider(provider)
    try:
        tok = p.exchange(code, st.code_verifier)
        me = p.me(tok["access_token"])
    except ProviderError:
        return RedirectResponse(back + "?connect=failed", status_code=303)
    conn = db.query(MusicConnection).filter_by(user_id=st.user_id, provider=provider).first() or MusicConnection(user_id=st.user_id, provider=provider)
    conn.access_token, conn.refresh_token = tok["access_token"], tok["refresh_token"] or conn.refresh_token
    conn.expires_at, conn.scope, conn.display_name = tok["expires_at"], tok["scope"], me.get("display_name")
    db.add(conn)
    audit(db, "music.connected", actor_id=st.user_id, target=provider)
    db.commit()
    return RedirectResponse(back + "?connect=ok", status_code=303)


@router.delete("/connect/{provider}")
def disconnect(provider: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.query(MusicConnection).filter_by(user_id=user.id, provider=provider).delete()
    audit(db, "music.disconnected", actor_id=user.id, target=provider)
    db.commit()
    return {"ok": True}


def _access_token(db: Session, conn: MusicConnection, p: SpotifyProvider) -> str:
    exp = conn.expires_at
    if exp and exp.replace(tzinfo=exp.tzinfo or timezone.utc) <= datetime.now(timezone.utc) and conn.refresh_token:
        tok = p.refresh(conn.refresh_token)
        conn.access_token, conn.expires_at = tok["access_token"], tok["expires_at"]
        conn.refresh_token = tok["refresh_token"] or conn.refresh_token
        db.commit()
    return conn.access_token


@router.post("/today/save-to/{provider}")
def save_to_provider(provider: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Verify each song through the provider, then save today's list as a private playlist in the person's account.
    Songs the provider can't confidently match are left out and reported, never guessed."""
    p = _provider(provider)
    conn = db.query(MusicConnection).filter_by(user_id=user.id, provider=provider).first()
    if not conn:
        raise HTTPException(409, "Connect your account first.")
    pl = daily_playlist(db, user)
    try:
        token = _access_token(db, conn, p)
        found, missing = [], []
        for k in pl.track_keys:
            t = BY_KEY.get(k)
            m = p.find(token, t.title, t.artist.split(" feat.")[0]) if t else None
            (found.append(m["uri"]) if m else missing.append(k))
        url = p.create_playlist(token, f"EUNOIA · {pl.meta.get('title', 'Today')}", pl.meta.get("description", ""), found)
    except ProviderError as e:
        raise HTTPException(502, str(e))
    pl.provider_playlist_url = url or None
    db.commit()
    return {"url": url, "added": len(found), "not_found": missing}


def export(db: Session, user_id) -> dict:  # noqa: ANN001
    row = db.get(MusicPreferences, user_id)
    return {"preferences": row.prefs if row else None, "saved": sorted(_saved(db, user_id)),
            "daily_playlists": [{"date": p.day.isoformat(), "tracks": p.track_keys, **p.meta}
                                for p in db.query(DailyPlaylist).filter_by(user_id=user_id)],
            "recommendation_feedback": [{"track": r.track_key, "action": r.action, "at": r.created_at.isoformat()}
                                        for r in db.query(MusicRecommendation).filter_by(user_id=user_id)],
            "connections": _connections(db, user_id)}   # never tokens
