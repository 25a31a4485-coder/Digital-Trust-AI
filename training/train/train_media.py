"""FaceForensics++ / DFDC Deepfake Media Training & Evaluation Pipeline."""

import argparse
import json
from pathlib import Path
import sys

import cv2
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.modules.deepfake_media.service import _extract_frame_forensics


def train_media_model(images_dir: Path) -> dict:
    real_dir = images_dir / "real"
    fake_dir = images_dir / "manipulated"
    if not real_dir.exists() or not fake_dir.exists():
        raise FileNotFoundError(
            f"Expected 'real/' and 'manipulated/' folders under {images_dir}. "
            "See datasets/images/README.md for FaceForensics++ and DFDC acquisition steps."
        )

    X_list, y_list = [], []
    for label, folder in [(0, real_dir), (1, fake_dir)]:
        for img_p in list(folder.glob("*.jpg")) + list(folder.glob("*.png")) + list(folder.glob("*.jpeg")):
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
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)

    clf = RandomForestClassifier(n_estimators=200, random_state=42, class_weight="balanced")
    clf.fit(X_train, y_train)
    probs = clf.predict_proba(X_test)[:, 1]
    preds = clf.predict(X_test)

    report = {
        "module": "deepfake_media",
        "status": "trained_and_evaluated",
        "metrics": {
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "f1_score": round(float(f1_score(y_test, preds, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, probs)), 4),
        },
    }
    out_path = PROJECT_ROOT / "backend" / "models" / "artifacts" / "deepfake_media_model.joblib"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": clf, "version": "media-forensic-rf-1.0"}, out_path)
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--images-dir", type=Path, required=True)
    args = parser.parse_args()
    train_media_model(args.images_dir)
