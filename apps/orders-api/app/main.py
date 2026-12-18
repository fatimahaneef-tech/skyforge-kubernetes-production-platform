"""Skyforge orders-api: accepts orders, queues them in Redis, exposes Prometheus metrics."""
from __future__ import annotations

import json
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager

import redis
from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE_KEY = os.getenv("ORDERS_QUEUE", "orders:queue")
RECENT_KEY = "orders:recent"
SERVICE_VERSION = os.getenv("SERVICE_VERSION", "dev")

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format='{"ts":"%(asctime)s","level":"%(levelname)s","msg":"%(message)s"}')
log = logging.getLogger("orders-api")

REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "route", "status"])
LATENCY = Histogram("http_request_duration_seconds", "HTTP request latency", ["method", "route"],
                    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5))
ORDERS_CREATED = Counter("orders_created_total", "Orders accepted and queued")
ORDER_VALUE = Histogram("order_value_usd", "Order value in USD", buckets=(10, 25, 50, 100, 250, 500, 1000))


class Item(BaseModel):
    sku: str = Field(min_length=1, max_length=40)
    qty: int = Field(ge=1, le=100)
    price: float = Field(ge=0, le=10_000)


class OrderIn(BaseModel):
    customer: str = Field(min_length=1, max_length=80)
    items: list[Item] = Field(min_length=1, max_length=50)


def create_app(client: redis.Redis | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.redis = client or redis.Redis.from_url(REDIS_URL, decode_responses=True,
                                                         socket_timeout=2, socket_connect_timeout=2)
        log.info("orders-api %s started", SERVICE_VERSION)
        yield

    app = FastAPI(title="Skyforge orders-api", version=SERVICE_VERSION, lifespan=lifespan)

    @app.middleware("http")
    async def metrics_middleware(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        route = request.scope.get("route")
        path = route.path if route else "unmatched"
        LATENCY.labels(request.method, path).observe(time.perf_counter() - start)
        REQUESTS.labels(request.method, path, str(response.status_code)).inc()
        return response

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    @app.get("/readyz")
    def readyz():
        try:
            app.state.redis.ping()
        except redis.RedisError as exc:  # not ready until Redis answers
            raise HTTPException(status_code=503, detail=f"redis unavailable: {exc}") from exc
        return {"status": "ready"}

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.post("/api/orders", status_code=202)
    def create_order(order: OrderIn):
        order_id = uuid.uuid4().hex[:12]
        total = round(sum(i.qty * i.price for i in order.items), 2)
        record = {"id": order_id, "customer": order.customer, "items": [i.model_dump() for i in order.items],
                  "total": total, "status": "queued", "created_at": time.time()}
        r = app.state.redis
        pipe = r.pipeline()
        pipe.set(f"order:{order_id}", json.dumps(record), ex=7 * 24 * 3600)
        pipe.lpush(QUEUE_KEY, order_id)
        pipe.lpush(RECENT_KEY, order_id)
        pipe.ltrim(RECENT_KEY, 0, 49)
        pipe.execute()
        ORDERS_CREATED.inc()
        ORDER_VALUE.observe(total)
        log.info("order %s queued total=%s", order_id, total)
        return record

    @app.get("/api/orders/{order_id}")
    def get_order(order_id: str):
        raw = app.state.redis.get(f"order:{order_id}")
        if raw is None:
            raise HTTPException(status_code=404, detail="order not found")
        return json.loads(raw)

    @app.get("/api/orders")
    def recent_orders(limit: int = 10):
        r = app.state.redis
        ids = r.lrange(RECENT_KEY, 0, max(0, min(limit, 50) - 1))
        orders = [json.loads(x) for x in (r.mget([f"order:{i}" for i in ids]) if ids else []) if x]
        return {"orders": orders, "queue_depth": r.llen(QUEUE_KEY), "version": SERVICE_VERSION}

    return app


app = create_app()
