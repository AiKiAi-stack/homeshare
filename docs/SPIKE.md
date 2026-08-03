# Spike：抖音分享链接 → 服务器下载 → 手机浏览器播放

**这是止损门槛**：spike 通过才继续 v1；失败则 MVP 降级为「手动上传视频文件 + 家庭相册式观看」。

## 验收标准（全部满足才算通过）

- [ ] 从手机抖音 app 复制分享链接，粘贴到 homeshare 页面，记录进入 `pending`
- [ ] worker 自动接手：解析 → `downloading` → 下载完成 → `ready`，状态变化实时可见（realtime）
- [ ] 另一台设备（手机浏览器，家庭 WiFi）打开 feed，点开视频**直接播放**（无需任何 app、无需登录）
- [ ] 解析失败的链接自动降级为 `link_only`（feed 中显示原始链接，点开跳原站），不阻塞其他内容
- [ ] 全程运行在家庭服务器 Docker Compose 上（`pocketbase` + `worker` 两容器）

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
| 抖音解析不稳定（反爬变化） | 降级 `link_only` 兜底；解析层独立可替换 |
| PocketBase 文件接口不支持视频 range 流式播放 | spike 中验证；不支持则加 Caddy/nginx 静态目录 |
| 视频体积（短视频 ~10-50MB） | 家庭磁盘足够；后续可加自动清理策略 |
| 局域网 IP 漂移 | 路由器 DHCP 保留（部署步骤的一部分） |
