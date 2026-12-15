"""Environment-based configuration. Every setting can be overridden by an env var."""
from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Literal["development", "test", "staging", "production"] = "development"
    app_name: str = "Project Elevate"
    app_base_url: str = "http://localhost:3000"
    api_cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    database_url: str = "postgresql+psycopg://elevate:elevate@localhost:5432/elevate"
    redis_url: str | None = "redis://localhost:6379/0"

    # Security
    jwt_secret: str = "dev-only-change-me-dev-only-change-me"
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    # Comma-separated Fernet keys; first key encrypts, all keys decrypt (rotation).
    field_encryption_keys: str = ""
    cookie_secure: bool = False
    cookie_domain: str | None = None

    # AI
    llm_provider: Literal["anthropic", "mock", "disabled"] = "mock"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-opus-5-5"
    anthropic_effort: Literal["low", "medium", "high"] = "medium"
    llm_max_output_tokens: int = 2000
    llm_context_messages: int = 20
    # USD per million tokens, used for cost tracking only.
    llm_input_cost_per_mtok: float = 4.0
    llm_output_cost_per_mtok: float = 20.0

    # Payments
    # stripe = web checkout; none = no purchases offered (invite-only beta); mock = DEV ONLY.
    # Phone apps always buy through Apple / Google via RevenueCat (webhook below), whatever this is set to.
    payments_provider: Literal["stripe", "mock", "none"] = "mock"
    revenuecat_webhook_auth: str | None = None     # the Authorization header value set in the RevenueCat dashboard
    # Store product id -> plan:interval. Create these exact ids in App Store Connect and Google Play.
    store_products: dict[str, str] = Field(default_factory=lambda: {
        "eunoia_premium_monthly": "premium:month", "eunoia_premium_annual": "premium:year",
        "eunoia_elite_monthly": "elite:month", "eunoia_elite_annual": "elite:year"})
    stripe_secret_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_price_premium_monthly: str | None = None
    stripe_price_premium_annual: str | None = None
    stripe_price_elite_monthly: str | None = None
    stripe_price_elite_annual: str | None = None
    mock_webhook_secret: str = "mock-dev-webhook-secret"
    payment_grace_days: int = 7

    # Retention
    safety_event_retention_days: int = 365

    # Music provider (optional). Without these, Soundtrack still works using external listening links.
    spotify_client_id: str | None = None
    spotify_client_secret: str | None = None
    spotify_redirect_uri: str | None = None   # e.g. https://api.example.com/soundtrack/connect/spotify/callback

    # EUNOIA Twin launch gate. None = on in development/test only. Production needs an explicit true, which
    # should only be set after age assurance, legal/privacy review and moderation staffing are in place.
    feature_twin: bool | None = None
    twin_daily_recommendations: int = 5

    # Clinical content gate. None = required in production/staging only. When required, pathways can only be started
    # once a clinical administrator has approved every content item in them.
    content_require_approval: bool | None = None

    # Invite-only beta. BETA_INVITE_CODES: comma-separated codes; when set, sign-up needs one of them.
    # BETA_PREMIUM: everyone gets Premium features free while the beta runs (no purchases needed).
    beta_invite_codes: str = ""
    beta_premium: bool = False
    # Product analytics: counts of which screens and features are used. Never content. On by default.
    usage_analytics: bool = True

    sentry_dsn: str | None = None
    log_level: str = "INFO"

    @property
    def is_production(self) -> bool:
        return self.environment in ("production", "staging")

    @property
    def approval_required(self) -> bool:
        return self.content_require_approval if self.content_require_approval is not None else self.is_production

    @property
    def invite_codes(self) -> set[str]:
        return {c.strip().lower() for c in self.beta_invite_codes.split(",") if c.strip()}

    @property
    def twin_enabled(self) -> bool:
        return self.feature_twin if self.feature_twin is not None else self.environment in ("development", "test")

    @model_validator(mode="after")
    def _production_guards(self) -> "Settings":
        if self.is_production:
            problems = []
            if "dev-only" in self.jwt_secret or len(self.jwt_secret) < 32:
                problems.append("JWT_SECRET must be a strong secret")
            if not self.field_encryption_keys:
                problems.append("FIELD_ENCRYPTION_KEYS is required")
            if self.llm_provider == "mock":
                problems.append("LLM_PROVIDER=mock is not allowed in production")
            if self.payments_provider == "mock":
                problems.append("PAYMENTS_PROVIDER=mock is not allowed in production")
            if not self.cookie_secure:
                problems.append("COOKIE_SECURE must be true")
            if problems:
                raise ValueError("; ".join(problems))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
