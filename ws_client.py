import asyncio
import websockets

async def listen():
    uri = "ws://localhost:8080/ws"
    async with websockets.connect(uri) as ws:
        print("Connected. Awaiting events...\n")
        async for msg in ws:
            print("EVENT:", msg)

asyncio.run(listen())
