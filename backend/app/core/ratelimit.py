"""Fixed-window rate limiting backed by Redis, with an in-process fallback for dev/tests."""
import time
from collections import defaultdict
from threading import Lock

from fastapi import HTTPException, Request

from app.core.config import get_settings

_memory: dict[str, list[float]] = defaultdict(list)
_lock = Lock()
_redis = None


def _client():
    global _redis
    url = get_settings().redis_url
    if not url:
        return None
    if _redis is None:
        import redis

        _redis = redis.Redis.from_url(url, socket_timeout=0.5)
    return _redis


def hit(key: str, limit: int, window_seconds: int) -> bool:
    """Record a hit; return True if allowed."""
    r = _client()
    if r is not None:
        try:
            bucket = f"rl:{key}:{int(time.time() // window_seconds)}"
            count = r.incr(bucket)
            if count == 1:
                r.expire(bucket, window_seconds)
            return count <= limit
        except Exception:  # Redis down: fall through to memory limiter rather than fail open
            pass
    now = time.time()
    with _lock:
        hits = [t for t in _memory[key] if now - t < window_seconds]
        hits.append(now)
        _memory[key] = hits
        return len(hits) <= limit


def reset_memory() -> None:
    with _lock:
        _memory.clear()


def client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown")


def limit(request: Request, scope: str, limit_: int, window: int, ident: str | None = None) -> None:
    if not hit(f"{scope}:{ident or client_ip(request)}", limit_, window):
        raise HTTPException(status_code=429, detail="Too many requests. Please wait a moment and try again.")
