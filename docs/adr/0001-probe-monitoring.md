# 探针监控架构（金链接 + 旁路全链路复验）

抖音解析走自家 `parse_share_page` 手撕 `_ROUTER_DATA`，上游结构/反爬一改就静默降级 `link_only`，家人察觉前没人知道。我们决定建旁路探针：每日 host cron `docker exec` 进 worker 容器，取各平台最近 `ready` 记录当金链接，全链路复验（解析→下载→校验→删临时文件），失败分类（链接失效/结构漂移/反爬/无水印源失效/环境/未知），结果写入 `probe_runs` 集合，**仅在状态翻转时**发邮件报警（附原始 HTML 证据），并由前端服务状态角标消费。yt-dlp 锁精确版，CI 从 `requirements.txt` 安装。

## Considered Options

- CI scheduled job：排除——摸不到家庭数据库，且 GitHub IP 与家庭 IP 对反爬待遇不同，结果不可信
- 维护一批永不删除的测试链接：排除——要人工维护，且不是真实使用
- worker 内嵌定时任务：排除——把下载队列与健康监测混进一个进程
- 探针只做「解析+可达性」：排除——不如全链路忠实，抓不住「URL 活着但给的是 HTML」类故障
- 备用下载器（Evil0ctal/jiji262）：排除——都要浏览器 cookie，用户导不出（round 8/9 已拍板）
- 每次失败都发邮件：排除——连续红会淹没真实报警

## Consequences

- 探针频率受家庭使用频率限制：平台无金链接即「未监测」，角标灰点
- F3「无水印 hack 失效但内容带水印」自动探针测不出，属残余风险，仅能验证 URL 存活
- 新增 `probe_runs` 集合与前端 `/status` 展开视图，`probe_runs` 走 realtime
