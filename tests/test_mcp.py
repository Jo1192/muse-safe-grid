"""Tests for safe_grid.mcp_server protocol handling (stdlib unittest)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from safe_grid.mcp_server import handle
from safe_grid.queue import Queue


class TestMcpServer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.q = Queue(os.path.join(self.tmp.name, "data"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_initialize(self):
        r = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize"}, self.q)
        self.assertEqual(r["result"]["serverInfo"]["name"], "muse-safe-grid")

    def test_tools_list(self):
        r = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, self.q)
        names = {t["name"] for t in r["result"]["tools"]}
        self.assertEqual(names, {"submit_task", "task_status", "list_tasks"})

    def test_submit_and_status_roundtrip(self):
        r = handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {"name": "submit_task",
                               "arguments": {"prompt": "hello"}}}, self.q)
        task_id = r["result"]["task_id"]
        r = handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                    "params": {"name": "task_status",
                               "arguments": {"task_id": task_id}}}, self.q)
        self.assertEqual(r["result"]["status"], "pending")

    def test_unknown_tool_errors(self):
        r = handle({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                    "params": {"name": "nope", "arguments": {}}}, self.q)
        self.assertEqual(r["error"]["code"], -32601)

    def test_unknown_task_errors(self):
        r = handle({"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                    "params": {"name": "task_status",
                               "arguments": {"task_id": "missing"}}}, self.q)
        self.assertEqual(r["error"]["code"], -32602)


if __name__ == "__main__":
    unittest.main()
