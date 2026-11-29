import asyncio
import time
import httpx
import websockets
import json

BASE_URL = "http://127.0.0.1:8000"
WS_URL = "ws://127.0.0.1:8000/ws/live"


async def verify_live_backend():
    print("Testing live backend at", BASE_URL)

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=5.0) as client:
        # 1. Root
        r = await client.get("/")
        print("Root response:", r.json())
        assert r.status_code == 200

        # 2. Status
        r = await client.get("/api/v1/system/status")
        print("System status:", r.json())
        assert r.status_code == 200

        # 3. Current detection
        r = await client.get("/api/v1/detection/current")
        print("Current detection:", r.json())
        assert r.status_code == 200

        # 4. Signal info
        r = await client.get("/api/v1/signal/latest")
        print("Latest signal:", r.json())
        assert r.status_code == 200

        # 5. Events
        r = await client.get("/api/v1/events")
        print("Events:", r.json())
        assert r.status_code == 200

        # 6. Detection history
        r = await client.get("/api/v1/detection/history")
        print("Detection history count:", r.json()["total"])
        assert r.status_code == 200

        # 7. Model metrics
        r = await client.get("/api/v1/model/metrics")
        print("Model metrics:", r.json())
        assert r.status_code == 200

        # 8. Device info
        r = await client.get("/api/v1/device/info")
        print("Device info:", r.json())
        assert r.status_code == 200

    # 9. WebSocket Live test
    print("\nConnecting to WebSocket:", WS_URL)
    async with websockets.connect(WS_URL) as ws:
        # Initial message
        msg1 = await ws.recv()
        data1 = json.loads(msg1)
        print("Received WS Initial Handshake:", data1["type"])

        # Wait for live broadcast
        msg2 = await asyncio.wait_for(ws.recv(), timeout=3.0)
        data2 = json.loads(msg2)
        print("Received WS Live Update:", data2["type"], "Occupancy:", data2["data"]["detection"]["occupancy"])

    print("\nAll live verification steps passed successfully!")


if __name__ == "__main__":
    asyncio.run(verify_live_backend())
