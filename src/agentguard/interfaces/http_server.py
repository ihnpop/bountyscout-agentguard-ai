"""
Secure multithreaded HTTP Server serving the decoupled Web UI and JSON REST API.
Includes static asset MIME routing, path-traversal guards, health endpoint, and shared TTL cache.
"""

from __future__ import annotations
import json
import mimetypes
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from agentguard import __version__
from agentguard.config import WEB_DIR, settings
from agentguard.infrastructure.github_client import GitHubClient
from agentguard.interfaces.mcp_server import MCP_TOOLS, MCPHandler
from agentguard.services.bounty_scanner import BountyScannerService
from agentguard.services.competitions import list_competitions
from agentguard.services.issue_auditor import IssueAuditorService


class AppContainer:
    """Dependency injection container sharing a single thread-safe GitHubClient + TTLCache."""

    def __init__(self) -> None:
        self.github_client = GitHubClient()
        self.scanner = BountyScannerService(self.github_client)
        self.auditor = IssueAuditorService(self.github_client)
        self.mcp = MCPHandler(self.scanner, self.auditor)


def make_request_handler(container: AppContainer):
    web_root = WEB_DIR.resolve()

    class AgentGuardHTTPHandler(BaseHTTPRequestHandler):
        def _send_json(self, payload: Any, status: int = 200) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(raw)

        def _serve_static(self, rel_path: str) -> None:
            safe_rel = rel_path.lstrip("/") or "index.html"
            target = (web_root / safe_rel).resolve()
            # Path traversal security guard
            if not str(target).startswith(str(web_root)) or not target.is_file():
                self._send_json({"error": "Asset not found"}, status=404)
                return
            content_type, _ = mimetypes.guess_type(str(target))
            content = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", f"{content_type or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            if path == "/api/health":
                self._send_json(
                    {
                        "status": "ok",
                        "version": __version__,
                        "cache": container.github_client.cache.stats(),
                        "rate_limit_remaining": container.github_client.last_rate_remaining,
                    }
                )
                return

            if path == "/api/scan":
                lang = qs.get("language", ["all"])[0]
                include_traps = qs.get("include_traps", ["true"])[0].lower() != "false"
                force = qs.get("refresh", ["false"])[0].lower() == "true"
                try:
                    data = container.scanner.scan_live_bounties(
                        language=lang, include_traps=include_traps, limit=24, force_refresh=force
                    )
                    self._send_json(data)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            if path == "/api/audit":
                issue_url = qs.get("url", [""])[0]
                if not issue_url:
                    self._send_json({"error": "Missing 'url' query parameter"}, status=400)
                    return
                try:
                    data = container.auditor.audit_issue(issue_url)
                    self._send_json(data)
                except ValueError as exc:
                    self._send_json({"error": str(exc)}, status=400)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            if path == "/api/competitions":
                self._send_json({"competitions": list_competitions()})
                return

            if path == "/api/mcp-tools":
                self._send_json(
                    {"server": "bountyscout-agentguard-mcp", "version": __version__, "tools": MCP_TOOLS}
                )
                return

            self._serve_static("index.html" if path == "/" else path)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/api/mcp-rpc":
                length = int(self.headers.get("Content-Length", "0"))
                if length > 100_000:
                    self._send_json({"error": "Payload too large"}, status=413)
                    return
                body = self.rfile.read(length).decode("utf-8")
                try:
                    rpc_req = json.loads(body)
                    resp = container.mcp.handle_request(rpc_req)
                    self._send_json(resp)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return
            self._send_json({"error": "Not found"}, status=404)

        def log_message(self, format: str, *args: object) -> None:
            pass

    return AgentGuardHTTPHandler


def run_http_server(host: str = settings.host, port: int = settings.port) -> None:
    container = AppContainer()
    handler_cls = make_request_handler(container)
    server = ThreadingHTTPServer((host, port), handler_cls)
    print(f"BountyScout & AgentGuard AI v{__version__} listening at http://{host}:{port}")
    server.serve_forever()
