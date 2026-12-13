"""MCP STDIO server wired to the local UniLike database.

Stdout is reserved for the MCP protocol. Diagnostics go to stderr.
Authenticate with UNILIKE_MCP_TOKEN (raw client secret from POST /v1/clients).
"""

from __future__ import annotations

import json
import logging
import sys
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent
from pydantic import Field

from unilike import __version__
from unilike.domain_errors import DomainError
from unilike.mcp.runtime import (
    McpRuntime,
    database_path_from_env,
    error_payload,
    tool_discover,
    tool_endorse,
    tool_get,
    tool_profile,
    tool_revoke,
    tool_search,
)
from unilike.paths import resolve_data_dir
from unilike.schemas.mcp_tools import TOOL_NAMES, expand_tool_schema

_LOG = logging.getLogger("unilike.mcp")


def _configure_logging() -> None:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger("unilike")
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    root.propagate = False


def _ok_result(payload: dict[str, Any]) -> CallToolResult:
    text = json.dumps(payload, ensure_ascii=True)
    return CallToolResult(
        content=[TextContent(type="text", text=text)],
        structured_content=payload,
        is_error=False,
    )


def _error_result(exc: DomainError) -> CallToolResult:
    """Return isError with pure JSON text (no SDK ToolError prefix)."""
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(error_payload(exc), ensure_ascii=True))],
        is_error=True,
    )


def _patch_from_alias_call_kwargs(mcp: MCPServer, tool_name: str) -> None:
    """MCP dumps aliased kwargs by wire name; ``from`` is not a valid Python kwarg.

    Keep Field(alias="from") for the published schema, but call the handler with
    the Python parameter name ``from_``.
    """
    tool = mcp._tool_manager.get_tool(tool_name)  # type: ignore[attr-defined]
    if tool is None:
        return
    arg_model = tool.fn_metadata.arg_model

    def model_dump_one_level(self: Any) -> dict[str, Any]:
        return {name: getattr(self, name) for name in self.__class__.model_fields}

    arg_model.model_dump_one_level = model_dump_one_level  # type: ignore[method-assign]


def build_server(*, runtime: McpRuntime | None = None) -> MCPServer:
    data_dir = resolve_data_dir()
    rt = runtime or McpRuntime(database_path_from_env())
    _LOG.info(
        "UniLike MCP %s starting; data_dir=%s database=%s",
        __version__,
        data_dir,
        rt.database_path,
    )

    mcp = MCPServer(
        "unilike",
        instructions=(
            "UniLike local value network tools. Use unilike_get_profile for interest "
            "profile and unilike_discover for recent, interest-matched, low-star "
            "candidates (personal_match only). Set UNILIKE_MCP_TOKEN. Writes need "
            "request_write and Web approval. Group consensus tools are unavailable "
            "until authorized multi-user sharing."
        ),
        version=__version__,
    )

    @mcp.tool(
        name="unilike_endorse",
        description="Create or update an agent endorsement after Web approval.",
    )
    async def unilike_endorse(
        idempotency_key: str,
        expected_version: int,
        object_id: str | None = None,
        url: str | None = None,
        dimensions: list[str] | None = None,
        reason: str | None = None,
    ) -> CallToolResult:
        try:
            return _ok_result(
                tool_endorse(
                    rt,
                    idempotency_key=idempotency_key,
                    expected_version=expected_version,
                    object_id=object_id,
                    url=url,
                    dimensions=dimensions,
                    reason=reason,
                )
            )
        except DomainError as exc:
            return _error_result(exc)

    @mcp.tool(
        name="unilike_revoke",
        description="Revoke an agent-authored endorsement after Web approval.",
    )
    async def unilike_revoke(
        endorsement_id: str,
        expected_version: int,
        idempotency_key: str,
    ) -> CallToolResult:
        try:
            return _ok_result(
                tool_revoke(
                    rt,
                    endorsement_id=endorsement_id,
                    expected_version=expected_version,
                    idempotency_key=idempotency_key,
                )
            )
        except DomainError as exc:
            return _error_result(exc)

    @mcp.tool(name="unilike_get", description="Read one endorsement by id.")
    async def unilike_get(endorsement_id: str) -> CallToolResult:
        try:
            return _ok_result(tool_get(rt, endorsement_id))
        except DomainError as exc:
            return _error_result(exc)

    @mcp.tool(name="unilike_search", description="Search endorsements with filters.")
    async def unilike_search(
        source_type: str | None = None,
        object_id: str | None = None,
        dimension: str | None = None,
        q: str | None = None,
        status: str | None = None,
        cursor: str | None = None,
        limit: int = 20,
        from_: Annotated[str | None, Field(alias="from")] = None,
        to: str | None = None,
    ) -> CallToolResult:
        try:
            return _ok_result(
                tool_search(
                    rt,
                    source_type=source_type,
                    object_id=object_id,
                    dimension=dimension,
                    q=q,
                    status=status,
                    cursor=cursor,
                    limit=limit,
                    from_=from_,
                    to=to,
                )
            )
        except DomainError as exc:
            return _error_result(exc)

    @mcp.tool(
        name="unilike_get_profile",
        description="Get the owner's long-term interest profile (topics/languages/months).",
    )
    async def unilike_get_profile(
        source_type: str | None = None,
        from_: Annotated[str | None, Field(alias="from")] = None,
        to: str | None = None,
    ) -> CallToolResult:
        try:
            return _ok_result(tool_profile(rt, source_type=source_type, from_=from_, to=to))
        except DomainError as exc:
            return _error_result(exc)

    @mcp.tool(
        name="unilike_discover",
        description=(
            "Recommend unseen repositories. mode=auto|personal|collaborative. "
            "collaborative uses Jaccard/Cosine over authorized peer star sets "
            "(no LLM). personal uses interest topics + GitHub Search filters "
            "(created_within_days, max_stars, prefer_indie, commercial_research)."
        ),
    )
    async def unilike_discover(
        mode: str = "auto",
        limit: int = 10,
        created_within_days: int | None = 30,
        max_stars: int | None = 500,
        min_score: float = 0.05,
        prefer_indie: bool = True,
        commercial_research: bool = True,
        min_similarity: float = 0.05,
    ) -> CallToolResult:
        try:
            return _ok_result(
                tool_discover(
                    rt,
                    mode=mode,
                    limit=limit,
                    created_within_days=created_within_days,
                    max_stars=max_stars,
                    min_score=min_score,
                    prefer_indie=prefer_indie,
                    commercial_research=commercial_research,
                    min_similarity=min_similarity,
                )
            )
        except DomainError as exc:
            return _error_result(exc)

    _patch_from_alias_call_kwargs(mcp, "unilike_search")
    _patch_from_alias_call_kwargs(mcp, "unilike_get_profile")

    mcp._unilike_tool_schemas = {  # type: ignore[attr-defined]
        name: {
            "inputSchema": expand_tool_schema(name, "inputSchema"),
            "outputSchema": expand_tool_schema(name, "outputSchema"),
        }
        for name in TOOL_NAMES
    }
    mcp._unilike_database_path = rt.database_path  # type: ignore[attr-defined]
    mcp._unilike_runtime = rt  # type: ignore[attr-defined]
    return mcp


def main() -> None:
    _configure_logging()
    server = build_server()
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
