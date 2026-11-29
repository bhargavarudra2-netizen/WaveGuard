import pytest
import sys
from pathlib import Path
from starlette.testclient import TestClient

# Ensure root directory and backend directory are in sys.path
BASE_DIR = Path(__file__).resolve().parents[2]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.app.main import create_app
from backend.app.core.config import settings
from backend.app.services.storage import StorageService


@pytest.fixture(scope="session")
def test_db_path(tmp_path_factory):
    temp_dir = tmp_path_factory.mktemp("test_db")
    return temp_dir / "test_waveguard.db"


@pytest.fixture
def client(test_db_path, monkeypatch):
    monkeypatch.setattr(settings, "DATABASE_PATH", test_db_path)
    test_app = create_app()
    with TestClient(test_app) as test_client:
        yield test_client
