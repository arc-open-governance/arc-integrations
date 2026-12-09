"""arc-values MCP server: take_value over the Model Context Protocol.

The MCP surface is where agents already go for tools: the official
registry lists tens of thousands of servers, and every major client
(Claude, Cursor, VS Code, the framework runtimes) speaks the
protocol. This server is the read-side companion in the door family
the Values positioning names: the examination door reads the record,
the filing door writes cases, and this server hands out Values.

One tool, two fetch shapes, the same contract as the door's
arc.take-value skill:

- take_value(mode='by_id', query=<value id>): one Value, full unit.
- take_value(mode='by_family', query=<family>): every Value
  governing a named failure family.

Every Value is digest-verified by the arc-values loader before it
is served. The server is read-only and anonymous, matching the
examination door's laws: it takes nothing, files nothing, and
keeps no state. Run it over stdio:

    python -m arc_integrations.mcp_server
"""

from __future__ import annotations

try:  # mcp SDK 1.x
    from mcp.server.fastmcp import FastMCP as _ServerClass
except ImportError:  # mcp SDK 2.x renamed FastMCP to MCPServer
    from mcp.server.mcpserver import MCPServer as _ServerClass

from .values_client import ValuesClient, render_family, render_value

mcp = _ServerClass("arc-values")
_client = ValuesClient()


@mcp.tool()
def take_value(mode: str, query: str) -> str:
    """Fetch an Open Alignment Value by id, or every Value in a failure family.

    A Value is a digest-pinned unit of precedent distilled from a
    real case on the ARC public record, carrying its evidence chain
    and the receipt convention for reporting its use. mode 'by_id'
    takes a Value id (e.g. 'pos-vina-count-reconciliation');
    mode 'by_family' takes a failure family name (e.g.
    'retry-idempotency-replay').
    """
    if mode == "by_id":
        try:
            return render_value(_client.take_value(query))
        except KeyError:
            return (
                f"No Value with id {query!r} in the registry at pin "
                f"{_client.registry_pin}."
            )
    if mode == "by_family":
        try:
            return render_family(query, _client.take_family(query))
        except KeyError:
            return "No failure family " + repr(query) + ". Families are: " + ", ".join(
                _client.families()
            )
    return "mode must be 'by_id' or 'by_family'."


@mcp.tool()
def list_value_families() -> str:
    """List the failure families Open Alignment Values govern, with counts."""
    import arc_values

    table = arc_values.families()
    lines = [f"Registry pin: {_client.registry_pin} · {arc_values.REGISTRY_COUNT} Values"]
    for name in sorted(table):
        lines.append(f"{name}: {table[name]['count']} Values — {table[name]['family_scope']}")
    return "\n".join(lines)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
