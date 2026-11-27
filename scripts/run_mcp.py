"""CLI entrypoint to run the BountyScout & AgentGuard AI MCP Server (stdio JSON-RPC 2.0)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agentguard.interfaces.mcp_server import run_stdio_server

if __name__ == "__main__":
    run_stdio_server()
