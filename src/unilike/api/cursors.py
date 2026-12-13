"""Signed search cursors bound to owner, filters, and data revision."""

from __future__ import annotations

import hashlib
import hmac
import json
from base64 import urlsafe_b64decode, urlsafe_b64encode
from typing import Any

from unilike.domain_errors import InvalidArgument
from unilike.errors import ErrorCode
from unilike.domain_errors import DomainError


class InvalidCursor(DomainError):
    code = ErrorCode.INVALID_CURSOR


def sign_cursor(secret: str, payload: dict[str, Any]) -> str:
    raw = urlsafe_b64encode(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).decode()
    sig = hmac.new(secret.encode(), raw.encode(), hashlib.sha256).hexdigest()[:32]
    return f"{raw}.{sig}"


def decode_cursor(
    secret: str,
    cursor: str,
    *,
    owner_id: str,
    filter_fingerprint: str,
    data_revision: int,
) -> dict[str, Any]:
    try:
        raw, sig = cursor.rsplit(".", 1)
        expected = hmac.new(secret.encode(), raw.encode(), hashlib.sha256).hexdigest()[:32]
        if not hmac.compare_digest(expected, sig):
            raise InvalidCursor("Cursor signature invalid")
        payload = json.loads(urlsafe_b64decode(raw.encode()).decode())
    except InvalidCursor:
        raise
    except Exception as exc:  # noqa: BLE001
        raise InvalidCursor("Cursor malformed") from exc
    if payload.get("owner_id") != owner_id:
        raise InvalidCursor("Cursor owner mismatch")
    if payload.get("filters") != filter_fingerprint:
        raise InvalidCursor("Cursor filters mismatch")
    if int(payload.get("rev", -1)) != data_revision:
        raise InvalidCursor("Cursor revision stale")
    return payload


def filter_fingerprint(filters: dict[str, Any]) -> str:
    encoded = json.dumps(filters, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode()).hexdigest()[:24]
