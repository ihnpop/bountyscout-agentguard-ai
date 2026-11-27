"""Integration tests for MCP JSON-RPC 2.0 protocol handler."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agentguard.interfaces.mcp_server import MCPHandler


class TestMCPProtocol(unittest.TestCase):
    def setUp(self) -> None:
        self.handler = MCPHandler()

    def test_initialize_and_list_tools(self):
        init_res = self.handler.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init_res["result"]["serverInfo"]["name"], "bountyscout-agentguard-mcp")
        self.assertEqual(init_res["result"]["serverInfo"]["version"], "2.0.0")

        tools_res = self.handler.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in tools_res["result"]["tools"]]
        self.assertIn("scan_live_bounties", names)
        self.assertIn("audit_and_plan_github_issue", names)

    def test_unknown_method_returns_rpc_error(self):
        err_res = self.handler.handle_request({"jsonrpc": "2.0", "id": 3, "method": "unknown/method"})
        self.assertIn("error", err_res)
        self.assertEqual(err_res["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main()
