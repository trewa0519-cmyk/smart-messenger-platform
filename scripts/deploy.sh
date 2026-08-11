#!/usr/bin/env bash
# ============================================================
#  Деплой на удалённый сервер (вызывается из GitHub Actions).
#
#  Требует секретов окружения:
#    SSH_HOST, SSH_USER, SSH_KEY  — доступ по SSH к серверу
#
#  На сервере должен быть docker + docker compose.
# ============================================================
set -euo pipefail

echo "=== Deploy: smart-messenger-platform ==="

if [[ -z "${SSH_HOST:-}" || -z "${SSH_USER:-}" || -z "${SSH_KEY:-}" ]]; then
  echo "⚠ SSH_HOST/SSH_USER/SSH_KEY не заданы — деплой пропущен."
  exit 0
fi

DEPLOY_DIR="/opt/smart-messenger-platform"

# Ключ для этой сборки
echo "${SSH_KEY}" > /tmp/deploy_key
chmod 600 /tmp/deploy_key

# Копируем compose-файл и .env.example на сервер
scp -i /tmp/deploy_key -o StrictHostKeyChecking=no \
  infra/docker-compose.yml .env.example \
  "${SSH_USER}@${SSH_HOST}:${DEPLOY_DIR}/"

# Поднимаем сервисы
ssh -i /tmp/deploy_key -o StrictHostKeyChecking=no \
  "${SSH_USER}@${SSH_HOST}" \
  "cd ${DEPLOY_DIR} && \
   test -f .env || cp .env.example .env && \
   docker compose up -d --build && \
   echo 'Deploy OK'"

rm -f /tmp/deploy_key
