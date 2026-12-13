"""P1-01.04: local MCP STDIO initialize + tools/list probe."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from unilike.schemas.mcp_tools import TOOL_NAMES

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.asyncio
async def test_stdio_initialize_and_tools_list(
    temp_database_path: Path, tmp_path: Path
) -> None:
    env = os.environ.copy()
    env["UNILIKE_DATABASE_PATH"] = str(temp_database_path)
    env["UNILIKE_DATA_DIR"] = str(tmp_path / "data-should-not-hold-db")
    env["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT / "src"), env.get("PYTHONPATH", "")]
    ).rstrip(os.pathsep)

    # Run the module with the same interpreter so editable installs are not required
    # when pytest is launched via ``uv run``.
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "unilike.mcp.server"],
        cwd=str(tmp_path / "client-cwd"),
        env=env,
    )
    (tmp_path / "client-cwd").mkdir()

    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            init = await session.initialize()
            server_info = getattr(init, "server_info", None) or getattr(
                init, "serverInfo", None
            )
            assert server_info is not None
            assert server_info.name == "unilike"
            assert server_info.version == "0.1.0"
            listed = await session.list_tools()
            names = sorted(tool.name for tool in listed.tools)
            assert names == sorted(TOOL_NAMES)

    # Temp DB was used; personal .local path under the repo must stay untouched.
    personal_db = ROOT / ".local" / "unilike.sqlite3"
    assert not personal_db.exists()
    assert temp_database_path.exists()
