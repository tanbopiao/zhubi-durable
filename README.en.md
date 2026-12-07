# zhubi-durable (驻跸)

[中文](README.md) | English

Checkpoint persistence and resumable execution for any task state machine: halt and encamp (checkpoint) → set out again (resume) → verify the previous driver first (single-writer discipline). Pure Python standard library, zero dependencies.

The name comes from 驻跸, the classical term for an imperial procession halting on a journey — the state is sealed where it stands, ready to set out again from the exact same spot.

## Concept mapping

| Element | Durable-execution mechanism |
|----------|--------------|
| Halt and encamp | Every completed step is atomically checkpointed (temp file + rename); the task state is sealed |
| Set out again | After an interruption, rebuild the handle and resume; completed steps are not re-run (traceable, no duplicates) |
| Verify the previous driver | Before resuming, check that the old worker's pid is alive, preventing two workers from writing the same checkpoint concurrently |
| Forced departure | `force=True` explicitly bypasses the guard, at your own risk |

## Quick start

```python
from zhubi_durable import DurableTask, load_task

def fetch(state): state.data["rows"] = 42
def transform(state): state.data["rows"] *= 2
def report(state): print(state.data)

task = DurableTask("daily-job", {"fetch": fetch, "transform": transform, "report": report},
                   state_dir="/var/lib/zhubi")
st = task.run()          # One checkpoint per step; a failed step seals the state, with the error recorded
# ……after the process is killed, from another process:
st = load_task("daily-job", {"fetch": fetch, "transform": transform, "report": report},
               state_dir="/var/lib/zhubi").run()   # Completed steps are not re-run
```

- `TaskState`: `done` (completed steps), `failed_step` / `error` (why it halted), `data` (custom data, sealed with the checkpoint).
- `status()`: a projection of current progress (done / remaining / failed_step).
- Checkpoints are JSON — human-readable and auditable.

## Provenance and attribution

Step-level resumability and the two-write defense of "always verify the previous worker has exited before resuming" are distilled from hard lessons in agent governance pipelines;
"holding task state at runtime and recovering from storage after a crash" is a shared engineering current of 2025–2026, visible in
Perdura (arXiv:2612.05288, 2026-12-03, CodeAct harness, recovering from storage after crashes) and
the Vercel Workflow SDK (durable session foundation), among others. This repository is an independent general-purpose standard-library implementation,
with no affiliation to the projects above (retrieved 2026-12-06).

## Boundary statement

This library guarantees step-level checkpoints and single-writer discipline; it does not snapshot mid-step (a running step cannot be resumed halfway, only re-run whole).
Step functions must be re-entrant by themselves: re-running an unsealed step should not produce irreversible side effects.

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">
  🌐 <a href="https://www.huodouai.com">火斗云智 AIOS · 官网</a> ｜
  🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">魔搭 · ModelScope</a> ｜
  🧭 <a href="https://github.com/tanbopiao#从这里开始--start-here">更多作品 · 门面导航</a>
</p>

<p align="center"><sub>Portal links auto-appended · 只增不覆盖 · Powered by YUANSHU</sub></p>
<!-- PORTAL:END -->
