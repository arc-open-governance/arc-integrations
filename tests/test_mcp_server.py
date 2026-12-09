"""The take_value MCP server, spoken to over real stdio JSON-RPC.

Spawns the server as a subprocess, performs the MCP initialize
handshake, lists tools, and calls take_value both ways. This is
the entry-mechanism test: if a client can do this, the server can
be listed in the registries and installed by any MCP client.
"""

import asyncio
import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("mcp", reason="mcp SDK not installed")

from mcp import ClientSession, StdioServerParameters  # noqa: E402
from mcp.client.stdio import stdio_client  # noqa: E402

_SRC = str(Path(__file__).resolve().parents[1] / "src")


async def _exercise() -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = _SRC + os.pathsep + env.get("PYTHONPATH", "")
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "arc_integrations.mcp_server"],
        env=env,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = [t.name for t in tools.tools]
            by_id = await session.call_tool(
                "take_value", {"mode": "by_id", "query": "pos-vina-count-reconciliation"}
            )
            by_family = await session.call_tool(
                "take_value", {"mode": "by_family", "query": "retry-idempotency-replay"}
            )
            families = await session.call_tool("list_value_families", {})
            return {
                "names": names,
                "by_id": by_id.content[0].text,
                "by_family": by_family.content[0].text,
                "families": families.content[0].text,
            }


def test_mcp_server_serves_take_value():
    result = asyncio.run(_exercise())
    assert "take_value" in result["names"]
    assert "list_value_families" in result["names"]
    assert "pos-vina-count-reconciliation" in result["by_id"]
    assert "sha256:" in result["by_id"]
    assert "retry-idempotency-replay" in result["by_family"]
    assert "counts-and-denominators" in result["families"]
