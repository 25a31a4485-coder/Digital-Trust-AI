"""Model artifact and evaluation report verification tests."""

import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def test_evaluation_report_and_artifacts():
    report_path = PROJECT_ROOT / "training" / "evaluation_report.json"
    assert report_path.exists(), "Run training/evaluate/evaluate_all.py before running model tests."
    data = json.loads(report_path.read_text(encoding="utf-8"))
    assert data["available"] is True
    for key in ["fake_news", "scam_links", "studentshield"]:
        mod = data["models"][key]
        assert mod["metrics"]["accuracy"] >= 0.5
        artifact = PROJECT_ROOT / mod["artifact_path"]
        assert artifact.exists(), f"Missing artifact: {artifact}"
