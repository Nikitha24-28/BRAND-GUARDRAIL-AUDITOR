"""Application settings and rule thresholds."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized configuration and audit thresholds."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "sqlite:///./brand_guardrail.db"
    ENABLE_LLM_CHECKS: bool = False
    GEMINI_API_KEY: str = ""

    # URL rule thresholds
    MAX_REDIRECTS: int = 2
    SLOW_PAGE_MS: int = 3000
    ALLOW_HTTP_LOCALHOST: bool = True
    ALLOW_PRIVATE_HOSTS: bool = True

    # Copy policy thresholds
    HEADLINE_MAX: int = 30
    DESCRIPTION_MAX: int = 90

    # Grounding rule thresholds
    MIN_KEYWORD_OVERLAP: float = 0.08
    OFFER_PHRASES: list[str] = [
        "free shipping",
        "free returns",
        "discount",
        "sale",
        "24/7",
        "price match",
    ]


settings = Settings()
