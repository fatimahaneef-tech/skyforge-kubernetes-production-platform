"""Skyforge order-worker: drains the Redis order queue. Scaled by KEDA on queue length."""
from __future__ import annotations

import json
import logging
import os
import signal
import time

import redis
from prometheus_client import Counter, Gauge, Histogram, start_http_server

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE_KEY = os.getenv("ORDERS_QUEUE", "orders:queue")
PROCESSING_MS = int(os.getenv("PROCESSING_MS", "150"))
METRICS_PORT = int(os.getenv("METRICS_PORT", "9100"))

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format='{"ts":"%(asctime)s","level":"%(levelname)s","msg":"%(message)s"}')
log = logging.getLogger("order-worker")

PROCESSED = Counter("orders_processed_total", "Orders processed", ["result"])
DURATION = Histogram("order_processing_seconds", "Time to process one order")
QUEUE_DEPTH = Gauge("orders_queue_depth", "Orders waiting in the queue")


class Worker:
    def __init__(self, client: redis.Redis):
        self.r = client
        self.running = True

    def stop(self, *_):
        log.info("shutdown requested: finishing current order")
        self.running = False

    def process_one(self, timeout: int = 5) -> bool:
        item = self.r.brpop(QUEUE_KEY, timeout=timeout)
        QUEUE_DEPTH.set(self.r.llen(QUEUE_KEY))
        if item is None:
            return False
        order_id = item[1]
        key = f"order:{order_id}"
        with DURATION.time():
            raw = self.r.get(key)
            if raw is None:
                PROCESSED.labels("missing").inc()
                return True
            order = json.loads(raw)
            time.sleep(PROCESSING_MS / 1000)  # stands in for payment + inventory calls
            order.update(status="fulfilled", processed_at=time.time(), worker=os.getenv("HOSTNAME", "local"))
            self.r.set(key, json.dumps(order), keepttl=True)
        PROCESSED.labels("fulfilled").inc()
        log.info("order %s fulfilled", order_id)
        return True

    def run(self):
        while self.running:
            try:
                self.process_one()
            except redis.RedisError as exc:
                log.warning("redis error: %s; retrying", exc)
                time.sleep(2)


def main():
    start_http_server(METRICS_PORT)
    worker = Worker(redis.Redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=10))
    signal.signal(signal.SIGTERM, worker.stop)
    signal.signal(signal.SIGINT, worker.stop)
    log.info("order-worker started, queue=%s", QUEUE_KEY)
    worker.run()
    log.info("order-worker stopped cleanly")


if __name__ == "__main__":
    main()
