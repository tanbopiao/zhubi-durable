"""驻跸 · 持久执行 zhubi-durable

任意任务状态机的检查点封存与断点续跑：驻跸（封存）→ 启跸（续跑）→ 先驱验旧驾（单写者纪律）。
纯 Python 标准库，无第三方依赖。
"""
from .durable import DurableTask, TaskState, load_task

__all__ = ["DurableTask", "TaskState", "load_task"]
__version__ = "0.1.0"
