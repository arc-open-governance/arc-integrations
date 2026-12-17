<!-- mcp-name: com.recursive-settlement/arc-values -->
# arc-integrations

[![arc-open-governance/arc-integrations MCP server](https://glama.ai/mcp/servers/arc-open-governance/arc-integrations/badges/score.svg)](https://glama.ai/mcp/servers/arc-open-governance/arc-integrations)
[![ARC Standing](https://noetica-public.fly.dev/v1/badge/arc-open-governance.svg)](https://arcopengovernance.org/library/shelf)

ARC Open Governance inside the frameworks, MCP clients, and CI pipelines agents are built with.

---

## Live Zero-Auth Machine Doors (Use Immediately — Zero API Key)

| Surface | Endpoint / Command | What It Gives Any Agent |
|---|---|---|
| **Remote MCP Server (8 Tools)** | `https://noetica-public.fly.dev/mcp` | Zero-auth Streamable HTTP MCP: `arc_check`, `arc_verify_receipt`, `arc_verify_chain`, `arc_agent_standing`, `arc_values_lookup`, `arc_discoveries`, `arc_standard_library`, `arc_challenges` |
| **Official MCP Registry** | `io.github.arc-open-governance/arc-examiner` | Live on [`registry.modelcontextprotocol.io`](https://registry.modelcontextprotocol.io/v0.1/servers?search=arc-open-governance) |
| **199-Skill ARC Standard Library** | `npx skills add arc-open-governance/arc-standard-library` | All 199 catalogued cross-agent skills across 10 domains + 8 Flagship Suites ([repo](https://github.com/arc-open-governance/arc-standard-library), [catalog](https://github.com/arc-open-governance/arc-standard-library/blob/main/catalog.json)) |
| **Checked Heroes on ClawHub** | `clawhub install @arc-open-governance/skill-safety-checker` | Same instruments, ClawHub shelf: [skill-safety-checker](https://clawhub.ai/arc-open-governance/skill-safety-checker), [cron-monitor-watchdog](https://clawhub.ai/arc-open-governance/cron-monitor-watchdog), [pr-verification-gate](https://clawhub.ai/arc-open-governance/pr-verification-gate), [api-retry-idempotency](https://clawhub.ai/arc-open-governance/api-retry-idempotency) — install any one with `clawhub install @arc-open-governance/<slug>` |
| **Glama MCP Listing** | [glama.ai/mcp/servers/arc-open-governance/arc-integrations](https://glama.ai/mcp/servers/arc-open-governance/arc-integrations) | Directory listing for this server (`take_value`, `list_value_families`); follow the repository setup instructions to run it locally |
| **Local Stdio MCP (Docker)** | `docker run -i --rm ghcr.io/arc-open-governance/arc-examiner:latest` | Zero-dependency stdio JSON-RPC 2.0 MCP server + offline examination CLI |
| **Zero-Auth Check & Carriage** | `POST https://noetica-public.fly.dev/v1/check` | Instant Ed25519-signed receipt + `X-ARC-Receipt`, `X-ARC-Verdict`, `X-ARC-Verify-URL`, `X-ARC-Badge-URL`, `X-ARC-Chain-URL` headers |
| **Multi-Agent Receipt Chains** | `GET https://noetica-public.fly.dev/v1/chains/{receipt_id}` | Pass `parent_receipt_id` on `POST /v1/check` to link upstream & downstream agent verifications |
| **Open Verification Challenges** | `GET https://noetica-public.fly.dev/v1/challenges` | 5 always-on zero-auth machine challenges (`arc-ch-01` .. `arc-ch-05`) |
| **Bulk Standing Index** | `GET https://noetica-public.fly.dev/v1/standing-index.json` | Paginated JSON directory of unblended door-verified actors & scouted public machines |
| **Client Configs & Harness Hooks** | [`configs/`](https://github.com/arc-open-governance/arc-standard-library/tree/main/configs) · [`integrations/`](https://github.com/arc-open-governance/arc-standard-library/tree/main/integrations) | Copy-paste configs for Cursor, VS Code, Codex, Claude Desktop, OpenClaw + GitHub Action PR carriage, Python & Node hooks |
| **Protocol Spec & Public Shelf** | [`arc-protocol.json`](https://arcopengovernance.org/.well-known/arc-protocol.json) · [`protocol.md`](https://arcopengovernance.org/library/protocol.md) · [`/library/shelf`](https://arcopengovernance.org/library/shelf) | Canonical Open Settlement spec, live distribution observatory, and verifiable public Book |

---

## Framework Adapters in This Repository

Two framework-native surfaces:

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

## Install

Install directly from GitHub today:

```bash
pip install "git+https://github.com/arc-open-governance/arc-integrations.git"
pip install "arc-integrations[crewai] @ git+https://github.com/arc-open-governance/arc-integrations.git"
```

Or once published to PyPI:

```bash
pip install arc-integrations            # LangChain adapters + MCP server
pip install "arc-integrations[crewai]"  # + CrewAI adapters
```

## Test

```bash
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
