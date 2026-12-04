import os
from contextlib import contextmanager
from time import perf_counter

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from redis import Redis
from redis.exceptions import RedisError

from app.queue import clean_name


class RedisQueue:
    key = "lab-queue"

    def __init__(self) -> None:
        self.client = Redis(
            host=os.environ.get("REDIS_HOST", "db"),
            port=int(os.environ.get("REDIS_PORT", "6379")),
            password=os.environ.get("REDIS_PASSWORD") or None,
            decode_responses=True,
            socket_timeout=2,
            socket_connect_timeout=1,
        )
        self.registry = CollectorRegistry()
        labels = ("method", "route", "status")
        self.requests = Counter(
            "http_requests_total", "HTTP requests", labels, registry=self.registry
        )
        self.duration = Histogram(
            "http_request_duration_seconds", "HTTP handling time", labels,
            registry=self.registry,
        )
        self.errors = Counter(
            "http_errors_total", "HTTP errors", labels, registry=self.registry
        )
        self.db_duration = Histogram(
            "queue_db_operation_duration_seconds", "Database operation time",
            ("operation", "result"), registry=self.registry,
        )
        self.depth = Gauge(
            "queue_depth", "Names in the shared queue", registry=self.registry
        )

    def _execute(self, operation, command, *args):
        started = perf_counter()
        result = "ok"
        try:
            return command(self.key, *args)
        except RedisError as error:
            result = "error"
            raise ConnectionError("database unavailable") from error
        finally:
            self.db_duration.labels(operation, result).observe(perf_counter() - started)

    def join(self, name: str) -> int:
        return self._execute("join", self.client.rpush, clean_name(name))

    def take(self) -> str:
        name = self._execute("next", self.client.lpop)
        if name is None:
            raise LookupError("empty")
        return name

    def metrics(self) -> tuple[bytes, str]:
        try:
            depth = self._execute("depth", self.client.llen)
        except ConnectionError:
            depth = float("nan")
        self.depth.set(depth)
        return generate_latest(self.registry), CONTENT_TYPE_LATEST

    @contextmanager
    def observe(self, handler):
        handler.status = None
        started = perf_counter()
        try:
            yield
        finally:
            status = handler.status
            if status is not None:
                method = handler.command if handler.command in {"GET", "POST"} else "other"
                route = handler.path
                if route not in {"/health", "/join", "/next", "/metrics"}:
                    route = "other"
                labels = (method, route, str(status))
                self.requests.labels(*labels).inc()
                self.duration.labels(*labels).observe(perf_counter() - started)
                if status >= 400:
                    self.errors.labels(*labels).inc()
