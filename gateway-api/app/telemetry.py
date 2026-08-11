"""Метрики Prometheus для gateway-api."""

from __future__ import annotations

import time

from prometheus_client import Counter, Histogram
from starlette.middleware.base import BaseHTTPMiddleware

REQUEST_COUNT = Counter(
    "gateway_http_requests_total",
    "Всего HTTP-запросов",
    ["method", "path", "status"],
)

REQUEST_DURATION = Histogram(
    "gateway_http_request_duration_seconds",
    "Длительность HTTP-запросов",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)


class MetricsMiddleware(BaseHTTPMiddleware):
    """Считает запросы и длительность по method/path/status."""

    async def dispatch(self, request, call_next):
        method = request.method
        path = request.url.path
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            REQUEST_COUNT.labels(method=method, path=path, status=500).inc()
            REQUEST_DURATION.labels(method=method, path=path).observe(
                time.perf_counter() - start
            )
            raise
        REQUEST_COUNT.labels(method=method, path=path, status=response.status_code).inc()
        REQUEST_DURATION.labels(method=method, path=path).observe(
            time.perf_counter() - start
        )
        return response
