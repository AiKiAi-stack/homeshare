# Changelog

## Unreleased — 平台扩展：三平台 + 自动探测 + 平台 cookie

### 平台
- 三平台定型（抖音自家免 cookie / 小红书 / B 站，通用引擎实测通过）；**快手移除**（yt-dlp 无提取器，见调研票 #30）
- `contents.source` 扩枚举 + 存量回填；检测规则收敛到 `platforms.ts`（前端）与 `worker.py`（worker），含 `xhslink.cn`
- 平台图标（Simple Icons CC0 内嵌）+ AddView 图标胶囊自动切换 + ContentCard 平台角标

### 平台 cookie
- `platform_cookies` 集合（每平台一条、全家共用，读/写需登录）；worker 注入 yt-dlp
- 需-cookie 失败明确提示 + UI 引导配置弹窗（F12→Network→复制 Cookie）+ 配置后重试

### 工程
- worker 平台映射去重收敛；84/84 worker、17/17 前端单测

## Unreleased — 可持续性：探针监控 + 服务状态 + 版本锁定

### 探针
- 新增探针（`worker/probe.py` + `probe_runs` 集合）：金链接复用全家最近成功记录，每日全链路复验各平台解析链路（解析→下载→校验→清理），失败分类（链接失效/结构漂移/反爬/无水印源失效/环境）
- 报警邮件（`worker/alert.py`，smtplib 零依赖）：状态翻转才发（绿→红附证据、红→绿恢复），持续红不轰炸；SMTP_* 环境变量可配
- `scripts/probe.sh` 宿主包装 + host cron 每日；退出码反映健康
- 平台泛化：`PROBE_PLATFORMS` 可配（默认 douyin；其余走通用引擎）

### 服务状态
- 前端顶栏角落状态角标：全绿→绿 / 至少一红→黄 / 全红→红；未监测不计入；无监测结果前隐藏
- `/status` 页面：各平台卡片（最近探针结果状态点 + 能力矩阵「支持/暂不支持」），`probe_runs` realtime 实时更新

### 工程
- yt-dlp 锁精确版 2026.07.04；CI 改从 `worker/requirements.txt` 安装依赖

### 部署（沿用此前未发布）
- 国内网络适配：后端 PocketBase 改为本地 COPY（离线构建，避免容器内下载 GitHub）；worker apt/pip 换清华源
- `docker compose up -d --build` 一键起两容器（backend/worker），局域网前端 `:8080` 直接访问

### 抖音（沿用此前未发布）
- 新增免 cookie 抖音下载器（`worker/douyin.py`）：分享页 `_ROUTER_DATA` 解析标题 + 无水印视频 + 封面，无需导出 cookies
- 短链 `v.douyin.com` 自动解析；`playwm`→`play` 无水印，失败回退带水印
- worker 按来源 dispatch（抖音走新路径，其余 yt-dlp）；测试 29/29（含 douyin 10 个）

## 0.1.0 — v1 MVP（代码完成，待服务器验收与发布）

数据驱动的家庭共享空间「底座 + 视频分享 app」首个版本。

### 功能
- 存链接：粘贴分享链接（含 `/add?url=` 直通入口），记录进入下载队列
- 下载管道：yt-dlp 自动解析下载（抖音/小红书提取器内置），状态实时可见
- 播放：手机浏览器免装 app 点开即看（视频 Range 流式已验证）
- 降级兜底：解析失败自动降级为原始链接（`link_only`）；瞬时错误自动重试
- 失败恢复：`failed` 记录可一键「重试/重新下载」
- 权限：读匿名、写需登录（账号由管理员发放）、删除/重试仅本人（API 规则强制）

### 架构
- 后端：PocketBase 0.39.10（单二进制，SQLite + auth + realtime + 文件存储）
- worker：Python + yt-dlp 独立进程（状态机、启动自愈、512MB 体积上限）
- 前端：Vue 3 + TS 移动端优先信息流（feed / 播放 / 添加 / 登录）
- 部署：docker-compose 两容器 + 命令级部署文档 + 数据备份脚本

### 质量
- 后端权限规则矩阵 8/8、worker 单测 11/11、前端 vitest 7/7
- npm audit 0 漏洞；GitHub Actions CI（后端 e2e + 前端构建/测试/产物一致性）

### 已知限制（见 docs/SPIKE.md 与 RIL）
- 抖音真实链接解析需家庭服务器实跑验收（止损门槛）
- 外网访问、小红书接入、排序置顶、更多内容类型在 backlog
