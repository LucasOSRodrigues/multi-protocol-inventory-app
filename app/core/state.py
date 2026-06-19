import asyncio
from typing import Optional, Callable, Awaitable

LOW_STOCK_THRESHOLD = 2

_initial_inventory: dict[str, int] = {
    "chair": 5,
    "table": 3,
    "monitor": 2,
}


class InventoryState:
    def __init__(self) -> None:
        self._stock: dict[str, int] = dict(_initial_inventory)
        self._lock = asyncio.Lock()
        self._broadcast: Optional[Callable[[dict], Awaitable[None]]] = None

    def set_broadcast_callback(self, cb: Callable[[dict], Awaitable[None]]) -> None:
        self._broadcast = cb

    async def _notify(self, event: dict) -> None:
        if self._broadcast:
            await self._broadcast(event)

    async def list_items(self) -> list[dict]:
        async with self._lock:
            return [{"name": k, "stock": v} for k, v in self._stock.items()]

    async def get_item(self, name: str) -> Optional[dict]:
        async with self._lock:
            if name not in self._stock:
                return None
            return {"name": name, "stock": self._stock[name]}

    async def purchase(self, item: str, quantity: int, client_id: str, origin: str = "rest") -> dict:
        async with self._lock:
            if item not in self._stock:
                return {"success": False, "message": f"Item '{item}' not found", "remaining": 0}
            if self._stock[item] < quantity:
                return {"success": False, "message": "Insufficient stock", "remaining": self._stock[item]}
            self._stock[item] -= quantity
            remaining = self._stock[item]

        event: dict = {
            "event": "stock_update",
            "item": item,
            "stock": remaining,
            "origin": origin,
            "action": "purchase",
            "client_id": client_id,
        }
        if remaining == 0:
            event["alert"] = "out_of_stock"
        elif remaining <= LOW_STOCK_THRESHOLD:
            event["alert"] = "low_stock"

        await self._notify(event)
        return {"success": True, "message": "Purchase successful", "remaining": remaining}

    async def cancel(self, item: str, quantity: int, client_id: str, origin: str = "rest") -> dict:
        async with self._lock:
            if item not in self._stock:
                return {"success": False, "message": f"Item '{item}' not found", "remaining": 0}
            self._stock[item] += quantity
            remaining = self._stock[item]

        event: dict = {
            "event": "stock_update",
            "item": item,
            "stock": remaining,
            "origin": origin,
            "action": "cancel",
            "client_id": client_id,
        }
        await self._notify(event)
        return {"success": True, "message": "Cancellation successful", "remaining": remaining}

    def reset(self) -> None:
        self._stock = dict(_initial_inventory)


inventory = InventoryState()
