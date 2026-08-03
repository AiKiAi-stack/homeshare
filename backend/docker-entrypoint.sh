#!/bin/sh
set -e

# 首次启动用环境变量引导 superuser（幂等；无变量则跳过）
if [ -n "${PB_ADMIN_EMAIL}" ] && [ -n "${PB_ADMIN_PASSWORD}" ]; then
  /pb/pocketbase superuser upsert "${PB_ADMIN_EMAIL}" "${PB_ADMIN_PASSWORD}" >/dev/null 2>&1 || true
fi

exec /pb/pocketbase serve \
  --http=0.0.0.0:${PB_PORT:-8080} \
  --dir=/pb/pb_data \
  --migrationsDir=/pb/pb_migrations \
  --publicDir=/pb/pb_public \
  --hooksDir=/pb/pb_hooks
