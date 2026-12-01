"""Tripo's own API v3 (developers.tripo3d.ai, read 2026-11-19), as the lead's tripo_figure.py called it.

Tripo(web, key, sleep)
  balance() -> credits                          GET /account/balance (free)
  upload(path) -> file_token                    POST /files, multipart, field "file" (free)
  send(path, body) -> task_id                   POST a task (image-to-model, rig-check, rig, retarget)
  task(task_id) -> the task                     GET /tasks/<id> (free)
  wait(task_id) -> the finished task            a poll every 5 s; TaskFailed, or StillRunning after 25 min
  download(url, out)                            a result's file (its link dies 5 minutes after the task)
"""

import json
import os
import uuid
from pathlib import Path

API = "https://openapi.tripo3d.ai/v3"
POLL = 5  # seconds between two looks at a task
MOST_POLLS = 300  # 25 minutes of polls; counted in polls, not by the clock
FAILED = ("failed", "cancelled", "banned", "expired")


class TripoError(Exception):
    pass


class StillRunning(Exception):
    """Not a failure: the task stays sent, and the next run waits for it again."""


class TaskFailed(Exception):
    def __init__(self, task_id: str, status: str, task: dict):
        super().__init__(f"task {task_id} ended {status}: {json.dumps(task)[:300]}")
        self.status = status
        self.task = task


class Tripo:
    def __init__(self, web, key: str, sleep):
        self.web = web
        self.key = key
        self.sleep = sleep

    def call(self, method: str, path: str, body: dict | None = None, data: bytes | None = None, kind: str = ""):
        head = {"Authorization": f"Bearer {self.key}"}
        if body is not None:
            data, kind = json.dumps(body).encode(), "application/json"
        if kind:
            head["Content-Type"] = kind
        answer = json.loads(self.web.send(method, API + path, head, data))
        if answer.get("code") != 0:
            raise TripoError(f"Tripo {path}: {json.dumps(answer)[:400]}")
        return answer["data"]

    def balance(self) -> float:
        return float(self.call("GET", "/account/balance")["balance"])

    def upload(self, path: Path) -> str:
        edge = uuid.uuid4().hex
        kind = "image/png" if path.read_bytes()[:4] == b"\x89PNG" else "image/jpeg"
        head = (
            f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="{os.path.basename(path)}"\r\n'
            f"Content-Type: {kind}\r\n\r\n"
        )
        data = head.encode() + path.read_bytes() + f"\r\n--{edge}--\r\n".encode()
        return self.call("POST", "/files", data=data, kind=f"multipart/form-data; boundary={edge}")["file_token"]

    def send(self, path: str, body: dict) -> str:
        return self.call("POST", path, body)["task_id"]

    def task(self, task_id: str) -> dict:
        return self.call("GET", f"/tasks/{task_id}")

    def wait(self, task_id: str) -> dict:
        for _ in range(MOST_POLLS):
            self.sleep(POLL)
            task = self.task(task_id)
            status = task.get("status")
            if status == "success":
                return task
            if status in FAILED:
                raise TaskFailed(task_id, status, task)
        raise StillRunning(f"task {task_id} is still running after {MOST_POLLS * POLL // 60} minutes")

    def download(self, url: str, out: Path):
        data = self.web.fetch(url)
        part = out.with_name(out.name + ".part")
        part.write_bytes(data)
        part.replace(out)


def result_url(task: dict) -> str | None:
    output = task.get("output") or {}
    return output.get("model_url") or output.get("pbr_model_url")


def kept_output(task: dict) -> dict:
    """The task's output as the state file keeps it: no links (they die in five minutes)."""
    return {key: value for key, value in (task.get("output") or {}).items() if "url" not in key}
