#!/usr/bin/env python3
"""CLI for muse-safe-grid (single account, official API only).

Usage:
  python3 cli.py submit "prompt..." [--out output/file.py] [--run]
  python3 cli.py run            # execute pending tasks sequentially
  python3 cli.py status <id>
  python3 cli.py list
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from safe_grid.client import MuseClient, MuseApiError
from safe_grid.files import UnsafePathError, verify_syntax, write_text
from safe_grid.queue import Queue
from safe_grid.ratelimit import TokenBucket

WORK_ROOT = os.environ.get("MUSE_SAFE_GRID_WORKDIR", os.path.join(os.getcwd(), "output"))
DATA_DIR = os.environ.get("MUSE_SAFE_GRID_DATA", os.path.join(os.getcwd(), "data"))


def _queue() -> Queue:
    return Queue(DATA_DIR)


def cmd_submit(args) -> int:
    task = _queue().submit(args.prompt, args.out)
    print(f"queued task {task.id} (status: pending)")
    if args.run:
        return cmd_run(args)
    return 0


def cmd_run(_args) -> int:
    queue = _queue()
    bucket = TokenBucket()
    client = MuseClient()
    while True:
        task = queue.next_pending()
        if task is None:
            print("no pending tasks")
            return 0
        task.status = "running"
        queue.update(task)
        bucket.acquire()  # respect the official rate limit
        try:
            text = client.chat(task.prompt)
        except MuseApiError as exc:
            task.status = "failed"
            task.error = str(exc)
            queue.update(task)
            print(f"task {task.id} failed: {exc}")
            continue
        out_rel = task.out_path or f"{task.id}.txt"
        try:
            ok, msg = verify_syntax(out_rel, text)
            path = write_text(WORK_ROOT, out_rel, text)
        except UnsafePathError as exc:
            task.status = "failed"
            task.error = str(exc)
            queue.update(task)
            print(f"task {task.id} failed: {exc}")
            continue
        task.status = "done"
        task.result_path = path
        if not ok:
            task.error = msg  # saved anyway; syntax note recorded
        queue.update(task)
        print(f"task {task.id} done -> {path}" + ("" if ok else f" (note: {msg})"))
    return 0


def cmd_status(args) -> int:
    task = _queue().get(args.task_id)
    if task is None:
        print(f"unknown task: {args.task_id}")
        return 1
    print(f"{task.id}: {task.status}"
          + (f" -> {task.result_path}" if task.result_path else "")
          + (f" (error: {task.error})" if task.error else ""))
    return 0


def cmd_list(_args) -> int:
    for task in _queue().list():
        print(f"{task.id}  {task.status:8}  {task.prompt[:60]}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="safe-grid")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("submit", help="queue a task")
    p.add_argument("prompt")
    p.add_argument("--out", default=None, help="output path inside the work dir")
    p.add_argument("--run", action="store_true", help="execute immediately")
    p.set_defaults(func=cmd_submit)

    p = sub.add_parser("run", help="execute pending tasks sequentially")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("status", help="show a task's status")
    p.add_argument("task_id")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("list", help="list tasks")
    p.set_defaults(func=cmd_list)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
