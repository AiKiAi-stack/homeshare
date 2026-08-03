#!/usr/bin/env bash
# homeshare 数据备份：打包 PocketBase 数据目录，保留最近 KEEP 份
#
# 用法（建议 cron 每日执行）：
#   PB_BIN=/path/to/pocketbase DATA_DIR=./pb_data BACKUP_DIR=./backups KEEP=7 \
#     bash scripts/backup.sh
#
# 注意：SQLite 在线打包在低写入负载下是安全的；如需严格一致性，
# 可先 `docker compose stop pocketbase` 再备份、完事再启动。
set -euo pipefail

PB_BIN="${PB_BIN:-pocketbase}"
DATA_DIR="${DATA_DIR:-./pb_data}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
KEEP="${KEEP:-7}"

mkdir -p "$BACKUP_DIR"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="$BACKUP_DIR/homeshare-pb-$STAMP.tar.gz"

tar -czf "$OUT" -C "$(dirname "$DATA_DIR")" "$(basename "$DATA_DIR")"
echo "备份完成: $OUT ($(du -h "$OUT" | cut -f1))"

# 清理旧备份，保留最近 KEEP 份
ls -1t "$BACKUP_DIR"/homeshare-pb-*.tar.gz 2>/dev/null \
  | tail -n +$((KEEP + 1)) \
  | xargs -r rm -f
echo "已保留最近 $KEEP 份备份"
