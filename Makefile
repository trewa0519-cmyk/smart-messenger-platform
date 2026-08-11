# ============================================================
#  Smart Messenger Platform — команды разработки
# ============================================================

COMPOSE := docker compose -f infra/docker-compose.yml

.PHONY: help up down build logs ps test lint format clean dev

help: ## Показать все команды
	@echo "Доступные команды:"
	@echo "  make up        — поднять все сервисы (docker compose up -d)"
	@echo "  make down      — остановить и удалить контейнеры"
	@echo "  make build     — пересобрать образы"
	@echo "  make logs      — смотреть логи всех сервисов"
	@echo "  make ps        — статус контейнеров"
	@echo "  make test      — запустить pytest по всем сервисам"
	@echo "  make lint      — проверить стиль кода (ruff)"
	@echo "  make format    — автоформатирование кода (ruff)"
	@echo "  make clean     — очистить кеши Python и контейнеры"
	@echo "  make dev       — подсказка по локальному запуску"

up: ## Поднять инфраструктуру + сервисы
	$(COMPOSE) up -d --build

down: ## Остановить всё
	$(COMPOSE) down

build: ## Пересобрать образы
	$(COMPOSE) build

logs: ## Логи всех контейнеров
	$(COMPOSE) logs -f

ps: ## Статус контейнеров
	$(COMPOSE) ps

test: ## Юнит-тесты (по каждому сервису, т.к. у всех пакет `app`)
	@for dir in gateway-api auth-service messaging-service; do \
		echo "=== $$dir ==="; \
		cd $$dir && python -m pytest tests && cd ..; \
	done

lint: ## Проверка стиля
	ruff check .
	ruff format --check .

format: ## Авто-форматирование
	ruff format .
	ruff check --fix .

clean: ## Уборка
	$(COMPOSE) down -v
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .ruff_cache

dev: ## Локальный запуск без Docker (по одному сервису на терминал)
	@echo "1) Терминал 1:  cd auth-service       && uvicorn app.main:app --reload --port 8001"
	@echo "2) Терминал 2:  cd messaging-service && uvicorn app.main:app --reload --port 8002"
	@echo "3) Терминал 3:  cd ml-backend        && uvicorn src.api:app   --reload --port 8003"
	@echo "4) Терминал 4:  cd gateway-api       && uvicorn app.main:app --reload --port 8000"
	@echo "Не забудьте поднять postgres и redis: $(COMPOSE) up -d postgres redis"
