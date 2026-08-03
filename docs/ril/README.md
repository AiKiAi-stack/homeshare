# RIL — Repository Intelligence Layer

本目录是 homeshare 的长期项目记忆：每轮自主循环的关键发现、根因、决策、验证结果、已知风险与后续方向。**只记代码/文档之外、或易随时间失效的信息**；代码本身以 git 历史为准。

## 条目

- [2026-08-03 round 1](2026-08-03-round1.md) — v1 代码完成：架构落地、PocketBase 0.39 关键差异、验证结果、剩余风险
- [2026-08-03 round 2](2026-08-03-round2.md) — Deep Dive 改进轮：realtime 播放页、瞬时错误重试、failed 恢复路径、端口 bug、CI、备份
- [2026-08-03 round 3](2026-08-03-round3.md) — 发布就绪：提取器摸底（风险降级）、服务器冒烟脚本、CHANGELOG
- [2026-08-03 round 4](2026-08-03-round4.md) — realtime 实测验证（协议细节 + 空格坑）、SDK 0.27.1 对齐、realtime 接入 CI
- [2026-08-03 round 7](2026-08-03-round7.md) — 本机部署 + Online Test：B 站全链路 ✅、抖音需 cookies（已实现支持）、env 错误分类修复
- [2026-08-03 round 8](2026-08-03-round8.md) — 优化执行 + impeccable 美化：error 隐藏 hook、toast/通知/骨架屏/路由分包、SVG 图标/焦点态；抖音下载器调研（Evil0ctal vs jiji262）
- [2026-08-03 round 9](2026-08-03-round9.md) — 真实 Docker 部署（GitHub/apt/pip 被墙修复、离线 COPY）+ 抖音免 cookie 下载（分享页 _ROUTER_DATA，真实链接全链路 ✅）
