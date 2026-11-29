def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "version" in data
    assert data["api_prefix"] == "/api/v1"


def test_system_status(client):
    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    data = response.json()
    assert "backend_status" in data
    assert "device_connection_status" in data
    assert "data_source" in data
    assert "detection_engine_status" in data
    assert "uptime_seconds" in data
    assert data["data_source"] == "simulated"


def test_system_start_stop_controls(client):
    # Test stop
    stop_res = client.post("/api/v1/system/stop")
    assert stop_res.status_code == 200
    stop_data = stop_res.json()
    assert stop_data["status"] == "success"
    assert stop_data["engine_running"] is False

    # Check status reflects stopped
    status_res = client.get("/api/v1/system/status")
    assert status_res.json()["detection_engine_status"] == "stopped"

    # Test start
    start_res = client.post("/api/v1/system/start")
    assert start_res.status_code == 200
    start_data = start_res.json()
    assert start_data["status"] == "success"
    assert start_data["engine_running"] is True


def test_current_detection(client):
    response = client.get("/api/v1/detection/current")
    assert response.status_code == 200
    data = response.json()
    assert "occupancy" in data
    assert data["occupancy"] in ["occupied", "empty", "uncertain"]
    assert "motion" in data
    assert data["motion"] in ["active", "inactive"]
    assert "timestamp" in data
    assert data["is_simulated"] is True


def test_detection_history(client):
    response = client.get("/api/v1/detection/history?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert "records" in data
    assert "total" in data
    assert isinstance(data["records"], list)


def test_signal_latest(client):
    response = client.get("/api/v1/signal/latest")
    assert response.status_code == 200
    data = response.json()
    assert "rssi" in data
    assert "packet_rate_hz" in data
    assert "csi_features" in data
    assert "timestamp" in data
    assert data["data_source"] == "simulated"
    assert data["is_simulated"] is True


def test_events_endpoint(client):
    response = client.get("/api/v1/events?limit=20")
    assert response.status_code == 200
    data = response.json()
    assert "events" in data
    assert "total" in data
    assert isinstance(data["events"], list)
    # Check that events have required fields
    for ev in data["events"]:
        assert "event_type" in ev
        assert "description" in ev
        assert "timestamp" in ev


def test_model_metrics_no_manufactured_data(client):
    response = client.get("/api/v1/model/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["evaluation_data_available"] is False
    assert data["metrics"] is None
    assert "note" in data
    # Verify no fake accuracy or f1 scores are presented
    assert "accuracy" not in data


def test_device_info(client):
    response = client.get("/api/v1/device/info")
    assert response.status_code == 200
    data = response.json()
    assert "device_id" in data
    assert "name" in data
    assert "connection_status" in data
    assert "data_source" in data
    assert data["data_source"] == "simulated"


def test_set_simulation_scenario(client):
    response = client.post("/api/v1/system/simulation/scenario?mode=movement")
    assert response.status_code == 200
    assert response.json()["status"] == "success"

    # Invalid mode test (FastAPI Enum validation returns 422)
    bad_res = client.post("/api/v1/system/simulation/scenario?mode=invalid_mode")
    assert bad_res.status_code == 422
