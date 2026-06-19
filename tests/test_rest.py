import asyncio

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

BASE = "http://test"


@pytest.fixture
def client():
    return AsyncClient(transport=ASGITransport(app=app), base_url=BASE)


@pytest.mark.asyncio
async def test_health(client):
    async with client as c:
        r = await c.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_list_items(client):
    async with client as c:
        r = await c.get("/items")
    assert r.status_code == 200
    stock = {i["name"]: i["stock"] for i in r.json()}
    assert stock == {"chair": 5, "table": 3, "monitor": 2}


@pytest.mark.asyncio
async def test_get_item(client):
    async with client as c:
        r = await c.get("/items/chair")
    assert r.status_code == 200
    assert r.json() == {"name": "chair", "stock": 5}


@pytest.mark.asyncio
async def test_get_item_not_found(client):
    async with client as c:
        r = await c.get("/items/nonexistent")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_purchase_success(client):
    async with client as c:
        r = await c.post("/purchase", json={"item": "chair", "quantity": 2, "clientId": "cli-01"})
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["remaining"] == 3


@pytest.mark.asyncio
async def test_purchase_insufficient_stock(client):
    async with client as c:
        r = await c.post("/purchase", json={"item": "monitor", "quantity": 99, "clientId": "cli-01"})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_purchase_item_not_found(client):
    async with client as c:
        r = await c.post("/purchase", json={"item": "caderno", "quantity": 1, "clientId": "cli-01"})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_cancel_restores_stock(client):
    async with client as c:
        await c.post("/purchase", json={"item": "table", "quantity": 1, "clientId": "cli-01"})
        r = await c.post("/cancel", json={"item": "table", "quantity": 1, "clientId": "cli-01"})
    assert r.status_code == 200
    assert r.json()["remaining"] == 3


@pytest.mark.asyncio
async def test_concurrent_purchase_last_item(client):
    """Only one of two concurrent requests for the last unit must succeed."""
    async with client as c:
        # Leave exactly 1 monitor
        await c.post("/purchase", json={"item": "monitor", "quantity": 1, "clientId": "setup"})

        results = await asyncio.gather(
            c.post("/purchase", json={"item": "monitor", "quantity": 1, "clientId": "A"}),
            c.post("/purchase", json={"item": "monitor", "quantity": 1, "clientId": "B"}),
        )

    successes = sum(1 for r in results if r.status_code == 200 and r.json().get("success"))
    assert successes == 1, "Exactly one concurrent purchase should succeed"
