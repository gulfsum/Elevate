import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import models  # noqa: F401  (register tables)
from app.core.config import get_settings
from app.core.i18n import LocaleMiddleware
from app.core.deps import ACCESS_COOKIE, REFRESH_COOKIE, UNSAFE_METHODS
from app.core.logging import log_event, setup_logging
from app.modules.activities.router import router as activities_router
from app.modules.cycle.router import router as cycle_router
from app.modules.daily_thought.router import router as thoughts_router
from app.modules.today.router import router as today_router
from app.modules.admin.router import router as admin_router
from app.modules.ai_companion.router import router as companion_router
from app.modules.assessments.router import router as assessments_router
from app.modules.auth.router import router as auth_router
from app.modules.journaling.router import router as journal_router
from app.modules.knowledge_base.router import router as library_router
from app.modules.mood_tracking.router import router as mood_router
from app.modules.payments.router import router as payments_router
from app.modules.programmes.router import router as programmes_router
from app.modules.progress.router import router as progress_router
from app.modules.safety.router import router as safety_router
from app.modules.subscriptions.router import router as subscriptions_router
from app.modules.users.router import router as users_router

settings = get_settings()
setup_logging(settings.log_level)
log = logging.getLogger("elevate")

if settings.sentry_dsn:  # optional error monitoring; install sentry-sdk to enable
    try:
        import sentry_sdk

        # Errors only, with no personal content: no request bodies, no user info, no local variables, no SQL values.
        sentry_sdk.init(dsn=settings.sentry_dsn, environment=settings.environment, max_request_body_size="never",
                        data_collection={"user_info": False, "http_bodies": [], "database_query_data": False,
                                         "stack_frame_variables": False})
    except ImportError:
        log.warning("SENTRY_DSN set but sentry-sdk not installed")

app = FastAPI(
    title="Project Elevate API",
    version="0.1.0",
    description="API for Project Elevate. Not an emergency service. Crisis resources: GET /api/safety/resources (public).",
    docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None,
)

app.add_middleware(CORSMiddleware, allow_origins=settings.api_cors_origins, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   allow_headers=["content-type", "x-elevate-csrf", "x-elevate-client", "authorization", "accept-language"],
                   expose_headers=["content-language"])

app.add_middleware(LocaleMiddleware)  # language from Accept-Language; Arabic for EUNOIA-written content

CSRF_EXEMPT = ("/api/payments/webhooks/",)


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
    start = time.perf_counter()
    path = request.url.path
    # CSRF: only cookie-authenticated browser requests need the custom header. Bearer-token
    # (mobile) clients don't send cookies, and webhooks are verified by signature.
    if (request.method in UNSAFE_METHODS and not path.startswith(CSRF_EXEMPT)
            and not request.headers.get("authorization")
            and (request.cookies.get(ACCESS_COOKIE) or request.cookies.get(REFRESH_COOKIE))
            and request.headers.get("x-elevate-csrf") != "1"):
        return JSONResponse({"detail": "Missing CSRF header"}, status_code=403)
    try:
        response = await call_next(request)
    except Exception:
        log.exception("unhandled error", extra={"extra_fields": {"request_id": rid, "path": path}})
        response = JSONResponse({"detail": "Something went wrong on our side."}, status_code=500)
    response.headers["x-request-id"] = rid
    response.headers["x-content-type-options"] = "nosniff"
    response.headers["x-frame-options"] = "DENY"
    response.headers["referrer-policy"] = "no-referrer"
    response.headers["cache-control"] = "no-store"
    if settings.is_production:
        response.headers["strict-transport-security"] = "max-age=63072000; includeSubDomains"
    # Log metadata only: never bodies, never query strings (they could contain search terms).
    log_event(log, "request", request_id=rid, method=request.method, path=path, status=response.status_code,
              ms=round((time.perf_counter() - start) * 1000))
    return response


from app.modules.comfort.router import router as comfort_router  # noqa: E402
from app.modules.letters.router import router as letters_router  # noqa: E402
from app.modules.soundtrack.router import router as soundtrack_router  # noqa: E402
from app.modules.twin.router import admin_router as twin_admin_router, router as twin_router  # noqa: E402
from app.modules.wrapped.router import router as wrapped_router  # noqa: E402
from app.modules.evidence.router import admin_router as content_admin_router, router as evidence_router  # noqa: E402
from app.modules.inner_map.router import router as inner_map_router  # noqa: E402
from app.modules.moment.router import audio_router, router as moment_router  # noqa: E402
from app.modules.support_circle.router import router as support_router  # noqa: E402
from app.modules.beta.router import admin_router as beta_admin_router, router as beta_router  # noqa: E402

for r in (beta_router, beta_admin_router, evidence_router, content_admin_router, inner_map_router, moment_router, audio_router, support_router,
          soundtrack_router, comfort_router, letters_router, wrapped_router, twin_router, twin_admin_router, today_router, thoughts_router, activities_router, cycle_router, auth_router, users_router, assessments_router, safety_router, companion_router, library_router, programmes_router,
          mood_router, journal_router, progress_router, subscriptions_router, payments_router, admin_router):
    app.include_router(r, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok", "environment": settings.environment, "llm_provider": settings.llm_provider,
            "payments_provider": settings.payments_provider}
