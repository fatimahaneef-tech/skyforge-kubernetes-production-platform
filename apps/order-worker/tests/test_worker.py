import json

import fakeredis

from worker.main import QUEUE_KEY, Worker


def test_worker_fulfils_queued_order(monkeypatch):
    monkeypatch.setattr("worker.main.PROCESSING_MS", 0)
    r = fakeredis.FakeRedis(decode_responses=True)
    r.set("order:abc", json.dumps({"id": "abc", "status": "queued"}))
    r.lpush(QUEUE_KEY, "abc")
    w = Worker(r)
    assert w.process_one(timeout=1) is True
    assert json.loads(r.get("order:abc"))["status"] == "fulfilled"
    assert r.llen(QUEUE_KEY) == 0


def test_worker_idle_and_stop():
    w = Worker(fakeredis.FakeRedis(decode_responses=True))
    assert w.process_one(timeout=1) is False
    w.stop()
    assert w.running is False
