import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from strawberry.fastapi import GraphQLRouter

from app.core.state import inventory
from app.graphql.schema import schema
from app.rest.router import router as rest_router
from app.websocket.manager import manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    inventory.set_broadcast_callback(manager.broadcast)

    grpc_task = None
    if not os.getenv("SKIP_GRPC"):
        from app.grpc.server import serve as grpc_serve
        grpc_task = asyncio.create_task(grpc_serve())

    yield

    if grpc_task is not None:
        grpc_task.cancel()
        try:
            await grpc_task
        except (asyncio.CancelledError, Exception):
            pass


app = FastAPI(title="Multi-protocol app", lifespan=lifespan)

app.include_router(rest_router)

graphql_app = GraphQLRouter(schema)
app.include_router(graphql_app, prefix="/graphql")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
