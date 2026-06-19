import asyncio
import os
import sys

from app.core.state import inventory

# Put this directory on sys.path so the generated pb2 imports work.
_GRPC_DIR = os.path.dirname(os.path.abspath(__file__))
if _GRPC_DIR not in sys.path:
    sys.path.insert(0, _GRPC_DIR)


async def serve() -> None:
    import grpc
    import inventory_pb2
    import inventory_pb2_grpc

    class InventoryServicer(inventory_pb2_grpc.InventoryServiceServicer):
        async def ListItems(self, request, context):
            items = await inventory.list_items()
            pb_items = [inventory_pb2.Item(name=i["name"], stock=i["stock"]) for i in items]
            return inventory_pb2.ItemList(items=pb_items)

        async def GetItem(self, request, context):
            item = await inventory.get_item(request.name)
            if item is None:
                return inventory_pb2.ItemReply(name=request.name, stock=0, found=False)
            return inventory_pb2.ItemReply(name=item["name"], stock=item["stock"], found=True)

        async def Purchase(self, request, context):
            result = await inventory.purchase(
                request.item, request.quantity, request.client_id, origin="grpc"
            )
            return inventory_pb2.PurchaseReply(
                success=result["success"],
                message=result["message"],
                remaining=result["remaining"],
            )

        async def Cancel(self, request, context):
            result = await inventory.cancel(
                request.item, request.quantity, request.client_id, origin="grpc"
            )
            return inventory_pb2.PurchaseReply(
                success=result["success"],
                message=result["message"],
                remaining=result["remaining"],
            )

    server = grpc.aio.server()
    inventory_pb2_grpc.add_InventoryServiceServicer_to_server(InventoryServicer(), server)
    server.add_insecure_port("[::]:50051")
    await server.start()
    try:
        await server.wait_for_termination()
    except asyncio.CancelledError:
        await server.stop(grace=0)
        raise
