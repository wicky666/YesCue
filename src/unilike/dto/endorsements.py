"""Endorsement tool and REST DTOs."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    model_validator,
)

from unilike.dto.common import Dimension, ObjectRef, SourceType, Status, Visibility


class EndorseInput(BaseModel):
    """Client-supplied endorse arguments. Server owns owner_id and source_type."""

    model_config = ConfigDict(extra="forbid")

    idempotency_key: UUID
    expected_version: Annotated[int, Field(ge=0)]
    object_id: UUID | None = None
    url: Annotated[HttpUrl, Field(max_length=2048)] | None = None
    dimensions: Annotated[
        list[Dimension],
        Field(min_length=1, max_length=6),
    ] = Field(default_factory=lambda: [Dimension.GENERAL])
    reason: Annotated[str, Field(max_length=1000)] | None = None

    @model_validator(mode="after")
    def require_object_xor_url(self) -> EndorseInput:
        has_object = self.object_id is not None
        has_url = self.url is not None
        if has_object == has_url:
            raise ValueError("Provide exactly one of object_id or url")
        if len(set(self.dimensions)) != len(self.dimensions):
            raise ValueError("dimensions must be unique")
        return self


class RevokeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idempotency_key: UUID
    expected_version: Annotated[int, Field(ge=1)]
    endorsement_id: UUID


class GetInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    endorsement_id: UUID


class SearchInput(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    source_type: SourceType | None = None
    object_id: UUID | None = None
    dimension: Dimension | None = None
    q: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    status: Status | None = None
    cursor: Annotated[str, Field(min_length=1, max_length=1024)] | None = None
    limit: Annotated[int, Field(ge=1, le=100)] = 20
    from_: datetime | None = Field(default=None, alias="from")
    to: datetime | None = None


class EndorseResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    endorsement_id: UUID
    result_version: Annotated[int, Field(ge=1)]
    status: Status
    replayed: bool


class EndorsementRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    endorsement_id: UUID
    object: ObjectRef
    source_type: SourceType
    dimensions: Annotated[list[Dimension], Field(max_length=6)]
    reason: Annotated[str, Field(max_length=1000)] | None
    visibility: Literal[Visibility.PRIVATE] = Visibility.PRIVATE
    status: Status
    version: Annotated[int, Field(ge=1)]
    occurred_at: datetime | None
    imported_at: datetime | None
    updated_at: datetime


class SearchResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: Annotated[list[EndorsementRecord], Field(max_length=100)]
    next_cursor: str | None
    as_of: datetime
