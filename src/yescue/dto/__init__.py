"""Shared transport DTOs used by REST and MCP adapters."""

from yescue.dto.common import (
    DIMENSIONS,
    SOURCE_TYPES,
    Dimension,
    ObjectRef,
    SourceType,
    Visibility,
)
from yescue.dto.endorsements import (
    EndorseInput,
    EndorseResult,
    EndorsementRecord,
    GetInput,
    RevokeInput,
    SearchInput,
    SearchResult,
)
from yescue.dto.profile import Bucket, ProfileResult, ProfileInput

__all__ = [
    "DIMENSIONS",
    "SOURCE_TYPES",
    "Bucket",
    "Dimension",
    "EndorseInput",
    "EndorseResult",
    "EndorsementRecord",
    "GetInput",
    "ObjectRef",
    "ProfileInput",
    "ProfileResult",
    "RevokeInput",
    "SearchInput",
    "SearchResult",
    "SourceType",
    "Visibility",
]
