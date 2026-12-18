import fakeredis
from fastapi.testclient import TestClient

from app.main import create_app


def client():
    return TestClient(create_app(fakeredis.FakeRedis(decode_responses=True)))


def test_health_and_ready():
    with client() as c:
        assert c.get("/healthz").json() == {"status": "ok"}
        assert c.get("/readyz").status_code == 200


def test_create_and_get_order():
    with client() as c:
        r = c.post("/api/orders", json={"customer": "ada", "items": [{"sku": "kube-mug", "qty": 2, "price": 12.5}]})
        assert r.status_code == 202
        body = r.json()
        assert body["status"] == "queued" and body["total"] == 25.0
        assert c.get(f"/api/orders/{body['id']}").json()["customer"] == "ada"
        listing = c.get("/api/orders").json()
        assert listing["queue_depth"] == 1 and listing["orders"][0]["id"] == body["id"]


def test_validation_rejects_bad_orders():
    with client() as c:
        assert c.post("/api/orders", json={"customer": "", "items": []}).status_code == 422
        assert c.post("/api/orders", json={"customer": "x", "items": [{"sku": "a", "qty": 0, "price": 1}]}).status_code == 422


def test_unknown_order_404_and_metrics():
    with client() as c:
        assert c.get("/api/orders/nope").status_code == 404
        m = c.get("/metrics").text
        assert "http_requests_total" in m and "orders_created_total" in m
