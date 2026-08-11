@echo off
REM ============================================================
REM  Smart Messenger Platform — локальный запуск (без Docker)
REM  Требует: запущенные PostgreSQL (5432) и Redis (6379),
REM  venv с зависимостями и установленный Node.js.
REM ============================================================
setlocal
set "VENV=C:\Users\stimu\BloxBot\.tools\venv\Scripts"
set "APP=C:\Users\stimu\BloxBot\smart-messenger-platform"
set "JWT=dev-only-insecure-secret-do-not-use-in-production"

echo [1/4] auth-service      -> http://localhost:8001
start "smp-auth" /min cmd /c "cd /d "%APP%\auth-service" && "%VENV%\uvicorn.exe" app.main:app --host 0.0.0.0 --port 8001"

echo [2/4] messaging-service -> http://localhost:8002
start "smp-messaging" /min cmd /c "cd /d "%APP%\messaging-service" && "%VENV%\uvicorn.exe" app.main:app --host 0.0.0.0 --port 8002"

echo [3/4] messaging-worker (celery)
start "smp-worker" /min cmd /c "cd /d "%APP%\messaging-service" && "%VENV%\celery.exe" -A app.celery_app:celery_app worker --loglevel=info --concurrency=4"

echo [4/4] gateway-api       -> http://localhost:8000
start "smp-gateway" /min cmd /c "cd /d "%APP%\gateway-api" && set "JWT_SECRET=%JWT%" && set "JWT_ALGORITHM=HS256" && "%VENV%\uvicorn.exe" app.main:app --host 0.0.0.0 --port 8000"

echo.
echo Frontend (vite)         -> http://localhost:5173
start "smp-frontend" /min cmd /c "cd /d "%APP%\frontend" && npm install && npm run dev -- --host 0.0.0.0"

echo.
echo Запущено. Проверка: curl http://localhost:8000/health
endlocal
