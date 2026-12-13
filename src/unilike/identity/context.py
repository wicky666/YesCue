"""Access context and scope checks."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from unilike.domain_errors import Forbidden


class Scope(StrEnum):
    READ = "read"
    REQUEST_WRITE = "request_write"


@dataclass(frozen=True, slots=True)
class AccessContext:
    owner_id: UUID
    actor_id: UUID
    writer_id: UUID
    scopes: frozenset[str]
    credential_id: UUID | None = None
    kind: str = "web"

    def require_scope(self, scope: Scope) -> None:
        if scope.value not in self.scopes:
            raise Forbidden(f"Missing scope {scope.value}")

    def require_owner(self, resource_owner_id: UUID) -> None:
        if resource_owner_id != self.owner_id:
            raise Forbidden("Resource not available")

    def can_read(self) -> bool:
        return Scope.READ.value in self.scopes

    def can_request_write(self) -> bool:
        return Scope.REQUEST_WRITE.value in self.scopes
