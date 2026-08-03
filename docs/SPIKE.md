# Spike：抖音分享链接 → 服务器下载 → 手机浏览器播放

**这是止损门槛**：spike 通过才继续 v1；失败则 MVP 降级为「手动上传视频文件 + 家庭相册式观看」。

## 本地已验证（2026-08-03，无需服务器）

- [x] 后端迁移与权限规则：`bash scripts/e2e_backend.sh` → 8/8 矩阵通过
- [x] worker 真实下载链路：pending → downloading → ready（yt-dlp 下载 5.26MiB 视频 + 标题提取 + 文件上传）
- [x] 视频文件 Range 流式：`GET /api/files/...` 返回 206 + Content-Range（手机播放器拖动可用，v1 无需 Caddy/nginx）
- [x] 前端：vue-tsc + vite build 通过；PocketBase 托管首页与资源 200

## 待服务器实跑（止损门槛的剩余部分）

- [ ] 手机抖音 app 复制分享链接，粘贴到 homeshare 页面，记录进入 `pending`
- [ ] worker 自动接手：`pending → downloading → ready`，状态变化 realtime 可见
- [ ] 另一台设备（手机浏览器，家庭 WiFi）打开 feed，点开视频**直接播放**（无需任何 app、无需登录）
- [ ] 解析失败的链接自动降级为 `link_only`
- [x] 全程运行在家庭服务器 Docker Compose 上（`pocketbase` + `worker` 两容器）
- [x] **抖音真实链接解析**（免 cookie 分享页 `_ROUTER_DATA` 路径，2026-08-03 实测
  `v.douyin.com` 短链 → 无水印视频全链路 ✅；详见 [ril/2026-08-03-round9.md](ril/2026-08-03-round9.md)）

## 实施步骤草案

1. 服务器：`docker compose up` 启动 PocketBase（挂载数据卷；管理后台 `/_/`）
2. 建 `contents` 集合（字段见 DECISIONS.md §8）+ 权限规则（读匿名、写需登录、删=提交者或 admin）
3. 管理后台创建 2 个账号（用户自己 + 一位家人）
4. worker：Python 脚本轮询 `status=pending`（或订阅 realtime）→ `yt-dlp` 下载（抖音解析）→ 提取标题/封面 → 上传文件 → 更新状态；失败 → `link_only`
5. 前端：最小 Vue 3 页面（feed 列表 + 播放 + 粘贴链接 + `/add?url=` 入口），构建产物放 `pb_public`
6. 局域网验证：手机 A 存链接 → 手机 B 点开即看

## 风险与缓解

| 风险 | 缓解 |
|---|---|
| 抖音解析不稳定（反爬变化） | 免 cookie 分享页路径（见 round 9）+ 降级 `link_only` 兜底 + 瞬时错误自动重试；解析层独立可替换（douyin.py） |
| ~~PocketBase 文件接口不支持视频 range 流式播放~~ | **已解除（2026-08-03 实测 206 + Content-Range）**，v1 无需 Caddy/nginx |
| 视频体积（短视频 ~10-50MB，上限 512MB） | worker `max_filesize` 与 schema 一致；后续可加自动清理策略 |
| 局域网 IP 漂移 | 路由器 DHCP 保留（部署步骤的一部分） |
