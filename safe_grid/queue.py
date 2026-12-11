"""Local task queue (JSONL) with statuses pending/running/done/failed.

One worker at a time; tasks are processed sequentially. Queue file lives
under data/ (git-ignored). No network, no credentials stored here.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict, dataclass, field

STATUSES = ("pending", "running", "done", "failed")


@dataclass
class Task:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    prompt: str = ""
    out_path: str | None = None
    status: str = "pending"
    result_path: str | None = None
    error: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        return cls(
            id=data.get("id") or uuid.uuid4().hex[:12],
            prompt=data.get("prompt", ""),
            out_path=data.get("out_path"),
            status=data.get("status", "pending"),
            result_path=data.get("result_path"),
            error=data.get("error"),
        )


class Queue:
    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.path = os.path.join(data_dir, "queue.jsonl")
        os.makedirs(data_dir, exist_ok=True)

    def _load(self) -> list[Task]:
        tasks: list[Task] = []
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        tasks.append(Task.from_dict(json.loads(line)))
        return tasks

    def _save(self, tasks: list[Task]) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            for task in tasks:
                fh.write(json.dumps(task.to_dict(), ensure_ascii=False) + "\n")
        os.replace(tmp, self.path)

    def submit(self, prompt: str, out_path: str | None = None) -> Task:
        if not prompt or not prompt.strip():
            raise ValueError("prompt must not be empty")
        task = Task(prompt=prompt.strip(), out_path=out_path)
        tasks = self._load()
        tasks.append(task)
        self._save(tasks)
        return task

    def get(self, task_id: str) -> Task | None:
        for task in self._load():
            if task.id == task_id:
                return task
        return None

    def list(self) -> list[Task]:
        return self._load()

    def update(self, task: Task) -> None:
        tasks = self._load()
        for i, existing in enumerate(tasks):
            if existing.id == task.id:
                tasks[i] = task
                break
        else:
            raise KeyError(f"unknown task: {task.id}")
        self._save(tasks)

    def next_pending(self) -> Task | None:
        for task in self._load():
            if task.status == "pending":
                return task
        return None
