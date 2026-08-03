# homeshare 决策记录

来源：2026-08-03 `/grilling` 讨论，逐条拍板。状态：已达成共享理解，进入执行。

## 1. 是否做：真实用户与第一个杀手场景

- 用户 A（本项目发起人）：部分 app 只装在备用机/电脑上，家人不用那些 app，需要把「点开即看的视频链接/视频本身」分享出去——这是当前真实困扰。
- 场景 A 为主：手机存一条视频链接 → 其他设备实时看到并可播放。
- **接收端零摩擦是硬约束**：不装 app、不登录、点开即看。

## 2. 自建 vs 现成方案

- 现成项目盘点：MeTube（下载管理器，无家庭观看面）、Tube Archivist（观看 UI 但基本只支持 YouTube）、Immich/PhotoPrism（观看面强但无「链接→下载」入口）、Dashy/Homarr 类（config 驱动，已被否定）。
- 结论：**没有现成项目覆盖「抖音/小红书分享链接 → 去水印下载 → 家庭 feed 观看」完整链路**，确认自建。
- 纪律：下载引擎不自己造轮子（用 yt-dlp / 成熟解析服务）；开工先做 spike。
- **止损线**：spike 打通「分享链接 → 服务器下载 → 手机浏览器播放」全链路才继续；spike 失败则 MVP 降级为「手动上传视频文件 + 家庭相册式观看」（共享价值仍在，只是少了自动解析）。

## 3. MVP 范围

- 定位 = **底座 + app#1**（视频分享是第一个 app）。
- 纪律（已接受）：每个新功能必须以「数据库记录 + realtime 同步」形式落在底座上；一次性功能一律砍；v1 只建 app#1 实际用到的底座能力，不预建平台功能（没有插件市场、没有可视化编辑器、没有主题系统）。
- 平台：**抖音 > 小红书**，均为短视频；spike 只打抖音；v1 最多 2 个平台；解析不了的链接降级为 `link_only`（存原始链接，点开跳原站）——这是永久兜底，不是临时方案。

## 4. 后端选型：PocketBase

- 需求清单：多用户账号、持久化、realtime 订阅、视频文件存储、独立下载 worker。
- 对比：Supabase 自托管 = 5 个容器的运维负担，家庭规模用不到 Postgres 能力；自写后端 = 自己维护 auth + realtime，违反「不预建平台功能」纪律。
- **结论：PocketBase**（单二进制：SQLite + 账号 + realtime + 文件存储 + JS SDK，自带管理后台）。
- 附带：worker 独立进程（Python，直接 `import yt-dlp`）；视频文件由反向代理负责流式播放（spike 中验证 PocketBase 文件接口的 range 请求支持，不支持则用 Caddy/nginx 静态目录）。

## 5. 前端外壳

- **形态 a：移动端优先单页信息流**（视频卡片列表：封面/标题/提交者/播放按钮，点开进播放页）。「格子」抽象不做，但布局用 CSS grid 顺手实现，未来自然演化。
- 砍掉：wujie 微前端、插件注册表、事件总线、iframe 格子（全部服务于「第二个内容类型」的机制，v1 预建即违规）。
- 技术栈：**Vue 3 + TS**。
- 发送端：页面粘贴链接 + **URL 直通入口 `/add?url=...`**（供 iPhone 快捷指令 / Android 分享菜单一键 POST，无需原生 app）。

## 6. 部署与网络

- 环境事实：家庭服务器 = Linux + Docker；公网 IP（国内，实际上稳定，但按动态对待）；80/443 端口可用性未知；v1 家人主要在家庭 WiFi 看。
- **v1 访问路径：家庭局域网 HTTP + 固定 IP（路由器 DHCP 保留），不需要域名/TLS**。
- 运维动作：给服务器做 DHCP 保留或手动固定 IP，防止局域网 IP 漂移。
- **Backlog（外网访问）**：先测 80/443 是否被封 → 被封则 DDNS + Caddy 自动 HTTPS 走 8443；公网 IP 视为「实际上稳定」，将来用 DDNS 兜底。
- 部署形态：Docker Compose（pocketbase 容器 + worker 容器）；前端 SPA 构建产物放 PocketBase `pb_public`，由它托管。

## 7. 信任边界

- **读匿名**（接收方不登录的硬约束）；**写需账号**（PocketBase 邮箱+密码，账号由管理员创建发放，预计 1-2 个）。
- 写需账号的实利：内容有真实提交者；可撤销某人写权限；防局域网任意设备（访客、被攻破 IoT）塞垃圾/删内容。
- **删除权限 = 方案 A：仅提交者本人或 admin 可删**（防家庭场景误删）。

## 8. 数据模型

单表 `contents`（`plugins` 表砍掉）：

| 字段 | 类型 | 说明 |
|---|---|---|
| `type` | text | v1 恒为 `video`；预留 future: music/photo |
| `source` | text | `douyin` \| `xiaohongshu` \| `other` |
| `original_url` | text | 粘贴的分享链接 |
| `title` | text | 解析出的标题 |
| `poster` | file | 封面图 |
| `video_file` | file | 视频文件 |
| `status` | text | `pending` → `downloading` → `ready` \| `failed` \| `link_only` |
| `submitted_by` | relation | 提交者（自动填当前登录用户） |
| `created`/`updated` | auto | feed 按 `created` 倒序 |

权限规则（PocketBase record rule）：读匿名；写需登录；删 = 提交者或 admin。

## Backlog（未决/推迟）

- 外网访问（测端口 → DDNS + Caddy 8443）
- 小红书平台解析
- 手动排序/置顶（`sort_order`）
- 更多内容类型（music/photo 等）、格子墙演化
- 视频文件流式播放方案确认（spike 验证）
