# 驻跸 · 持久执行 zhubi-durable

[中文](README.md) | English

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
任意任务状态机的检查点封存与断点续跑：驻跸（封存）→ 启跸（续跑）→ 先驱验旧驾（单写者纪律）。纯 Python 标准库，零依赖。

## 道统映射

| 驻跸要素 | 持久执行机制 |
|----------|--------------|
| 驻跸封驾 | 每步完成即原子落检查点（临时文件＋rename），任务态封存 |
| 启跸续行 | 中断后重建句柄续跑，已完成步骤不重跑（留痕不重复） |
| 先驱验旧驾 | 续跑前校验旧工位 pid 存活，防双工位并发写同一检查点 |
| 强行启跸 | `force=True` 显式越过守卫，责任自担 |

## 快速上手

```python
from zhubi_durable import DurableTask, load_task

def fetch(state): state.data["rows"] = 42
def transform(state): state.data["rows"] *= 2
def report(state): print(state.data)

task = DurableTask("daily-job", {"fetch": fetch, "transform": transform, "report": report},
                   state_dir="/var/lib/zhubi")
st = task.run()          # 每步一驻跸；步骤失败即封存，error 留痕
# ……进程被杀后，换个进程：
st = load_task("daily-job", {"fetch": fetch, "transform": transform, "report": report},
               state_dir="/var/lib/zhubi").run()   # 已完成步骤不重跑
```

- `TaskState`：`done`（已完成步骤）、`failed_step` / `error`（驻跸原因）、`data`（自定义数据，随检查点封存）。
- `status()`：当前进度投影（done / remaining / failed_step）。
- 检查点为 JSON，人工可读可审计。

## 机制出处与归属声明

步级断点续跑与「续跑前必验旧工位退出」的双写防线，提炼自智能体治理流水线的实战教训；
「运行时持有任务状态、崩溃后从存储态恢复」是 2025–2026 年的公共工程思潮，可见于
Perdura（arXiv:2612.05288，2026-12-03，CodeAct harness，崩溃后从存储态恢复）与
Vercel Workflow SDK（持久会话基座）等。本仓库为独立的通用标准库实现，
与上述项目无从属关系（2026-12-06 检索）。

## 边界声明

本库保证步级检查点与单写者纪律；步骤内部不做半途快照（执行步不可半途续跑，只可整步重跑）。
步骤函数须自身可重入：重跑一个未封存的步骤不应产生不可逆副作用。

## 测试

```bash
python -m unittest discover -s tests -v
```

## 许可

MIT

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">
  🌐 <a href="https://www.huodouai.com">火斗云智AIOS · 官网</a> ｜
  🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">魔搭 · ModelScope</a> ｜
  🧭 <a href="https://github.com/tanbopiao#从这里开始--start-here">更多作品 · 门面导航</a>
</p>

<p align="center"><sub>Portal links auto-appended · 只增不覆盖 · Powered by 火斗云智AIOS</sub></p>
<!-- PORTAL:END -->


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is zhubi-durable?**
驻跸 · 持久执行 zhubi-durable (zhubi-durable) — 任意任务状态机的检查点封存与断点续跑：驻跸（封存）→ 启跸（续跑）→ 先驱验旧驾（单写者纪律）。纯 Python 标准库，零依赖。. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.

## Agent 一键接入

```bash
# 安装与使用见 README 快速开始节
```

- 自装手册：[docs/agent-setup.md](docs/agent-setup.md)
- 技能卡：[SKILL.md](SKILL.md)
