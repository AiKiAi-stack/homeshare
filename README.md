# homeshare

把只装在备用机/电脑上的 app 里的视频，一键存进家里的小服务器——全家任何设备在浏览器里**点开即看**，不用装 app、不用登录。

## 它解决什么问题

有些 app 只装在你的备用机或电脑上，家里人不用这些 app。你在里面刷到好视频，想分享给家人：发微信链接打不开、对方没装 app、链接还会失效。

homeshare 的做法：**粘贴分享链接 → 家里的小服务器自动下载视频本体 → 家人在手机/平板/电视浏览器直接播放**。

## 特性

- **存链接即分享**：粘贴抖音 / 小红书 / B 站等分享链接，服务器自动解析下载，标题自动提取
- **免装 app、免登录观看**：接收方零摩擦，浏览器打开即看（视频 Range 流式，可拖动进度）
- **实时同步**：任一设备存入的内容，其他设备秒级可见（realtime 推送）
- **失败兜底**：解析不了的链接自动降级为原始链接（可点开跳原站），不阻塞使用
- **数据自持**：视频文件与数据全部存在你自己的服务器上，不依赖任何第三方
- **可扩展底座**：内容 = 数据库记录 + realtime 同步，未来加音乐/照片/待办等类型只需新增记录

## 快速开始（家庭服务器）

前置：服务器已装 Docker + Docker Compose；路由器给服务器做了 DHCP 保留（固定局域网 IP）。

```bash
git clone https://github.com/AiKiAi-stack/homeshare.git
cd homeshare
cp .env.example .env      # 编辑：PB_ADMIN_EMAIL / PB_ADMIN_PASSWORD
docker compose up -d --build
```

- 前端：`http://<服务器IP>:8080`（手机/平板/PC 浏览器直接打开）
- 管理后台：`http://<服务器IP>:8080/_/`（用 `.env` 管理员账号登录，创建家人账号）
- **抖音解析**：默认走免 cookie 的公开分享页解析（标题+无水印视频），开箱即用；若分享页被限流可配置浏览器 `cookies.txt` 兜底（见下方部署说明）

完整部署细节（含 cookies、升级、备份）见下方「部署说明」。

## 技术栈

| 层 | 选型 |
|---|---|
| 后端 | PocketBase 0.39（SQLite + 账号体系 + realtime + 文件存储，单二进制） |
| 下载 worker | Python + yt-dlp（独立进程） |
| 前端 | Vue 3 + TypeScript（移动端优先单页） |
| 部署 | Docker Compose（pocketbase + worker 两容器） |

## 架构

```
手机/平板/PC 浏览器（Vue 3 + TS，移动端优先信息流）
        │  HTTP
        ▼
PocketBase（SQLite + 账号 + realtime + 文件存储，托管前端 SPA 与视频文件）
        ▲
        │ 轮询 / realtime
Python worker（yt-dlp 下载引擎）
```

## 文档

- [docs/DECISIONS.md](docs/DECISIONS.md) — 立项决策记录（定位、止损线、信任边界、数据模型）
- [docs/ROADMAP.md](docs/ROADMAP.md) — 路线图与状态（含 Backlog）
- [docs/SPIKE.md](docs/SPIKE.md) — spike 验收清单
- [docs/ril/](docs/ril/) — 项目长期记忆（关键发现与踩坑记录）

## 部署说明

前置：服务器已装 Docker + Docker Compose 插件；路由器给服务器做了 DHCP 保留（固定局域网 IP）。

```bash
# 1. 克隆仓库（假设固定 IP 为 192.168.1.10，按实际修改）
git clone https://github.com/AiKiAi-stack/homeshare.git
cd homeshare

# 2. 配置环境变量
cp .env.example .env
#   编辑 .env：PB_ADMIN_EMAIL / PB_ADMIN_PASSWORD 换成你自己的

# 3. 构建并启动（首次会拉取基础镜像，需要几分钟）
docker compose up -d --build

# 4. 验证
docker compose ps                 # 两个容器都应为 running
curl http://192.168.1.10:8080/    # 应返回首页 HTML
```

- **创建家人账号**：管理后台 → Users 集合 → 新建记录（邮箱 + 密码），把账号发给会「存内容」的家人；只看的人不需要账号。
- **抖音解析**：worker 内置免 cookie 路径——解析分享页 `_ROUTER_DATA` 直接取无水印视频，无需任何配置。若分享页被反爬限流，可用浏览器扩展（如 "Get cookies.txt LOCALLY"）从抖音会话导出 `cookies.txt` 放到仓库根目录，解除 `docker-compose.yml` 中 worker 的 cookies 挂载注释并设置 `YTDLP_COOKIES` 环境变量后 `docker compose up -d`。仍失败时自动降级为原始链接（可点开跳转）。
- 升级：`git pull && docker compose up -d --build`
- **数据备份**（建议 cron 每日）：`DATA_DIR=./pb_data BACKUP_DIR=./backups bash scripts/backup.sh`（保留最近 7 份；备份文件含数据库与全部视频）
- **解析链路探针**（建议 cron 每日，可选）：探针每天复验各平台「解析→下载」链路，结果进 `probe_runs`，家人界面顶栏角标可见；配置 SMTP 后状态翻转会邮件报警。开启：
  1. `.env` 填 SMTP（见 `.env.example` 注释，QQ/163 邮箱需开 SMTP 拿授权码）；
  2. crontab 加一行（每日 6 点）：
     `0 6 * * * cd /path/to/homeshare && bash scripts/probe.sh >> /tmp/homeshare-probe.log 2>&1`
  3. 自检：手动跑 `bash scripts/probe.sh`，然后打开前端顶栏角标或 `/status` 查看各平台状态。

## 本地开发

```bash
# 后端（本地无 Docker 时的验证方式）
# 1) 下载 PocketBase 二进制（与 backend/Dockerfile 中的版本一致）：
#    https://github.com/pocketbase/pocketbase/releases/tag/v0.39.10
#    解压后：./pocketbase serve --http=127.0.0.1:8090 \
#       --dir=./pb_data --migrationsDir=backend/pb_migrations --publicDir=backend/pb_public
# 2) 或者跑一键后端验证（自动起服务+规则矩阵+realtime，需要 pb 二进制）：
PB_BIN=/path/to/pocketbase bash scripts/e2e_backend.sh
#    对已运行实例单独验证：SDK 兼容（node scripts/sdk_check.mjs，需先 npm install）、
#    realtime 推送（node scripts/realtime_check.mjs）

# worker 单测
cd worker && python3 -m unittest discover -s tests

# 前端
cd frontend && npm install && npm run dev
npm test        # vitest 单测
npm run build   # 产出 frontend/dist，拷贝到 backend/pb_public/
```

## 目录结构

```
backend/            PocketBase 镜像 + 迁移（contents 集合）+ 前端构建产物 pb_public
worker/             yt-dlp 下载 worker（worker.py + 单测）
frontend/           Vue 3 + TS 源码
scripts/            验证/部署/备份脚本（e2e、realtime、SDK 检查、冒烟、备份）
docs/               决策记录、路线图、spike 验收、RIL 项目记忆
docker-compose.yml  一键部署
```
