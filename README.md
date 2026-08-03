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
docs/
  DECISIONS.md   决策记录（grilling 结论）
  SPIKE.md       spike 验收清单
README.md
```

## 状态

- [ ] Spike：抖音分享链接 → 服务器下载 → 手机浏览器播放（止损门槛）
- [ ] v1 MVP：PocketBase 部署 + contents 表 + worker + Vue 3 前端 + 局域网部署
- [ ] Backlog：外网访问、小红书解析、更多内容类型、手动排序
