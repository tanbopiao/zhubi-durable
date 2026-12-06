"""驻跸核心：任务状态机逐步落检查点，中断后续跑，已完成步骤不重跑。

机制出处：步级断点续跑与旧工位存活校验提炼自内部治理流水线的实战教训
（双写事故 → 续跑前必验旧工位退出）；「运行时持有状态、崩溃后从存储态恢复」
的外部思潮见 Perdura (arXiv:2612.05288, 2026-12-03) 与 Vercel Workflow SDK。
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from typing import Callable

STATE_FILE = "zhubi-state.json"
LOCK_FILE = "zhubi-worker.pid"


@dataclass
class TaskState:
    """驻跸封存的任务态：已完成步骤、失败步骤与自定义数据。"""

    task_id: str
    done: list = field(default_factory=list)
    failed_step: str = ""
    error: str = ""
    data: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"task_id": self.task_id, "done": self.done,
                "failed_step": self.failed_step, "error": self.error, "data": self.data}

    @classmethod
    def from_dict(cls, d: dict) -> "TaskState":
        return cls(task_id=d["task_id"], done=list(d.get("done", [])),
                   failed_step=d.get("failed_step", ""), error=d.get("error", ""),
                   data=dict(d.get("data", {})))


def _atomic_write(path: str, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".zhubi-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False
    except OSError:
        return False


class DurableTask:
    """驻跸任务：steps 为有序 {步骤名: 处理函数}，处理函数签名 fn(state) 可改写 state.data。"""

    def __init__(self, task_id: str, steps: dict[str, Callable[[TaskState], None]],
                 state_dir: str):
        self.task_id, self.steps, self.state_dir = task_id, dict(steps), state_dir
        self.state_path = os.path.join(state_dir, task_id, STATE_FILE)
        self.lock_path = os.path.join(state_dir, task_id, LOCK_FILE)
        os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
        if not os.path.exists(self.state_path):
            self._save(TaskState(task_id=task_id))

    # ---- 封存与读取 ----
    def _save(self, st: TaskState) -> None:
        _atomic_write(self.state_path, json.dumps(st.to_dict(), ensure_ascii=False, indent=1))

    def load(self) -> TaskState:
        with open(self.state_path, encoding="utf-8") as f:
            return TaskState.from_dict(json.load(f))

    # ---- 单写者纪律：先驱验旧驾 ----
    def _claim_worker(self) -> None:
        if os.path.exists(self.lock_path):
            with open(self.lock_path, encoding="utf-8") as f:
                old_pid = int(f.read().strip() or 0)
            if old_pid and _pid_alive(old_pid):
                raise RuntimeError("旧工位 pid=%d 仍在运行，拒绝启跸（先确认其退出再续跑）" % old_pid)
        _atomic_write(self.lock_path, str(os.getpid()))

    def _release_worker(self) -> None:
        if os.path.exists(self.lock_path):
            os.remove(self.lock_path)

    # ---- 行进与续跑 ----
    def run(self, force: bool = False) -> TaskState:
        """从检查点续跑至完成；force=True 时无视旧工位存活强行启跸。"""
        if not force:
            self._claim_worker()
        try:
            st = self.load()
            for name, fn in self.steps.items():
                if name in st.done:
                    continue  # 驻跸铁律：已完成步骤不重跑
                try:
                    fn(st)
                except Exception as exc:  # 步骤失败即驻跸，留痕待启跸
                    st.failed_step, st.error = name, "%s: %s" % (type(exc).__name__, exc)
                    self._save(st)
                    return st
                st.done.append(name)
                st.failed_step, st.error = "", ""
                self._save(st)  # 每步一驻跸
            return st
        finally:
            self._release_worker()

    def status(self) -> dict:
        st = self.load()
        return {"task_id": st.task_id, "done": st.done, "remaining": [s for s in self.steps if s not in st.done],
                "failed_step": st.failed_step, "error": st.error}


def load_task(task_id: str, steps: dict, state_dir: str) -> DurableTask:
    """按既有检查点重建任务句柄（启跸入口）。"""
    return DurableTask(task_id, steps, state_dir)
