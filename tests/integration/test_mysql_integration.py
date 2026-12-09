"""Optional live MySQL integration test (skips cleanly with explanation if MySQL credentials are not yet configured)."""

from pathlib import Path
import sys

from fastapi.testclient import TestClient
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.database import db
from backend.main import app


def test_live_mysql_integration():
    health = db.check_health()
    if not health.get("connected") or not health.get("schema_ready"):
        pytest.skip(f"Live MySQL integration skipped: {health.get('error') or health.get('setup_instructions')}")

    client = TestClient(app)
    r = client.get("/api/database/health")
    assert r.status_code == 200
    assert r.json()["schema_ready"] is True

    r_stats = client.get("/api/dashboard/statistics")
    assert r_stats.status_code == 200
    assert "total_scans" in r_stats.json()
