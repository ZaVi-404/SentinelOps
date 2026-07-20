import re
from functools import lru_cache
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="SENTINELOPS_",
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = "SentinelOps"
    environment: Literal["development", "test", "staging", "production"] = "development"
    debug: bool = False
    api_prefix: str = "/api/v1"
    database_url: str = "sqlite+aiosqlite:///./data/sentinelops.db"
    checkpoint_database_url: str = "./data/checkpoints.db"
    database_pool_size: int = Field(default=10, ge=1, le=50)
    database_max_overflow: int = Field(default=10, ge=0, le=100)
    redis_url: str = "redis://localhost:6379/0"
    execution_mode: Literal["inline", "celery"] = "inline"
    timezone: str = "Asia/Shanghai"
    analysis_delay_ms: int = Field(default=300, ge=0, le=5_000)
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    log_level: str = "INFO"
    llm_mode: Literal["auto", "fake", "real"] = "auto"
    tool_transport: Literal["inprocess", "mcp_stdio"] = "inprocess"
    llm_timeout_seconds: float = Field(default=60, ge=5, le=180)
    tool_timeout_seconds: float = Field(default=10, ge=1, le=60)
    openai_base_url: str = Field(
        default="https://api.openai.com/v1",
        validation_alias=AliasChoices("OPENAI_BASE_URL", "SENTINELOPS_OPENAI_BASE_URL"),
    )
    openai_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("OPENAI_API_KEY", "SENTINELOPS_OPENAI_API_KEY"),
    )
    model_name: str = Field(
        default="gpt-5.4-mini",
        validation_alias=AliasChoices("MODEL_NAME", "SENTINELOPS_MODEL_NAME"),
    )
    auth_enabled: bool = False
    jwt_secret: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("SENTINELOPS_JWT_SECRET", "JWT_SECRET"),
    )
    jwt_issuer: str = "sentinelops-api"
    jwt_audience: str = "sentinelops-web"
    jwt_access_token_minutes: int = Field(default=30, ge=5, le=1_440)
    audit_hmac_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("SENTINELOPS_AUDIT_HMAC_KEY", "AUDIT_HMAC_KEY"),
    )
    redaction_salt: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("SENTINELOPS_REDACTION_SALT", "REDACTION_SALT"),
    )
    demo_responder_username: str = "responder-demo"
    demo_approver_username: str = "approver-demo"
    demo_responder_password: SecretStr | None = None
    demo_approver_password: SecretStr | None = None
    otel_enabled: bool = False
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    langfuse_tracing_enabled: bool = Field(
        default=False,
        validation_alias=AliasChoices(
            "LANGFUSE_TRACING_ENABLED", "SENTINELOPS_LANGFUSE_TRACING_ENABLED"
        ),
    )
    langfuse_host: str | None = Field(
        default=None,
        validation_alias=AliasChoices("LANGFUSE_HOST", "SENTINELOPS_LANGFUSE_HOST"),
    )
    langfuse_public_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("LANGFUSE_PUBLIC_KEY", "SENTINELOPS_LANGFUSE_PUBLIC_KEY"),
    )
    langfuse_secret_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("LANGFUSE_SECRET_KEY", "SENTINELOPS_LANGFUSE_SECRET_KEY"),
    )
    llm_input_price_per_1m: float | None = Field(default=None, ge=0)
    llm_output_price_per_1m: float | None = Field(default=None, ge=0)
    llm_cached_input_price_per_1m: float | None = Field(default=None, ge=0)
    llm_price_currency: str = "CNY"
    agent_max_steps: int = Field(default=12, ge=1, le=100)
    agent_max_retries: int = Field(default=1, ge=0, le=5)
    agent_token_budget: int = Field(default=10_000, ge=100, le=1_000_000)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_cors_origins(cls, value: object) -> object:
        if isinstance(value, str) and not value.lstrip().startswith("["):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("llm_price_currency")
    @classmethod
    def normalize_llm_price_currency(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not re.fullmatch(r"[A-Z]{3}", normalized):
            raise ValueError("llm price currency must be a 3-letter ISO 4217 code")
        return normalized

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        try:
            ZoneInfo(self.timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"unknown timezone: {self.timezone}") from exc
        if self.llm_mode == "real" and self.openai_api_key is None:
            raise ValueError("real llm mode requires OPENAI_API_KEY")
        if self.environment == "production":
            if self.debug:
                raise ValueError("debug must be disabled in production")
            if self.database_url.startswith("sqlite"):
                raise ValueError("production requires PostgreSQL")
            if self.execution_mode != "celery":
                raise ValueError("production requires celery execution mode")
            if not self.auth_enabled:
                raise ValueError("production requires authentication")
            required_secrets = {
                "SENTINELOPS_JWT_SECRET": self.jwt_secret,
                "SENTINELOPS_AUDIT_HMAC_KEY": self.audit_hmac_key,
                "SENTINELOPS_REDACTION_SALT": self.redaction_salt,
            }
            weak_secrets = [
                name
                for name, secret in required_secrets.items()
                if secret is None or len(secret.get_secret_value()) < 32
            ]
            if weak_secrets:
                raise ValueError(
                    "production requires secrets of at least 32 characters: "
                    + ", ".join(weak_secrets)
                )
            if not self.cors_origins or any(
                origin == "*" or not origin.startswith("https://") for origin in self.cors_origins
            ):
                raise ValueError("production CORS origins must be explicit HTTPS origins")
        return self

    @property
    def use_real_llm(self) -> bool:
        return self.llm_mode == "real" or (
            self.llm_mode == "auto" and self.openai_api_key is not None
        )

    def ensure_runtime_directories(self) -> None:
        for value in (self.database_url, self.checkpoint_database_url):
            if value.startswith("sqlite") and "///" in value:
                raw_path = value.split("///", maxsplit=1)[1]
            elif "://" not in value:
                raw_path = value
            else:
                continue
            Path(raw_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
