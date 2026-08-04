# 路线图与状态

> 规划类内容集中于此；README 只保留项目介绍与使用方式。

## 已拍板决策摘要

| # | 决策 |
|---|---|
| 1 | 定位 = 底座 + app#1（视频分享）；纪律 = 功能必须落在「数据库记录 + realtime」，不预建平台功能 |
| 2 | 平台 = 抖音 > 小红书（均为短视频）；全平台覆盖不做 |
| 3 | 止损线 = spike 打通「分享链接 → 下载 → 手机浏览器播放」才继续；失败降级为「手动上传 + 家庭相册」 |
| 4 | 后端 = PocketBase（单二进制）；下载 worker 为独立 Python 进程 |
| 5 | 前端 = 移动端信息流 + Vue 3 + TS；URL 直通入口 `/add?url=...` |
| 6 | 部署 = v1 局域网 HTTP + 固定 IP（DHCP 保留）；外网访问进 backlog（先测 80/443，被封则 DDNS + Caddy 8443） |
| 7 | 信任边界 = 读匿名、写需账号（管理员发放）、删 = 仅提交者或 admin |
| 8 | 数据模型 = 单表 `contents`；feed 按时间倒序；解析失败降级 `link_only` |
| 9 | 可持续性 = 旁路探针（金链接按平台复用最近 `ready` 记录、全链路复验、`probe_runs` + 邮件翻转报警）+ 家人可见服务状态角标 + yt-dlp 锁精确版（见 [ADR-0001](adr/0001-probe-monitoring.md)） |

完整决策背景见 [docs/DECISIONS.md](DECISIONS.md)。

## 当前状态

- [x] v1 代码：PocketBase（contents 集合 + 权限规则，8/8 规则矩阵通过）
- [x] v1 代码：下载 worker（yt-dlp，19/19 单测；瞬时错误重试、环境错误分类、失败可重试、抖音 cookies 支持）
- [x] v1 代码：Vue 3 前端（vitest 7/7 + 类型检查 + 构建；播放页 realtime、重试按钮）
- [x] v1 代码：docker-compose 编排 + 部署文档 + 数据备份脚本 + CI（矩阵/realtime/SDK/前端）
- [x] 本机部署验证：冒烟全过；B 站真实链接全链路（50.6MB 下载 + Range 206）
- [x] 提取器摸底：yt-dlp 2026.07.04 内置 Douyin / XiaoHongShu 提取器
- [x] 可持续性（ADR-0001）：探针（`probe.py` 全链路复验 + `probe_runs` 集合 + 邮件翻转报警 + `scripts/probe.sh` cron）+ 前端服务状态角标与 `/status` + yt-dlp 锁 2026.07.04（CI 从 requirements.txt 安装）
- [ ] **抖音真实链接验收**：反爬需浏览器 cookies（`YTDLP_COOKIES` 已支持），待配置 cookies.txt 后验证完整下载（见 [SPIKE.md](SPIKE.md)）
- [ ] **0.1.0 发布**：push / tag / GitHub Release（代码已就绪）

## Backlog

- 外网访问（先测 80/443 入站，被封则 DDNS + Caddy 走 8443）
- 小红书平台接入（提取器已内置，源选择已含）
- 更多内容类型（music/photo 等，`type` 字段已预留）与格子墙演化
- 手动排序/置顶（`sort_order`）
- 视频自动清理策略（worker `max_filesize=512MB` 已设上限）
- 探针覆盖更多平台（`PROBE_PLATFORMS` 已支持；新增平台需验证其 yt-dlp 提取器稳定）
