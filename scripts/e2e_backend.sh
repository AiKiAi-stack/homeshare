#!/usr/bin/env bash
# 后端端到端验证：fresh 数据目录 → superuser 引导 → 起服务 → 规则矩阵 → 清理
#
# 用法：PB_BIN=/path/to/pocketbase PORT=8091 bash scripts/e2e_backend.sh
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PB_BIN="${PB_BIN:-pocketbase}"
PORT="${PORT:-8090}"
BASE_URL="http://127.0.0.1:${PORT}"
ADMIN_EMAIL="${PB_ADMIN_EMAIL:-admin@test.local}"
ADMIN_PASSWORD="${PB_ADMIN_PASSWORD:-testpass123}"
DATA_DIR="$(mktemp -d)"

cleanup() {
  kill "${PB_PID:-0}" 2>/dev/null || true
  rm -rf "$DATA_DIR"
}
trap cleanup EXIT

"$PB_BIN" superuser upsert "$ADMIN_EMAIL" "$ADMIN_PASSWORD" --dir="$DATA_DIR" >/dev/null

"$PB_BIN" serve --http="127.0.0.1:${PORT}" \
  --dir="$DATA_DIR" \
  --migrationsDir="$REPO_ROOT/backend/pb_migrations" \
  --publicDir="$REPO_ROOT/backend/pb_public" \
  --hooksDir="$DATA_DIR/hooks" >/dev/null 2>&1 &
PB_PID=$!

for _ in $(seq 1 30); do
  curl -sf "$BASE_URL/api/health" >/dev/null 2>&1 && break
  sleep 1
done

if ! curl -sf "$BASE_URL/api/health" >/dev/null 2>&1; then
  echo "错误：PocketBase 未在 $BASE_URL 就绪（30s 超时）" >&2
  exit 1
fi

PB_BASE_URL="$BASE_URL" \
PB_SUPERUSER_EMAIL="$ADMIN_EMAIL" \
PB_SUPERUSER_PASSWORD="$ADMIN_PASSWORD" \
  python3 "$REPO_ROOT/scripts/rule_matrix.py"

# realtime 推送验证（SSE 连接 → 订阅 → create/update/delete 推送断言）
PB_BASE_URL="$BASE_URL" \
PB_ADMIN_EMAIL="$ADMIN_EMAIL" \
PB_ADMIN_PASSWORD="$ADMIN_PASSWORD" \
  node "$REPO_ROOT/scripts/realtime_check.mjs"
