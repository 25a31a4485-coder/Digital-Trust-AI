"""Backend training pipeline orchestrator importing all domain training modules."""

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.datasets.registry import inspect_all_datasets
from ml.evaluation.metrics import save_and_sync_reports
from ml.preprocessing.cleaners import compute_hardware_profile
from training.train.train_audio import train_audio_model
from training.train.train_fake_news import train_and_evaluate as train_fake_news
from training.train.train_media import train_media_model, train_video_model
from training.train.train_studentshield import train_and_evaluate as train_studentshield
from training.train.train_url_model import train_and_evaluate as train_url_model


def _find_subdir_pair(base: Path, first: str, second: str) -> Optional[Path]:
    if not base.exists():
        return None
    if (base / first).exists() and (base / second).exists():
        return base
    for child in base.iterdir():
        if child.is_dir() and (child / first).exists() and (child / second).exists():
            return child
    return None


def run_training_pipeline(target: str = "all", sync_db: bool = True) -> Dict[str, Any]:
    """Execute available model training pipelines cleanly without fabricating missing datasets."""
    registry = inspect_all_datasets()
    hw = compute_hardware_profile()
    ds = registry["datasets"]

    existing_report_path = PROJECT_ROOT / "training" / "evaluation_report.json"
    existing_models: Dict[str, Any] = {}
    if existing_report_path.exists():
        existing_models = json.loads(existing_report_path.read_text(encoding="utf-8")).get("models", {})

    models_report: Dict[str, Any] = dict(existing_models)

    if target in {"all", "fake_news"}:
        models_report["fake_news"] = train_fake_news()

    if target in {"all", "scam_links"}:
        models_report["scam_links"] = train_url_model()

    if target in {"all", "studentshield"}:
        models_report["studentshield"] = train_studentshield()

    if target in {"all", "deepfake_audio"}:
        audio_dir = _find_subdir_pair(PROJECT_ROOT / "datasets" / "audio" / "raw", "bonafide", "spoof")
        if audio_dir is not None:
            models_report["deepfake_audio"] = train_audio_model(audio_dir)
        else:
            if target == "deepfake_audio":
                raise FileNotFoundError(ds["deepfake_audio"]["acquisition_instructions"])
            models_report["deepfake_audio"] = {
                "module": "deepfake_audio",
                "status": "awaiting_asvspoof_dataset",
                "dataset_requirement": ds["deepfake_audio"]["name"],
                "note": "Model not trained or unavailable. Please complete model training with ASVspoof 2019/2021.",
            }

    if target in {"all", "deepfake_media"}:
        image_dir = _find_subdir_pair(PROJECT_ROOT / "datasets" / "images" / "raw", "real", "manipulated")
        if image_dir is not None:
            models_report["deepfake_media"] = train_media_model(image_dir)
        else:
            if target == "deepfake_media":
                raise FileNotFoundError(ds["deepfake_image"]["acquisition_instructions"])
            models_report["deepfake_media"] = {
                "module": "deepfake_media",
                "status": "awaiting_ffpp_dfdc_dataset",
                "dataset_requirement": ds["deepfake_image"]["name"],
                "note": "Model not trained or unavailable. Please complete model training with FaceForensics++, Celeb-DF, or DFDC.",
            }

    if target in {"all", "deepfake_video"}:
        video_dir = _find_subdir_pair(PROJECT_ROOT / "datasets" / "videos" / "raw", "real", "manipulated")
        if video_dir is not None:
            models_report["deepfake_video"] = train_video_model(video_dir)
        elif target == "deepfake_video":
            raise FileNotFoundError(ds["deepfake_video"]["acquisition_instructions"])

    summary = save_and_sync_reports(models_report, sync_db=sync_db)
    summary["hardware"] = hw
    summary["free_disk_gb"] = registry["free_disk_gb"]
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Digital Trust AI backend training pipeline")
    parser.add_argument(
        "--target",
        default="all",
        choices=["all", "fake_news", "scam_links", "studentshield", "deepfake_audio", "deepfake_media", "deepfake_video"],
    )
    parser.add_argument("--no-db-sync", action="store_true")
    args = parser.parse_args()
    output = run_training_pipeline(target=args.target, sync_db=not args.no_db_sync)
    print(json.dumps(output, indent=2, ensure_ascii=False))
