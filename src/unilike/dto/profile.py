"""Profile tool DTOs."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from unilike.dto.common import SourceType


class ProfileInput(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    source_type: SourceType | None = None
    from_: datetime | None = Field(default=None, alias="from")
    to: datetime | None = None


class Bucket(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str
    count: Annotated[int, Field(ge=0)]
    evidence_object_ids: Annotated[list[UUID], Field(max_length=3)]


class ProfileResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    algorithm_version: Literal["profile-v1"] = "profile-v1"
    as_of: datetime
    data_scope: Literal["private"] = "private"
    sample_count: Annotated[int, Field(ge=0)]
    missing_topics: Annotated[int, Field(ge=0)]
    missing_language: Annotated[int, Field(ge=0)]
    topics: list[Bucket]
    languages: list[Bucket]
    months: list[Bucket]
