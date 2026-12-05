"""Cryptographic primitives: RFC 8785 JCS, HKDF HMAC/Token keyrings, AES-256-GCM, Ed25519, JWT."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import UUID

import jwt
import rfc8785
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from sentinel.shared.config import Settings, decode_aes256_key
from sentinel.shared.errors import AuthenticationError, CryptoKeyUnavailableError

_PASSWORD_HASHER = PasswordHasher()


def jcs_canonicalize(obj: Any) -> bytes:
    """Serialize a JSON-compatible value according to RFC 8785 (JCS)."""
    return bytes(rfc8785.dumps(obj))


def sha256_hex(data: bytes) -> str:
    """Compute lowercase hexadecimal SHA-256 digest."""
    return hashlib.sha256(data).hexdigest()


def _derive_tenant_key(master_secret: str, tenant_id: UUID, domain: str) -> bytes:
    hkdf = HKDF(
        algorithm=SHA256(),
        length=32,
        salt=tenant_id.bytes,
        info=f"sentinel:{domain}".encode("ascii"),
    )
    return hkdf.derive(master_secret.encode("utf-8"))


class HmacKeyring:
    """Versioned keyed-HMAC keyring supporting zero-downtime key rotation (COR-016)."""

    def __init__(self, active_key_id: str, keyring: dict[str, dict[str, str]]) -> None:
        self._active_key_id = active_key_id
        self._keyring = keyring

    @classmethod
    def from_settings(cls, settings: Settings) -> HmacKeyring:
        return cls(settings.hash_hmac_active_key_id, settings.hash_hmac_keyring)

    @property
    def active_key_id(self) -> str:
        return self._active_key_id

    def compute_active(self, tenant_id: UUID, domain: str, data: bytes) -> tuple[str, str]:
        """Return (hex_digest, active_key_id) using HKDF-derived tenant key."""
        entry = self._keyring[self._active_key_id]
        subkey = _derive_tenant_key(entry["secret"], tenant_id, f"hmac:{domain}")
        digest = hmac.new(subkey, data, hashlib.sha256).hexdigest()
        return digest, self._active_key_id

    def verify_with_key_id(
        self,
        key_id: str,
        tenant_id: UUID,
        domain: str,
        data: bytes,
        expected_hex: str,
    ) -> bool:
        """Verify HMAC under stored key_id (ACTIVE or VERIFY_ONLY only; fails closed otherwise)."""
        entry = self._keyring.get(key_id)
        if entry is None or entry.get("status") not in {"ACTIVE", "VERIFY_ONLY"}:
            raise CryptoKeyUnavailableError(
                f"HMAC key '{key_id}' is retired or unavailable for verification"
            )
        subkey = _derive_tenant_key(entry["secret"], tenant_id, f"hmac:{domain}")
        actual = hmac.new(subkey, data, hashlib.sha256).hexdigest()
        return hmac.compare_digest(actual, expected_hex)


class IdTokenKeyring:
    """Long-lived versioned keyring generating >=128-bit pseudonymous identifier tokens."""

    def __init__(self, active_key_id: str, keyring: dict[str, dict[str, str]]) -> None:
        self._active_key_id = active_key_id
        self._keyring = keyring

    @classmethod
    def from_settings(cls, settings: Settings) -> IdTokenKeyring:
        return cls(settings.id_token_active_key_id, settings.id_token_keyring)

    @property
    def active_key_id(self) -> str:
        return self._active_key_id

    def _compute_for_key(
        self,
        key_id: str,
        secret: str,
        tenant_id: UUID,
        prefix: Literal["extcall", "extturn", "extact"],
        raw_identifier: str,
    ) -> str:
        subkey = _derive_tenant_key(secret, tenant_id, f"idtoken:{prefix}")
        tag_hex = hmac.new(subkey, raw_identifier.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
        return f"{prefix}_{key_id}_{tag_hex}"

    def tokenize_active(
        self,
        tenant_id: UUID,
        prefix: Literal["extcall", "extturn", "extact"],
        raw_identifier: str,
    ) -> str:
        """Generate pseudonymous >=128-bit token under ACTIVE key."""
        secret = self._keyring[self._active_key_id]["secret"]
        return self._compute_for_key(self._active_key_id, secret, tenant_id, prefix, raw_identifier)

    def candidate_tokens(
        self,
        tenant_id: UUID,
        prefix: Literal["extcall", "extturn", "extact"],
        raw_identifier: str,
    ) -> list[str]:
        """Return candidate tokens across ACTIVE and VERIFY_ONLY keys for dedup/replay lookup."""
        tokens: list[str] = []
        for kid, entry in self._keyring.items():
            if entry.get("status") in {"ACTIVE", "VERIFY_ONLY"}:
                tokens.append(
                    self._compute_for_key(kid, entry["secret"], tenant_id, prefix, raw_identifier)
                )
        return tokens


class RawHashAesGcmKeyring:
    """Versioned AES-256-GCM keyring encrypting literal FR-006 raw_content_sha256 at rest."""

    def __init__(self, active_key_id: str, keyring: dict[str, dict[str, str]]) -> None:
        self._active_key_id = active_key_id
        self._keys: dict[str, tuple[bytes, str]] = {
            kid: (decode_aes256_key(entry["key_b64"]), entry["status"])
            for kid, entry in keyring.items()
        }

    @classmethod
    def from_settings(cls, settings: Settings) -> RawHashAesGcmKeyring:
        return cls(settings.raw_hash_encryption_key_id, settings.raw_hash_encryption_keyring)

    @property
    def active_key_id(self) -> str:
        return self._active_key_id

    def encrypt_sha256_hex(self, digest_hex: str, *, aad: bytes) -> tuple[bytes, bytes, str]:
        """Encrypt 64-char SHA-256 hex digest with AES-256-GCM bound to row AAD."""
        raw_digest = bytes.fromhex(digest_hex)
        if len(raw_digest) != 32:
            raise ValueError("SHA-256 digest must be 32 bytes")
        key, status = self._keys[self._active_key_id]
        if status != "ACTIVE":
            raise CryptoKeyUnavailableError("Active raw hash encryption key is not ACTIVE")
        nonce = os.urandom(12)
        ciphertext = AESGCM(key).encrypt(nonce, raw_digest, aad)
        return ciphertext, nonce, self._active_key_id

    def decrypt_sha256_hex(
        self, ciphertext: bytes, nonce: bytes, key_id: str, *, aad: bytes
    ) -> str:
        """Decrypt AES-256-GCM encrypted SHA-256 digest for authorized forensic verification."""
        entry = self._keys.get(key_id)
        if entry is None or entry[1] not in {"ACTIVE", "DECRYPT_ONLY"}:
            raise CryptoKeyUnavailableError(
                f"Raw hash encryption key '{key_id}' is retired or unavailable"
            )
        key = entry[0]
        try:
            plaintext = AESGCM(key).decrypt(nonce, ciphertext, aad)
        except InvalidTag as exc:
            raise CryptoKeyUnavailableError(
                "Encrypted raw_content_sha256 authentication failed"
            ) from exc
        return plaintext.hex()


def verify_ed25519_signature(
    public_key_b64: str, signature_b64: str, canonical_payload: bytes
) -> bool:
    """Verify Ed25519 signature over canonical JCS bytes."""
    try:
        pub_bytes = base64.b64decode(public_key_b64, validate=True)
        sig_bytes = base64.b64decode(signature_b64, validate=True)
        pub_key = Ed25519PublicKey.from_public_bytes(pub_bytes)
        pub_key.verify(sig_bytes, canonical_payload)
        return True
    except (ValueError, InvalidSignature):
        return False


def hash_password(password: str) -> str:
    """Hash password with Argon2id."""
    return str(_PASSWORD_HASHER.hash(password))


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify plaintext password against stored Argon2id hash."""
    try:
        return bool(_PASSWORD_HASHER.verify(stored_hash, password))
    except VerifyMismatchError:
        return False


def hash_api_key(plaintext_api_key: str, pepper: str) -> str:
    """Compute keyed HMAC-SHA256 hash of integration API key for DB lookup."""
    return hmac.new(
        pepper.encode("utf-8"),
        plaintext_api_key.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def create_access_token(
    *,
    settings: Settings,
    user_id: UUID,
    tenant_id: UUID,
    tenant_slug: str,
    roles: list[str],
    email: str,
) -> str:
    """Issue signed HS256 JWT scoped strictly to one tenant and user."""
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "tenant_id": str(tenant_id),
        "tenant_slug": tenant_slug,
        "roles": roles,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=settings.jwt_access_token_ttl_seconds)).timestamp()),
    }
    return str(jwt.encode(payload, settings.jwt_signing_key, algorithm="HS256"))


def decode_access_token(token: str, settings: Settings) -> dict[str, Any]:
    """Decode and validate HS256 JWT access token."""
    try:
        payload = jwt.decode(token, settings.jwt_signing_key, algorithms=["HS256"])
        if not isinstance(payload, dict) or "sub" not in payload or "tenant_id" not in payload:
            raise AuthenticationError("Invalid access token claims")
        return payload
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid or expired access token") from exc
