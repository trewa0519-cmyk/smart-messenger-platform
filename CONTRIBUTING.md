# Вклад в проект

Спасибо, что хотите помочь! Проект построен как набор микро-сервисов, и это
накладывает несколько простых правил.

## Как начать

1. **Fork** репозитория и клонируйте его:
   ```bash
   git clone https://github.com/ВАШ_ЛОГИН/smart-messenger-platform.git
   cd smart-messenger-platform
   ```
2. Установите инструменты: Python 3.11+, Docker, pre-commit.
3. Подготовьте окружение:
   ```bash
   cp .env.example .env
   pip install pre-commit ruff pytest
   pre-commit install
   make up        # или docker compose -f infra/docker-compose.yml up -d
   ```

## Ветки и коммиты

- Рабочая ветка — `main`. Новую фичу делайте в ветке `feature/имя`.
- Сообщения коммитов — на русском или английском, по Conventional Commits:
  `feat(auth): добавить сброс кода по SMS`, `fix(messaging): очередь доставки`.

## Стандарты кода

- Python 3.11+, типизация обязательна для публичных функций.
- Стиль: **ruff** (`make lint`, `make format`).
- Тесты: pytest. Новый код = новые тесты рядом (`tests/` внутри сервиса).
- Не добавляйте тяжёлые ML-модели в репозиторий — только код и датасеты в `data/`.

## Проверка перед PR

```bash
make lint
make test
```

## PR

- Опишите, что и зачем меняете.
- Приложите скриншоты/логи, если меняется поведение API.
- Убедитесь, что CI (lint + tests) зелёный.

Вопросы — в Issues или Discussions.
