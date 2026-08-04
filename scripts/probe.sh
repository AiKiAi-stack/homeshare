#!/usr/bin/env bash
# 探针宿主包装：docker exec 进 worker 容器跑探针（复用其依赖与网络）
# 用法：bash scripts/probe.sh                          # 全平台跑一次
#       bash scripts/probe.sh --platform douyin        # 只跑指定平台
# 退出码：任一平台失败 → 1（供 cron 感知）；全部正常/未监测 → 0
set -euo pipefail

docker exec homeshare-worker python -u /app/probe.py "$@"
