# System Architecture — BountyScout & AgentGuard AI (v2.0)

## 1. Layered Clean Architecture

The codebase follows a strict **4-layer separation of concerns** so domain heuristics remain 100% pure, deterministic, and testable without external I/O, while both the Web Dashboard and the MCP Server share the same service layer and thread-safe TTL cache.

```mermaid
flowchart TD
    subgraph Interfaces["Interfaces Layer (Transport)"]
        WEB["Web Dashboard (web/index.html, main.css, app.js)"]
        HTTP["HTTP REST Server (interfaces/http_server.py)"]
        MCP["MCP JSON-RPC 2.0 Server (interfaces/mcp_server.py)"]
    end

    subgraph Services["Application Services Layer (Use Cases)"]
        SCAN["BountyScannerService (services/bounty_scanner.py)"]
        AUDIT["IssueAuditorService (services/issue_auditor.py)"]
        COMP["CompetitionsCatalog (services/competitions.py)"]
    end

    subgraph Domain["Domain Layer (Pure Business Rules)"]
        HEUR["Honeypot Shield & Trust Scorer (domain/heuristics.py)"]
        MODELS["Typed Dataclasses (domain/models.py)"]
    end

    subgraph Infra["Infrastructure Layer (Adapters & Caching)"]
        GH["GitHubClient (infrastructure/github_client.py)"]
        CACHE["Thread-Safe TTLCache (infrastructure/cache.py)"]
    end

    WEB --> HTTP
    HTTP --> SCAN
    HTTP --> AUDIT
    HTTP --> COMP
    HTTP --> MCP
    MCP --> SCAN
    MCP --> AUDIT
    SCAN --> HEUR
    SCAN --> GH
    AUDIT --> HEUR
    AUDIT --> GH
    HEUR --> MODELS
    GH --> CACHE
```

## 2. Directory Structure

```text
bountyscout-agentguard-ai/
├── pyproject.toml                  # Standard Python package metadata & CLI scripts
├── .env.example                    # Environment configuration template
├── README.md                       # Quick-start guide & feature overview
├── docs/
│   ├── ARCHITECTURE.md             # System design, layers, security & performance
│   ├── cover.png                   # Project showcase preview
│   └── demo_video.mp4              # 1080p walkthrough demo
├── src/agentguard/
│   ├── config.py                   # Typed runtime configuration
│   ├── domain/                     # Pure models & honeypot heuristics (zero I/O)
│   ├── infrastructure/             # GitHub REST adapter + thread-safe TTLCache
│   ├── services/                   # Bounty radar, multi-agent auditor, competitions
│   └── interfaces/                 # ThreadingHTTPServer & MCP stdio/HTTP bridge
├── web/                            # Decoupled UI/UX Pro Max frontend
│   ├── index.html                  # Accessible semantic HTML5 shell
│   ├── styles/main.css             # Design tokens, Dark/Light themes, responsive rules
│   └── js/app.js                   # Modular ES6 controller, SVG icons & skeletons
├── scripts/
│   ├── run_server.py               # Launch Web Dashboard on http://127.0.0.1:8050
│   └── run_mcp.py                  # Launch stdio MCP Server for AI IDEs
└── tests/                          # Unit & integration test suite
```

## 3. Security & Performance Controls

- **Path Traversal Guard**: `http_server.py` resolves and confines all static asset requests strictly inside `web/`.
- **Rate-Limit Protection**: `TTLCache` caches GitHub Search & Issue responses for 120 seconds (configurable via `AGENTGUARD_CACHE_TTL`), avoiding redundant unauthenticated API hits.
- **Input Validation**: Strict regex validation on GitHub Issue URLs, allow-listed language filters, and HTTP payload size caps (`100 KB`) on JSON-RPC POST endpoints.
- **UI Accessibility & Performance**: Zero third-party JS frameworks, `font-display: swap` Google Fonts, WCAG AA 4.5:1 color contrast across both Dark and Light modes, and `prefers-reduced-motion` support.
