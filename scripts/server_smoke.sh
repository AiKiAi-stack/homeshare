#!/usr/bin/env bash
# 服务器部署冒烟测试：验证已部署实例的完整链路（前端 + worker 真实下载 + Range 流式）
#
# 用法（在家庭服务器上）：
#   cd homeshare && set -a && source .env && set +a
#   bash scripts/server_smoke.sh http://127.0.0.1:8080
#
# 通过后只剩最后一步 spike 验收：手机抖音复制真实链接 → 粘贴到首页。
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:8080}"
ADMIN_EMAIL="${PB_ADMIN_EMAIL:?需要 PB_ADMIN_EMAIL（先 source .env）}"
ADMIN_PASSWORD="${PB_ADMIN_PASSWORD:?需要 PB_ADMIN_PASSWORD}"
TEST_URL="https://github.com/mediaelement/mediaelement-files/raw/master/big_buck_bunny.mp4"
SMOKE_EMAIL="smoke@homeshare.local"
SMOKE_PASS="smokepass123"
REC_ID=""

cleanup() {
  # 清理测试记录与临时账号（失败路径也执行）
  if [ -n "$REC_ID" ] && [ -n "${UTOKEN:-}" ]; then
    curl -sf -X DELETE "$BASE_URL/api/collections/contents/records/$REC_ID" \
      -H "Authorization: $UTOKEN" >/dev/null 2>&1 || true
  fi
  if [ -n "${USER_ID:-}" ] && [ -n "${TOKEN:-}" ]; then
    curl -sf -X DELETE "$BASE_URL/api/collections/users/records/$USER_ID" \
      -H "Authorization: $TOKEN" >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT

say() { printf '\n== %s ==\n' "$*"; }

say "1. 健康检查"
curl -sf "$BASE_URL/api/health" >/dev/null && echo "通过"

say "2. 前端服务"
curl -sf "$BASE_URL/" | grep -q "homeshare" && echo "通过（首页正常返回）"

say "3. 登录 superuser"
TOKEN=$(curl -sf -X POST "$BASE_URL/api/collections/_superusers/auth-with-password" \
  -H 'Content-Type: application/json' \
  -d "{\"identity\":\"$ADMIN_EMAIL\",\"password\":\"$ADMIN_PASSWORD\"}" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['token'])")
echo "通过"

say "4. 创建临时用户 + 测试记录（等待 worker 下载，最长 120s）"
USER_ID=$(curl -sf -X POST "$BASE_URL/api/collections/users/records" \
  -H "Authorization: $TOKEN" -H 'Content-Type: application/json' \
  -d "{\"email\":\"$SMOKE_EMAIL\",\"password\":\"$SMOKE_PASS\",\"passwordConfirm\":\"$SMOKE_PASS\"}" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
UTOKEN=$(curl -sf -X POST "$BASE_URL/api/collections/users/auth-with-password" \
  -H 'Content-Type: application/json' \
  -d "{\"identity\":\"$SMOKE_EMAIL\",\"password\":\"$SMOKE_PASS\"}" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['token'])")
REC_ID=$(curl -sf -X POST "$BASE_URL/api/collections/contents/records" \
  -H "Authorization: $UTOKEN" -H 'Content-Type: application/json' \
  -d "{\"type\":\"video\",\"source\":\"other\",\"original_url\":\"$TEST_URL\",\"status\":\"pending\",\"submitted_by\":\"$USER_ID\"}" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
echo "记录 $REC_ID 已创建"

STATUS=""
for _ in $(seq 1 40); do
  STATUS=$(curl -sf "$BASE_URL/api/collections/contents/records/$REC_ID" \
    -H "Authorization: $UTOKEN" \
    | python3 -c "import json,sys; print(json.load(sys.stdin)['status'])")
  [ "$STATUS" = "ready" ] && break
  echo "  状态: $STATUS ..."
  sleep 3
done

if [ "$STATUS" != "ready" ]; then
  echo "错误：worker 未在 120s 内完成下载（当前 $STATUS）。请检查：docker compose ps / docker compose logs worker" >&2
  exit 1
fi
echo "worker 下载完成 ✓"

say "5. 视频 Range 流式（播放器拖动）"
FILE_PATH=$(curl -sf "$BASE_URL/api/collections/contents/records/$REC_ID" \
  -H "Authorization: $UTOKEN" \
  | python3 -c "
import json, sys
d = json.load(sys.stdin)
print(f\"{d['collectionId']}/{d['id']}/{d['video_file']}\")")
CODE=$(curl -s -o /dev/null -w "%{http_code}" -H "Range: bytes=0-1023" \
  "$BASE_URL/api/files/$FILE_PATH")
if [ "$CODE" = "206" ]; then
  echo "通过（206 Partial Content）"
else
  echo "错误：Range 请求返回 $CODE" >&2
  exit 1
fi

echo
echo "冒烟测试全部通过 ✅"
echo "最后一步 spike 验收：手机抖音复制真实分享链接 → 粘贴到首页存链接 → 另一台设备点开即看"
