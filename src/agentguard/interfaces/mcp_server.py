"""
Model Context Protocol (MCP) Server - JSON-RPC 2.0 over stdio and HTTP bridge.
Exposes live bounty radar & honeypot shield tools to MCP-compatible IDEs.
"""

from __future__ import annotations
import json
import sys
from typing import Any, Dict, Optional
from agentguard import __version__
from agentguard.services.bounty_scanner import BountyScannerService
from agentguard.services.issue_auditor import IssueAuditorService

MCP_TOOLS = [
    {
        "name": "scan_live_bounties",
        "description": "Scan GitHub live for open bounty issues, compute Trust Score (0-100), and filter out AI bot-trap honeypots.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "language": {
                    "type": "string",
                    "description": "Language filter: all, python, typescript, javascript, go, rust.",
                    "default": "all",
                },
                "include_traps": {
                    "type": "boolean",
                    "description": "Include flagged bot-trap honeypots in output.",
                    "default": True,
                },
                "limit": {
                    "type": "integer",
                    "description": "Max issues to return (1-50).",
                    "default": 15,
                },
            },
        },
    },
    {
        "name": "audit_and_plan_github_issue",
        "description": "Run Multi-Agent deep-dive security audit and generate a Planner->Coder->Verifier blueprint for a GitHub issue URL.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "issue_url": {
                    "type": "string",
                    "description": "Full GitHub issue URL (https://github.com/owner/repo/issues/123).",
                }
            },
            "required": ["issue_url"],
        },
    },
]


class MCPHandler:
    def __init__(
        self,
        scanner: Optional[BountyScannerService] = None,
        auditor: Optional[IssueAuditorService] = None,
    ) -> None:
        self.scanner = scanner or BountyScannerService()
        self.auditor = auditor or IssueAuditorService()

    def handle_request(self, req: Dict[str, Any]) -> Dict[str, Any]:
        method = req.get("method", "")
        req_id = req.get("id")
        params = req.get("params") or {}

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {
                        "name": "bountyscout-agentguard-mcp",
                        "version": __version__,
                    },
                },
            }

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

        if method == "tools/call":
            tool_name = params.get("name")
            args = params.get("arguments") or {}
            try:
                if tool_name == "scan_live_bounties":
                    data = self.scanner.scan_live_bounties(
                        language=str(args.get("language", "all")),
                        include_traps=bool(args.get("include_traps", True)),
                        limit=int(args.get("limit", 15)),
                    )
                elif tool_name == "audit_and_plan_github_issue":
                    issue_url = args.get("issue_url", "")
                    if not isinstance(issue_url, str) or not issue_url.strip():
                        raise ValueError("Missing required string argument 'issue_url'")
                    data = self.auditor.audit_issue(issue_url)
                else:
                    raise ValueError(f"Unknown tool: {tool_name}")

                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps(data, indent=2)}],
                        "isError": False,
                    },
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": f"Error: {exc}"}],
                        "isError": True,
                    },
                }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }


def run_stdio_server() -> None:
    handler = MCPHandler()
    if "--test" in sys.argv:
        init_res = handler.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        list_res = handler.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        print(
            "MCP Self-Test Passed:",
            json.dumps(
                {
                    "server": init_res["result"]["serverInfo"],
                    "tools": len(list_res["result"]["tools"]),
                }
            ),
        )
        return

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            if "id" in req:
                resp = handler.handle_request(req)
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()
