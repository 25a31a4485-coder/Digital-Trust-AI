"""Standalone MySQL diagnostic & connection test script (never prints passwords)."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import get_settings
from backend.database import db


def main() -> int:
    settings = get_settings()
    diag = settings.mysql_config_diagnostics()
    print("=== MySQL Configuration Diagnostics ===")
    for k, v in diag.items():
        print(f"  {k}: {v}")

    health = db.check_health()
    print("\n=== MySQL Health Check ===")
    for k, v in health.items():
        print(f"  {k}: {v}")
    return 0 if health.get("connected") and health.get("schema_ready") else 1


if __name__ == "__main__":
    raise SystemExit(main())
