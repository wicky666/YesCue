"""Local STDIO diagnostic. No token, request body or retrieved content on stdout."""
import asyncio
import os
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check():
    env={k:os.environ[k] for k in ("YESCUE_MCP_TOKEN","YESCUE_DATABASE_PATH") if k in os.environ}
    if not env.get("YESCUE_MCP_TOKEN"):
        raise SystemExit("Set YESCUE_MCP_TOKEN in a trusted environment.")
    params=StdioServerParameters(command=sys.executable,args=["-m","yescue.mcp"],env=env)
    async with stdio_client(params) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            tools=await session.list_tools()
            if "yescue_search" not in {t.name for t in tools.tools}:
                raise RuntimeError("Missing read tool")
            result=await session.call_tool("yescue_search",{"limit":1,"status":"active"})
            if result.isError:
                raise RuntimeError("Read failed")
            print(f"Connected over STDIO. {len(tools.tools)} tools. Private read succeeded.")


if __name__=="__main__":
    try:
        asyncio.run(asyncio.wait_for(check(),timeout=25))
    except Exception:
        raise SystemExit("Check the database path, local service and client credential. Renew if expired.") from None
