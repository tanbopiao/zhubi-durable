# 贡献指南

1. Fork → 分支 → 修改 → `python -m unittest discover -s tests -v` 全绿。
2. 保持纯标准库零依赖；确需依赖时先在 issue 论证。
3. 崩溃类用例须走子进程模拟，不得用 os._exit 终结测试进程。
4. 新功能须带对应 unittest 用例。
