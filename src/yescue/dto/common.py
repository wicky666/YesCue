"""Shared enums and object references."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class SourceType(StrEnum):
    NATIVE_STAR = "native_star"
    HUMAN_DIRECT = "human_direct"
    USER_DIRECTED_AGENT = "user_directed_agent"


class Dimension(StrEnum):
    GENERAL = "general"
    TECHNICAL_VALUE = "technical_value"
    COMMERCIAL_POTENTIAL = "commercial_potential"
    WORTH_STUDYING = "worth_studying"
    USED_IN_PRACTICE = "used_in_practice"
    USEFUL = "useful"


class Visibility(StrEnum):
    PRIVATE = "private"


class ObjectType(StrEnum):
    REPOSITORY = "repository"
    URL = "url"


class Status(StrEnum):
    ACTIVE = "active"
    REVOKED = "revoked"


SOURCE_TYPES = tuple(SourceType)
DIMENSIONS = tuple(Dimension)


class ObjectRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object_id: UUID
    type: ObjectType
    url: Annotated[HttpUrl, Field(max_length=2048)]
    title: str | None = None
    observed_at: datetime | None = None
