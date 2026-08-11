# Smart Messenger Platform

Мессенджер на микро-сервисах: SMS-авторизация по номеру телефона, чаты в
реальном времени (WebSocket), доставка через Redis + Celery, сжатие медиа на
лету, статусы «печатает…», прочтения сообщений и **нейро-модерация** сообщений
CNN-моделью.

> 🚧 Учебно-демонстрационный проект. Код написан «как в проде» по паттернам,
> но перед продакшеном нужен аудит безопасности (см. `SECURITY.md`).

---

## 🏗 Архитектура

```mermaid
flowchart LR
    U[Пользователь] -->|HTTPS /api/*| N[Nginx :80]
    N -->|/api/*| G[gateway-api]
    G -->|/auth/*| A[auth-service]
    G -->|/api/*| M[messaging-service]

    A --> R[(Redis)]
    A --> P[(PostgreSQL)]
    A -.->|SMS API| S[SMS-агрегатор]

    M --> R
    M --> P
    M -->|WebSocket| C[Клиент чата]

    M -->|задача Celery| W[worker / deliverer]
    W -->|pub/sub| R

    M -.->|/classify| ML[ml-backend · CNN]

    subgraph Инфраструктура
        N
        R
        P
    end
```

### Сервисы

| Сервис           | Порт | Роль                                                              |
| ---------------- | ---- | ----------------------------------------------------------------- |
| `gateway-api`    | 8000 | Единая точка входа, проверка JWT, метрики Prometheus              |
| `auth-service`   | 8001 | `/send-code`, `/verify-code` — вход по SMS                        |
| `messaging-service` | 8002 | Чаты, сообщения, WebSocket, файлы, статусы «печатает…», прочтения |
| `messaging-worker` | –   | Celery: доставка сообщений через Redis pub/sub                   |
| `ml-backend`     | 8003 | TextCNN: классификация токсичности сообщений                      |
| `frontend`       | 5173 | Vue 3 + Vite (AuthScreen, ChatWindow, MessageInput)               |
| `nginx`          | 80   | Reverse proxy                                                     |
| `postgres`       | 5432 | Хранилище пользователей, чатов, сообщений                         |
| `redis`          | 6379 | Коды подтверждения, очереди, pub/sub, typing-статусы              |

---

## ✨ Фичи («плюшечки»)

1. **SMS-авторизация** с нормализацией телефона через `phonenumbers` (E.164),
   cooldown на повторную отправку + **Redis rate limiter** (лимит на час).
2. **Mock-режим SMS**: код печатается в логи — разработка без реального провайдера.
3. **Сквозной request-id** и **структурированные JSON-логи** — можно трассировать
   запрос через все сервисы.
4. **`/health` + `/ready`** у каждого сервиса и healthcheck в docker-compose.
5. **Метрики Prometheus** (`/metrics`) в gateway: количество и длительность запросов.
6. **Sentry** — подключается одной переменной `SENTRY_DSN`.
7. **Read receipts**: модель `Message.read_by`, эндпоинт `mark-read`, счётчик непрочитанных.
8. **«Печатает…»** — асинхронный Redis-менеджер с TTL, пушится через WebSocket.
9. **Нейро-модерация**: `messaging-service` спрашивает `ml-backend` (TextCNN),
   сообщения с токсичностью выше порога блокируются/помечаются.
10. **Медиа**: Pillow сжимает фото (WEBP q75 / PNG), вырезает EXIF (приватность!),
    лимит размера файла.
11. **Alembic-миграции** + идемпотентный `init_db.py`.
12. **CI/CD**: GitHub Actions — линт + тесты на каждый PR, сборка образов в GHCR
    и деплой по пушу в `main`.
13. **pre-commit** хуки, `Makefile`, `ruff`, `.editorconfig`.

---

## 🚀 Быстрый старт (Docker)

```bash
cp .env.example .env        # подставьте свои ключи
make up                     # docker compose -f infra/docker-compose.yml up -d --build

# Healthcheck всех сервисов
curl http://localhost:8000/health
```

Готово: фронтенд на http://localhost, gateway на http://localhost/api.

### Проверка API без SMS (mock-режим)

```bash
# 1) Запросить код (в логах auth-service появится 6-значный код)
curl -X POST http://localhost:8000/auth/send-code \
  -H "Content-Type: application/json" \
  -d '{"phone": "+79161234567"}'

# 2) Подтвердить код и получить JWT
curl -X POST http://localhost:8000/auth/verify-code \
  -H "Content-Type: application/json" \
  -d '{"phone": "+79161234567", "code": "123456"}'
```

---

## 🧪 Разработка без Docker

```bash
make dev   # показывает команды для 4 терминалов
```

Зависимости для разработки: `pip install -r gateway-api/requirements.txt` и т.д.
Тесты: `make test`, линт: `make lint`.

---

## 📁 Структура

```
smart-messenger-platform/
├── .github/workflows/ci-cd.yml   # CI/CD
├── infra/                        # docker-compose + nginx
├── gateway-api/                  # входная точка, JWT, метрики
├── auth-service/                 # SMS-авторизация
├── messaging-service/            # чаты, WebSocket, Celery worker
├── ml-backend/                   # TextCNN, API /classify
├── frontend/                     # Vue 3 + Vite
├── scripts/deploy.sh             # скрипт деплоя (вызывается из CI)
├── Makefile
└── .env.example
```

---

## 🔌 API

### auth-service
| Метод | Путь           | Описание                                  |
| ----- | -------------- | ----------------------------------------- |
| POST  | `/send-code`   | Отправить SMS-код на номер (202)          |
| POST  | `/verify-code` | Проверить код, выдать JWT                 |
| GET   | `/health`      | Живость сервиса                           |

### messaging-service
| Метод   | Путь            | Описание                               |
| ------- | --------------- | -------------------------------------- |
| WS      | `/ws/{user_id}` | WebSocket: сообщения, typing, прочтения |
| POST    | `/chats`        | Создать чат                            |
| GET     | `/chats`        | Список чатов со счётчиком непрочитанных |
| GET     | `/chats/{id}/messages` | История сообщений                |
| POST    | `/chats/{id}/messages` | Отправить сообщение (текст/файл)  |
| POST    | `/chats/{id}/read`    | Отметить чат прочитанным           |

### ml-backend
| Метод | Путь        | Описание                          |
| ----- | ----------- | --------------------------------- |
| POST  | `/classify` | `{text}` → `{label, confidence}`  |

Все эндпоинты, кроме `/send-code`, `/verify-code`, `/health`, требуют заголовка
`Authorization: Bearer <JWT>`.

---

## 🛡 Безопасность

- Секреты — только в `.env` (в `.gitignore`). В репозитории — `.env.example`.
- JWT подписывается `JWT_SECRET`; перед деплоем замените значение.
- Пароли не храним вовсе — вход только по SMS-коду (одноразовому).
- Клиент не доверяем: сервер валидирует всё, включая размер файлов.
- Подробности: [`SECURITY.md`](SECURITY.md).

---

## 📜 Лицензия

[MIT](LICENSE)
