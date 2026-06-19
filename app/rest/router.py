from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.state import inventory

router = APIRouter()


class PurchaseRequest(BaseModel):
    item: str
    quantity: int
    clientId: str


class CancelRequest(BaseModel):
    item: str
    quantity: int
    clientId: str


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/items")
async def list_items():
    return await inventory.list_items()


@router.get("/items/{name}")
async def get_item(name: str):
    item = await inventory.get_item(name)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Item '{name}' not found")
    return item


@router.post("/purchase")
async def purchase(req: PurchaseRequest):
    result = await inventory.purchase(req.item, req.quantity, req.clientId, origin="rest")
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.post("/cancel")
async def cancel(req: CancelRequest):
    result = await inventory.cancel(req.item, req.quantity, req.clientId, origin="rest")
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result
