"""CLI entrypoint to start the BountyScout & AgentGuard AI Web Dashboard & REST API."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agentguard.interfaces.http_server import run_http_server

if __name__ == "__main__":
    run_http_server()
