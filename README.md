# homeshare

数据驱动的家庭共享空间 —— 底座 + 第一个 app（视频分享）。

**定位**：与 Dashy/Homarr 等 config 驱动导航页相对。格子和内容都是数据库记录，任一设备写入，其他设备实时可见。视频分享（把只装在备用机/电脑上的 app 里的内容「点开即看」地分享给家人）是底座上的第一个 app。

**核心性质**：每个能力必须以「数据库记录 + realtime 同步」的形式落在底座上；凡是只能一次性使用、不进底座的东西，一律砍掉。

## 架构

```
手机/平板/PC 浏览器（Vue 3 + TS 单页，移动端优先信息流）
        │  HTTP（v1：家庭局域网）
        ▼
Caddy/nginx（v1 未启用，外网访问时引入）
        ▼
PocketBase（SQLite + 账号 + realtime + 文件存储，同时托管前端 SPA）
        ▲
        │ 轮询 pending / realtime
Python worker（yt-dlp 下载引擎，独立容器）
```

## 已拍板决策

| # | 决策 |
|---|---|
| 1 | 定位 = 底座 + app#1；纪律 = 功能必须落在「记录 + realtime」，v1 不预建平台功能 |
| 2 | 平台 = 抖音 > 小红书（均为短视频）；spike 打抖音；全平台覆盖不做 |
| 3 | 止损线 = spike 打通「分享链接 → 下载 → 手机浏览器播放」才继续；失败降级为「手动上传 + 家庭相册」 |
| 4 | 后端 = PocketBase（单二进制）；下载 worker 为独立 Python 进程 |
| 5 | 前端 = 形态 a（移动端信息流）+ Vue 3 + TS；URL 直通入口 `/add?url=...` |
| 6 | 部署 = v1 局域网 HTTP + 固定 IP（DHCP 保留）；外网访问进 backlog（先测 80/443，被封则 DDNS + Caddy 8443） |
| 7 | 信任边界 = 读匿名、写需账号（账号由管理员发放）、删 = 仅提交者或 admin |
| 8 | 数据模型 = 单表 `contents`；`plugins` 表砍掉；feed 按时间倒序；解析失败降级 `link_only` |

完整决策记录见 [docs/DECISIONS.md](docs/DECISIONS.md)，spike 验收清单见 [docs/SPIKE.md](docs/SPIKE.md)。

## 目录结构

```
backend/
  Dockerfile             PocketBase 镜像（固定版本 + sha256 校验）
  docker-entrypoint.sh   superuser 引导 + serve
  pb_migrations/         数据库迁移（contents 集合 = 源码，必须入库）
  pb_public/             前端构建产物（PocketBase 直接托管）
worker/
  worker.py              下载 worker（yt-dlp）
  tests/                 单测
frontend/                Vue 3 + TS 源码（npm run build 产出到 backend/pb_public）
docker-compose.yml       一键部署（pocketbase + worker 两容器）
docs/
  DECISIONS.md           决策记录（grilling 结论）
  SPIKE.md               spike 验收清单
```

## 部署（家庭服务器）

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

- 前端：`http://192.168.1.10:8080`（手机/平板/PC 浏览器直接打开）
- 管理后台：`http://192.168.1.10:8080/_/`（用 `.env` 里的管理员账号登录）
- **创建家人账号**：管理后台 → Users 集合 → 新建记录（邮箱 + 密码），把账号发给会「存内容」的家人；只看的人不需要账号。
- **抖音解析（cookies）**：抖音反爬需要浏览器 cookies。用浏览器扩展（如 "Get cookies.txt LOCALLY"）从你的抖音会话导出 `cookies.txt` 放到仓库根目录，解除 `docker-compose.yml` 中 worker 的 cookies 挂载注释后 `docker compose up -d`。不配置时抖音链接自动降级为原始链接（仍可点开跳转）。
- 升级：`git pull && docker compose up -d --build`
- **数据备份**（建议 cron 每日）：`DATA_DIR=./pb_data BACKUP_DIR=./backups bash scripts/backup.sh`（保留最近 7 份；备份文件含数据库与全部视频）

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

## 状态

- [x] v1 代码：PocketBase（contents 集合 + 权限规则，8/8 规则矩阵通过）
- [x] v1 代码：下载 worker（yt-dlp，11/11 单测通过；瞬时错误重试、失败可重试）
- [x] v1 代码：Vue 3 前端（vitest 7/7 + 类型检查 + 构建通过；播放页 realtime）
- [x] v1 代码：docker-compose 编排 + 部署文档 + 数据备份脚本 + CI
- [x] 提取器摸底：yt-dlp 2026.07.04 内置 Douyin / XiaoHongShu 提取器
- [ ] Spike 验收：**抖音真实链接 → 家庭服务器 → 手机浏览器播放**（需在服务器上实跑，见 docs/SPIKE.md）
- [ ] Backlog：外网访问、小红书解析、更多内容类型、手动排序
