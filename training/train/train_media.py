"""FaceForensics++ / Celeb-DF / DFDC Deepfake Image & Video Training Pipelines."""

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, Optional

import cv2
import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.modules.deepfake_media.service import _extract_frame_forensics, analyze_video_file


def _evaluate_media_split(X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_val, y_train_val, test_size=0.25, random_state=42, stratify=y_train_val
    )

    candidates = {
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=42, class_weight="balanced"),
        "gradient_boosting": GradientBoostingClassifier(n_estimators=150, random_state=42),
    }

    best_name = ""
    best_model: Any = None
    best_val_f1 = -1.0
    for name, clf in candidates.items():
        clf.fit(X_train, y_train)
        val_preds = clf.predict(X_val)
        val_f1 = float(f1_score(y_val, val_preds, zero_division=0))
        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            best_name = name
            best_model = clf

    probs = best_model.predict_proba(X_test)[:, 1]
    preds = best_model.predict(X_test)
    auc = float(roc_auc_score(y_test, probs)) if len(set(y_test)) > 1 else 0.0
    return {
        "best_name": best_name,
        "best_model": best_model,
        "train_samples": int(len(X_train)),
        "validation_samples": int(len(X_val)),
        "test_samples": int(len(X_test)),
        "metrics": {
            "model_architecture": best_name,
            "validation_f1": round(best_val_f1, 4),
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_test, preds, zero_division=0)), 4),
            "roc_auc": round(auc, 4),
            "confusion_matrix": confusion_matrix(y_test, preds).tolist(),
        },
    }


def train_media_model(images_dir: Path, output_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Train Deepfake Image classifier on real/ and manipulated/ face image folders."""
    real_dir = images_dir / "real"
    fake_dir = images_dir / "manipulated"
    if not real_dir.exists() or not fake_dir.exists():
        raise FileNotFoundError(
            f"Expected 'real/' and 'manipulated/' folders under {images_dir}. "
            "See datasets/images/README.md for FaceForensics++ and DFDC acquisition steps."
        )

    X_list, y_list = [], []
    for label, folder in [(0, real_dir), (1, fake_dir)]:
        for img_p in sorted(
            list(folder.glob("*.jpg")) + list(folder.glob("*.png")) + list(folder.glob("*.jpeg")) + list(folder.glob("*.webp"))
        ):
            img = cv2.imread(str(img_p))
            if img is None:
                continue
            m = _extract_frame_forensics(img)
            X_list.append([
                m["laplacian_variance"],
                m["fft_high_freq_ratio"],
                m["channel_corr_bg"],
                m["channel_corr_gr"],
                m["face_sharpness_ratio"],
                float(m["faces_detected"]),
            ])
            y_list.append(label)

    if len(X_list) < 20:
        raise ValueError("Insufficient image samples (<20) found for training.")

    X = np.array(X_list, dtype=np.float64)
    y = np.array(y_list, dtype=int)
    evaluated = _evaluate_media_split(X, y)

    artifacts_dir = output_dir or (PROJECT_ROOT / "backend" / "models" / "artifacts")
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifacts_dir / "deepfake_media_model.joblib"
    version = f"media-image-{evaluated['best_name']}-1.0"
    joblib.dump({"model": evaluated["best_model"], "version": version}, artifact_path)

    report = {
        "module": "deepfake_media",
        "status": "trained_and_evaluated",
        "dataset_source": str(images_dir.name),
        "train_samples": evaluated["train_samples"],
        "validation_samples": evaluated["validation_samples"],
        "test_samples": evaluated["test_samples"],
        "metrics": evaluated["metrics"],
        "artifact_path": artifact_path.relative_to(PROJECT_ROOT).as_posix() if artifact_path.is_relative_to(PROJECT_ROOT) else str(artifact_path),
    }
    print(json.dumps(report, indent=2))
    return report


def train_video_model(videos_dir: Path, output_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Train Deepfake Video classifier using sampled frame forensics + temporal consistency."""
    real_dir = videos_dir / "real"
    fake_dir = videos_dir / "manipulated"
    if not real_dir.exists() or not fake_dir.exists():
        raise FileNotFoundError(
            f"Expected 'real/' and 'manipulated/' folders under {videos_dir}. "
            "See datasets/videos/README.md for FaceForensics++/Celeb-DF/DFDC acquisition steps."
        )

    X_list, y_list = [], []
    for label, folder in [(0, real_dir), (1, fake_dir)]:
        for vid_p in sorted(
            list(folder.glob("*.mp4")) + list(folder.glob("*.avi")) + list(folder.glob("*.mov")) + list(folder.glob("*.mkv"))
        ):
            try:
                res = analyze_video_file(vid_p, output_language="en")
            except ValueError:
                continue
            fm = res["forensic_metrics"]
            X_list.append([
                fm["avg_laplacian_variance"],
                fm["avg_fft_high_freq_ratio"],
                float(res["faces_detected"]),
                float(fm["temporal_consistency_score"]),
            ])
            y_list.append(label)

    if len(X_list) < 20:
        raise ValueError("Insufficient video samples (<20) found for training.")

    X = np.array(X_list, dtype=np.float64)
    y = np.array(y_list, dtype=int)
    evaluated = _evaluate_media_split(X, y)

    artifacts_dir = output_dir or (PROJECT_ROOT / "backend" / "models" / "artifacts")
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifacts_dir / "deepfake_video_model.joblib"
    version = f"media-video-{evaluated['best_name']}-1.0"
    joblib.dump({"model": evaluated["best_model"], "version": version}, artifact_path)

    report = {
        "module": "deepfake_video",
        "status": "trained_and_evaluated",
        "dataset_source": str(videos_dir.name),
        "train_samples": evaluated["train_samples"],
        "validation_samples": evaluated["validation_samples"],
        "test_samples": evaluated["test_samples"],
        "metrics": evaluated["metrics"],
        "artifact_path": artifact_path.relative_to(PROJECT_ROOT).as_posix() if artifact_path.is_relative_to(PROJECT_ROOT) else str(artifact_path),
    }
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--images-dir", type=Path)
    parser.add_argument("--videos-dir", type=Path)
    args = parser.parse_args()
    if args.videos_dir:
        train_video_model(args.videos_dir)
    elif args.images_dir:
        train_media_model(args.images_dir)
    else:
        raise SystemExit("Provide --images-dir or --videos-dir")
