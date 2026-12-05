"""Typed application configuration and fail-closed startup validation."""

from __future__ import annotations

import base64
import binascii
import json
from functools import lru_cache
from typing import Any, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_PLACEHOLDERS = ("change-me", "change_me")


def _parse_json_dict(raw: Any, field_name: str) -> dict[str, dict[str, str]]:
    if isinstance(raw, dict):
        parsed = raw
    elif isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{field_name} must be valid JSON") from exc
    else:
        raise ValueError(f"{field_name} must be a JSON object")
    if not isinstance(parsed, dict) or not parsed:
        raise ValueError(f"{field_name} must be a non-empty JSON object")
    return parsed


def decode_aes256_key(raw_key: str) -> bytes:
    """Decode a 32-byte AES-256 key from base64, urlsafe-base64, or hex."""
    candidate = raw_key.strip()
    if len(candidate) == 64:
        try:
            decoded = bytes.fromhex(candidate)
            if len(decoded) == 32:
                return decoded
        except ValueError:
            pass
    for decoder in (base64.b64decode, base64.urlsafe_b64decode):
        try:
            padded = candidate + "=" * (-len(candidate) % 4)
            decoded = decoder(padded)
            if len(decoded) == 32:
                return decoded
        except (binascii.Error, ValueError):
            continue
    raise ValueError("AES-256 keyring entry must decode to exactly 32 bytes")


class Settings(BaseSettings):
    """Runtime settings for SENTINEL API, worker, and CLI."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "test", "staging", "production"] = "development"
    log_level: str = "INFO"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_allow_origins: str = "http://localhost:3000,http://localhost:5173"

    database_url: str = (
        "postgresql+psycopg://sentinel_app:local_dev_app_pw@127.0.0.1:55432/sentinel"
    )
    migration_database_url: str = (
        "postgresql+psycopg://sentinel_admin:local_dev_admin_pw@127.0.0.1:55432/sentinel"
    )

    jwt_signing_key: str = "dev-only-jwt-signing-key-replace-in-production-32bytes"
    jwt_access_token_ttl_seconds: int = Field(default=3600, ge=60, le=86400)
    api_key_pepper: str = "dev-only-api-key-pepper-replace-in-production-32bytes"
    bootstrap_admin_password: str = "SentinelDemoAdmin#2026"

    hash_hmac_active_key_id: str = "hmac-v1"
    hash_hmac_keyring: dict[str, dict[str, str]] = Field(
        default_factory=lambda: {
            "hmac-v1": {
                "secret": "dev-only-hmac-v1-secret-replace-in-production-32bytes",
                "status": "ACTIVE",
            }
        }
    )

    id_token_active_key_id: str = "idtok-v1"
    id_token_keyring: dict[str, dict[str, str]] = Field(
        default_factory=lambda: {
            "idtok-v1": {
                "secret": "dev-only-idtok-v1-secret-replace-in-production-32bytes",
                "status": "ACTIVE",
            }
        }
    )

    raw_hash_encryption_key_id: str = "rawhash-v1"
    raw_hash_encryption_keyring: dict[str, dict[str, str]] = Field(
        default_factory=lambda: {
            "rawhash-v1": {
                "key_b64": "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=",
                "status": "ACTIVE",
            }
        }
    )

    pii_detector_mode: Literal["deterministic_core", "presidio_spacy"] = "deterministic_core"

    ai_provider_mode: Literal["offline_fallback", "openai_compatible", "local_http"] = (
        "offline_fallback"
    )
    ai_provider_base_url: str = "https://api.openai.com/v1"
    ai_provider_api_key: str = ""
    ai_model_name: str = "gpt-4o-mini"
    ai_provider_timeout_seconds: int = Field(default=10, ge=1, le=60)
    ai_max_input_tokens: int = Field(default=6000, ge=256, le=32000)
    ai_max_output_tokens: int = Field(default=1500, ge=128, le=8192)
    ai_circuit_breaker_threshold: int = Field(default=5, ge=1, le=50)
    ai_circuit_breaker_reset_seconds: int = Field(default=30, ge=5, le=600)

    worker_poll_interval_seconds: float = Field(default=0.5, ge=0.05, le=30.0)
    worker_batch_size: int = Field(default=10, ge=1, le=200)
    worker_stale_lock_seconds: int = Field(default=60, ge=5, le=3600)
    worker_max_attempts: int = Field(default=4, ge=1, le=20)

    max_signed_action_future_skew_seconds: int = Field(default=300, ge=0, le=3600)
    max_signed_action_age_seconds: int = Field(default=86400, ge=60, le=604800)
    replay_retention_days: int = Field(default=365, ge=30, le=3650)

    otel_exporter_otlp_endpoint: str = ""
    otel_service_name: str = "sentinel-governance"
    metrics_port: int = 9090

    @field_validator(
        "hash_hmac_keyring", "id_token_keyring", "raw_hash_encryption_keyring", mode="before"
    )
    @classmethod
    def _parse_keyring(cls, v: Any, info: Any) -> dict[str, dict[str, str]]:
        return _parse_json_dict(v, info.field_name)

    @model_validator(mode="after")
    def _validate_security_posture(self) -> Settings:
        # Validate HMAC keyring entries
        if self.hash_hmac_active_key_id not in self.hash_hmac_keyring:
            raise ValueError("HASH_HMAC_ACTIVE_KEY_ID missing from HASH_HMAC_KEYRING")
        active_hmac = self.hash_hmac_keyring[self.hash_hmac_active_key_id]
        if active_hmac.get("status") != "ACTIVE":
            raise ValueError("Active HMAC key must have status=ACTIVE")
        for kid, entry in self.hash_hmac_keyring.items():
            if "_" in kid:
                raise ValueError("Key IDs must not contain underscores")
            if entry.get("status") not in {"ACTIVE", "VERIFY_ONLY", "RETIRED"}:
                raise ValueError(f"Invalid HMAC key status for {kid}")
            if len(entry.get("secret", "")) < 16:
                raise ValueError(f"HMAC secret too short for {kid}")

        # Validate ID token keyring entries
        if self.id_token_active_key_id not in self.id_token_keyring:
            raise ValueError("ID_TOKEN_ACTIVE_KEY_ID missing from ID_TOKEN_KEYRING")
        active_idtok = self.id_token_keyring[self.id_token_active_key_id]
        if active_idtok.get("status") != "ACTIVE":
            raise ValueError("Active ID token key must have status=ACTIVE")
        for kid, entry in self.id_token_keyring.items():
            if "_" in kid:
                raise ValueError("Key IDs must not contain underscores")
            if entry.get("status") not in {"ACTIVE", "VERIFY_ONLY", "RETIRED"}:
                raise ValueError(f"Invalid ID token key status for {kid}")
            if len(entry.get("secret", "")) < 16:
                raise ValueError(f"ID token secret too short for {kid}")

        # Validate AES-256-GCM raw hash encryption keyring (Correction E)
        if self.raw_hash_encryption_key_id not in self.raw_hash_encryption_keyring:
            raise ValueError("RAW_HASH_ENCRYPTION_KEY_ID missing from RAW_HASH_ENCRYPTION_KEYRING")
        active_enc = self.raw_hash_encryption_keyring[self.raw_hash_encryption_key_id]
        if active_enc.get("status") != "ACTIVE":
            raise ValueError("Active raw hash encryption key must have status=ACTIVE")
        for kid, entry in self.raw_hash_encryption_keyring.items():
            if entry.get("status") not in {"ACTIVE", "DECRYPT_ONLY", "RETIRED"}:
                raise ValueError(f"Invalid encryption key status for {kid}")
            raw_b64 = entry.get("key_b64", "")
            decode_aes256_key(raw_b64)

        if self.app_env in {"staging", "production"}:
            secrets_to_check = [
                ("JWT_SIGNING_KEY", self.jwt_signing_key),
                ("API_KEY_PEPPER", self.api_key_pepper),
                ("DATABASE_URL", self.database_url),
                ("HASH_HMAC_KEYRING", active_hmac.get("secret", "")),
                ("ID_TOKEN_KEYRING", active_idtok.get("secret", "")),
                ("RAW_HASH_ENCRYPTION_KEYRING", active_enc.get("key_b64", "")),
            ]
            for name, val in secrets_to_check:
                lowered = val.lower()
                if any(ph in lowered for ph in _INSECURE_PLACEHOLDERS) or "dev-only" in lowered:
                    raise ValueError(
                        f"{name} uses insecure placeholder or dev-only default in {self.app_env}"
                    )
            if len(self.jwt_signing_key) < 32 or len(self.api_key_pepper) < 32:
                raise ValueError("JWT_SIGNING_KEY and API_KEY_PEPPER must be >= 32 characters")
            if active_enc.get("key_b64") == "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=":
                raise ValueError("RAW_HASH_ENCRYPTION_KEYRING cannot use example key in production")
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allow_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime Settings instance."""
    return Settings()
