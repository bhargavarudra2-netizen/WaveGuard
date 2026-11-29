import json


def test_websocket_live_stream(client):
    with client.websocket_connect("/ws/live") as websocket:
        # Check initial state payload
        raw_msg = websocket.receive_text()
        data = json.loads(raw_msg)
        assert data["type"] == "initial_state"
        assert "data" in data
        assert "system" in data["data"]
        assert "detection" in data["data"]
        assert "signal" in data["data"]

        # Send ping, check pong
        websocket.send_text("ping")
        pong_msg = websocket.receive_text()
        pong_data = json.loads(pong_msg)
        assert pong_data["type"] == "pong"
