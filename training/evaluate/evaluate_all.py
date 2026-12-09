"""Run all available training pipelines and compile genuine evaluation_report.json."""

from datetime import datetime, timezone
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from training.train.train_fake_news import train_and_evaluate as train_fake_news
from training.train.train_studentshield import train_and_evaluate as train_studentshield
from training.train.train_url_model import train_and_evaluate as train_urls


def run_all():
    models_report = {}
    models_report["fake_news"] = train_fake_news()
    models_report["scam_links"] = train_urls()
    models_report["studentshield"] = train_studentshield()

    audio_artifact = PROJECT_ROOT / "backend" / "models" / "artifacts" / "deepfake_audio_model.joblib"
    media_artifact = PROJECT_ROOT / "backend" / "models" / "artifacts" / "deepfake_media_model.joblib"

    models_report["deepfake_audio"] = {
        "module": "deepfake_audio",
        "status": "trained" if audio_artifact.exists() else "awaiting_asvspoof_dataset",
        "dataset_requirement": "ASVspoof 2019/2021 (see datasets/audio/README.md)",
        "note": "Acoustic MFCC/spectral extraction is live; classification remains Inconclusive until ASVspoof dataset is downloaded and train_audio.py is run.",
    }
    models_report["deepfake_media"] = {
        "module": "deepfake_media",
        "status": "trained" if media_artifact.exists() else "awaiting_ffpp_dfdc_dataset",
        "dataset_requirement": "FaceForensics++ or DFDC (see datasets/images/README.md)",
        "note": "OpenCV face/FFT/temporal extraction is live; classification remains Inconclusive until FF++/DFDC dataset is downloaded and train_media.py is run.",
    }

    summary = {
        "available": True,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "models": models_report,
    }
    out_file = PROJECT_ROOT / "training" / "evaluation_report.json"
    out_file.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved combined evaluation report to {out_file}")


if __name__ == "__main__":
    run_all()
