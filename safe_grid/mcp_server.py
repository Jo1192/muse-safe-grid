"""Minimal MCP server over stdio (JSON-RPC 2.0, no external MCP dependency).

Protocol (one JSON object per line on stdin, one per line on stdout):
  Request:  {"jsonrpc":"2.0","id":1,"method":"tools/call",
             "params":{"name":"submit_task","arguments":{"prompt":"...","out_path":"..."}}}
  Response: {"jsonrpc":"2.0","id":1,"result":{...}}
  Error:    {"jsonrpc":"2.0","id":1,"error":{"code":-32602,"message":"..."}}

Tools:
  submit_task  {prompt, out_path?}  -> {task_id, status}
  task_status  {task_id}            -> {task_id, status, result_path?, error?}
  list_tasks   {}                   -> {tasks: [{id, status, out_path, ...}]}

Supported methods: initialize, tools/list, tools/call, ping.
The server only queues tasks; a separate worker (cli.py run) executes them
against the official API. This keeps the MCP surface read/queue-only.
"""

from __future__ import annotations

import json
import os
import sys

from .queue import Queue

TOOLS = [
    {"name": "submit_task",
     "description": "Queue a text task for the official Muse API (single account).",
     "inputSchema": {"type": "object",
                     "properties": {"prompt": {"type": "string"},
                                    "out_path": {"type": "string"}},
                     "required": ["prompt"]}},
    {"name": "task_status",
     "description": "Get the status of a queued task.",
     "inputSchema": {"type": "object",
                     "properties": {"task_id": {"type": "string"}},
                     "required": ["task_id"]}},
    {"name": "list_tasks",
     "description": "List all queued tasks.",
     "inputSchema": {"type": "object", "properties": {}}},
]


def _data_dir() -> str:
    return os.environ.get("MUSE_SAFE_GRID_DATA",
                          os.path.join(os.getcwd(), "data"))


def handle(request: dict, queue: Queue) -> dict:
    req_id = request.get("id")
    method = request.get("method")

    def ok(result):
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def err(code, message):
        return {"jsonrpc": "2.0", "id": req_id,
                "error": {"code": code, "message": message}}

    if method == "initialize":
        return ok({"protocolVersion": "2024-11-05",
                   "capabilities": {"tools": {}},
                   "serverInfo": {"name": "muse-safe-grid", "version": "0.1.0"}})
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": TOOLS})
    if method == "tools/call":
        params = request.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "submit_task":
                task = queue.submit(args["prompt"], args.get("out_path"))
                return ok({"task_id": task.id, "status": task.status})
            if name == "task_status":
                task = queue.get(args["task_id"])
                if task is None:
                    return err(-32602, "unknown task_id")
                return ok({"task_id": task.id, "status": task.status,
                           "result_path": task.result_path, "error": task.error})
            if name == "list_tasks":
                return ok({"tasks": [t.to_dict() for t in queue.list()]})
            return err(-32601, f"unknown tool: {name}")
        except (KeyError, ValueError) as exc:
            return err(-32602, str(exc))
    return err(-32601, f"unknown method: {method}")


def main() -> None:
    queue = Queue(_data_dir())
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps(
                {"jsonrpc": "2.0", "id": None,
                 "error": {"code": -32700, "message": "parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        response = handle(request, queue)
        sys.stdout.write(json.dumps(response) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
