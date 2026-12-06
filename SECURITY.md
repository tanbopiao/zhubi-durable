# 安全政策

## 报告漏洞
请通过 GitHub Security Advisories（仓库 Security 页 → Report a vulnerability）私下报告，
不要在公开 issue 中披露细节。收到报告后 7 日内回应。

## 范围
- `zhubi_durable/` 内全部模块。
- 已知边界：检查点文件为明文 JSON，不加密不脱敏；敏感数据入 `state.data` 前请自行处理。
