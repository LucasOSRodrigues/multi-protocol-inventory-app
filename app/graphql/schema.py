from typing import List
import strawberry

from app.core.state import inventory


@strawberry.type
class Item:
    name: str
    stock: int


@strawberry.type
class OperationResult:
    success: bool
    message: str
    remaining: int


@strawberry.type
class Query:
    @strawberry.field
    async def items(self) -> List[Item]:
        rows = await inventory.list_items()
        return [Item(name=r["name"], stock=r["stock"]) for r in rows]

    @strawberry.field
    async def item(self, name: str) -> Item:
        row = await inventory.get_item(name)
        if row is None:
            raise ValueError(f"Item '{name}' not found")
        return Item(name=row["name"], stock=row["stock"])


@strawberry.type
class Mutation:
    @strawberry.mutation
    async def purchase(self, item: str, quantity: int, client_id: str) -> OperationResult:
        result = await inventory.purchase(item, quantity, client_id, origin="graphql")
        return OperationResult(**result)

    @strawberry.mutation
    async def cancel(self, item: str, quantity: int, client_id: str) -> OperationResult:
        result = await inventory.cancel(item, quantity, client_id, origin="graphql")
        return OperationResult(**result)


schema = strawberry.Schema(query=Query, mutation=Mutation)
