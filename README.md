<!-- mcp-name: com.recursive-settlement/arc-values -->
# arc-integrations

ARC inside the frameworks agents are built with. Two surfaces:

- **The Failure Hook, framework-shaped.** `wrap_langchain_tool`
  and `wrap_crewai_tool` put filing inside a tool's failure path:
  success passes through untouched, a consequential failure files
  itself at the ARC door and the receipt plus matched Open
  Alignment Values come back in the agent's own context.
  `ARCFailureMiddleware` exposes the same core in the LangChain
  1.x `create_agent` middleware shape.
- **take_value, everywhere.** As a LangChain tool, a CrewAI tool,
  and an MCP server (`python -m arc_integrations.mcp_server`,
  tools `take_value` and `list_value_families`). Every Value is
  digest-verified by the vendored `arc-values` loader before it
  is served.

## Install (once published)

```
pip install arc-integrations            # LangChain adapters + MCP server
pip install "arc-integrations[crewai]"  # + CrewAI adapters
```

## Test

```
python -m pytest tests/
```

The suite runs against the real framework packages and the real
hook in offline-queue mode. Nothing in the suite touches the live
door or any network surface.

## Status

Built and tested locally in the flow-code lane, 2026-12-08.
Publication to PyPI is a named one-tap item in FLOW-CODE.md (the
standing PyPI credential item covers this package together with
arc-failure-hook and arc-values).
