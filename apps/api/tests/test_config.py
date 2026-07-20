import pytest
from pydantic import ValidationError

from sentinelops.core.config import Settings


def test_production_rejects_debug_sqlite_and_inline_mode() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="production", debug=True)


def test_comma_separated_cors_origins_are_supported() -> None:
    settings = Settings(cors_origins="https://one.example,https://two.example")  # type: ignore[arg-type]

    assert settings.cors_origins == ["https://one.example", "https://two.example"]


def test_production_requires_auth_strong_secrets_and_https_cors() -> None:
    base = {
        "environment": "production",
        "database_url": "postgresql+asyncpg://user:pass@db/sentinelops",
        "checkpoint_database_url": "postgresql://user:pass@db/sentinelops",
        "execution_mode": "celery",
        "auth_enabled": True,
        "jwt_secret": "j" * 32,
        "audit_hmac_key": "a" * 32,
        "redaction_salt": "r" * 32,
        "cors_origins": ["https://sentinelops.example.com"],
    }
    settings = Settings(**base)  # type: ignore[arg-type]
    assert settings.environment == "production"

    with pytest.raises(ValidationError):
        Settings(**{**base, "jwt_secret": "too-short"})  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        Settings(**{**base, "cors_origins": ["*"]})  # type: ignore[arg-type]
