# BountyScout & AgentGuard AI (v2.0)

> **MCP-Native Open-Source Bounty Radar, AI Honeypot Shield & Multi-Agent Issue Architect**

Designed with **Clean Layered Architecture** (`domain` / `infrastructure` / `services` / `interfaces`) and a **Cybersecurity & Developer HUD** interface featuring Dark/Light themes, live risk distribution charts, and native Model Context Protocol (MCP) tooling.

[![Watch BountyScout & AgentGuard AI Demo](docs/cover.png)](https://youtu.be/k7a03DMjMnY)

> **Live Video Walkthrough (1080p):** [https://youtu.be/k7a03DMjMnY](https://youtu.be/k7a03DMjMnY)

---

## Core Capabilities

1. **Live GitHub Bounty Radar (`services/bounty_scanner.py`)**: Scans open GitHub & Algora bounties across Python, TypeScript, JavaScript, Go, and Rust with a thread-safe 120s TTL cache.
2. **AgentGuard Honeypot Shield (`domain/heuristics.py`)**: Computes a **Trust Score (0–100)** to detect and block adversarial bot-trap repositories (`oss-bot-trap-benchmark`, `UnsafeLabs`, `SecureBananaLabs`), fake bait labels, and Sybil comment swarms.
3. **Multi-Agent Issue Architect (`services/issue_auditor.py`)**: Performs live deep-dive audits on any GitHub issue URL, verifies `algora-pbc[bot]` escrow status, counts competing PR claims, and generates a Planner → Coder → Verifier blueprint plus a copyable PR template.
4. **Native MCP Server (`interfaces/mcp_server.py`)**: JSON-RPC 2.0 stdio & HTTP bridge exposing `scan_live_bounties` and `audit_and_plan_github_issue` to Antigravity, Kiro, Claude Desktop, and Cursor.

---

## Quick Start

Requires **Python 3.10+** (zero third-party pip dependencies required):

```bash
# 1. Run full unit & MCP integration test suite
python -m unittest discover -s tests -v

# 2. Launch the Web Dashboard at http://127.0.0.1:8050
python scripts/run_server.py

# 3. Verify MCP Server self-test
python scripts/run_mcp.py --test
```

Optional environment variables (see `.env.example`):
- `GITHUB_TOKEN`: Increases GitHub API quota from 60 req/hr to 5,000 req/hr.
- `AGENTGUARD_PORT`: Server port (default `8050`).
- `AGENTGUARD_CACHE_TTL`: Cache TTL in seconds (default `120`).

---

## Documentation

- Architecture & System Diagram: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
