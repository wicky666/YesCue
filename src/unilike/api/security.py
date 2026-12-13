"""Pairing codes, signed sessions, CSRF, Host/Origin gates."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from base64 import urlsafe_b64decode, urlsafe_b64encode
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from uuid import UUID

from unilike.domain_errors import Forbidden, InvalidArgument, Unauthenticated
from unilike.timeutil import utcnow

PAIR_TTL = timedelta(minutes=5)
SESSION_TTL = timedelta(hours=12)
MAX_PAIR_FAILURES = 5
COOKIE_NAME = "unilike_session"
CSRF_HEADER = "X-CSRF-Token"
CONFIRM_HEADER = "X-Confirm-Code"


@dataclass
class PairingState:
    code: str
    expires_at: Any
    failures: int = 0
    consumed: bool = False


@dataclass(frozen=True)
class SessionData:
    owner_id: str
    csrf_token: str
    expires_at: str
    data_revision: int


class SecurityService:
    def __init__(self, secret: str, *, allowed_host: str = "127.0.0.1") -> None:
        self.secret = secret.encode("utf-8")
        self.allowed_host = allowed_host
        self.pairing = self._new_pairing()
        self.confirm_code = secrets.token_urlsafe(8)

    def _new_pairing(self) -> PairingState:
        return PairingState(
            code=secrets.token_urlsafe(6),
            expires_at=utcnow() + PAIR_TTL,
            failures=0,
            consumed=False,
        )

    def rotate_pairing(self) -> PairingState:
        self.pairing = self._new_pairing()
        return self.pairing

    def rotate_confirm_code(self) -> str:
        self.confirm_code = secrets.token_urlsafe(8)
        return self.confirm_code

    def assert_local_request(self, *, host: str | None, origin: str | None, write: bool) -> None:
        raw_host = (host or "").split(":")[0].strip().lower()
        if raw_host not in {self.allowed_host, "localhost"}:
            raise Forbidden("Invalid Host")
        if write:
            if not origin:
                raise Forbidden("Origin required for writes")
            # Expect http://127.0.0.1:3000 or similar loopback
            if "://" not in origin:
                raise Forbidden("Invalid Origin")
            origin_host = origin.split("://", 1)[1].split("/")[0].split(":")[0].lower()
            if origin_host not in {self.allowed_host, "localhost"}:
                raise Forbidden("Invalid Origin")

    def exchange_pairing_code(self, code: str, *, owner_id: str, data_revision: int) -> SessionData:
        state = self.pairing
        if state.consumed or state.expires_at <= utcnow():
            self.rotate_pairing()
            raise Unauthenticated("Pairing code expired")
        if not hmac.compare_digest(state.code, code):
            state.failures += 1
            if state.failures >= MAX_PAIR_FAILURES:
                self.rotate_pairing()
            raise Unauthenticated("Invalid pairing code")
        state.consumed = True
        csrf = secrets.token_urlsafe(24)
        expires = utcnow() + SESSION_TTL
        return SessionData(
            owner_id=owner_id,
            csrf_token=csrf,
            expires_at=expires.isoformat(),
            data_revision=data_revision,
        )

    def sign_session(self, data: SessionData) -> str:
        payload = {
            "owner_id": data.owner_id,
            "csrf_token": data.csrf_token,
            "expires_at": data.expires_at,
            "data_revision": data.data_revision,
        }
        raw = urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()
        sig = hmac.new(self.secret, raw.encode(), hashlib.sha256).hexdigest()
        return f"{raw}.{sig}"

    def decode_session(self, token: str | None) -> SessionData:
        if not token or "." not in token:
            raise Unauthenticated("Not paired")
        raw, sig = token.rsplit(".", 1)
        expected = hmac.new(self.secret, raw.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, sig):
            raise Unauthenticated("Invalid session")
        try:
            payload = json.loads(urlsafe_b64decode(raw.encode()).decode())
        except Exception as exc:  # noqa: BLE001
            raise Unauthenticated("Invalid session") from exc
        expires_at = payload.get("expires_at")
        if not expires_at:
            raise Unauthenticated("Invalid session")
        from datetime import datetime

        exp = datetime.fromisoformat(expires_at)
        if exp.tzinfo is None:
            from datetime import UTC

            exp = exp.replace(tzinfo=UTC)
        if exp <= utcnow():
            raise Unauthenticated("Session expired")
        return SessionData(
            owner_id=str(payload["owner_id"]),
            csrf_token=str(payload["csrf_token"]),
            expires_at=str(expires_at),
            data_revision=int(payload.get("data_revision", 0)),
        )

    def assert_csrf(self, session: SessionData, header_value: str | None) -> None:
        if not header_value or not hmac.compare_digest(session.csrf_token, header_value):
            raise Forbidden("CSRF validation failed")

    def assert_confirm_code(self, header_value: str | None) -> None:
        if not header_value or not hmac.compare_digest(self.confirm_code, header_value):
            raise Forbidden("Confirm code invalid")
