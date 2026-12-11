"""ASVspoof Deepfake Audio Training, Validation & EER Evaluation Pipeline.

Requires genuine ASVspoof 2019/2021 audio files placed under --dataset-dir
with 'bonafide/' and 'spoof/' subdirectories.
"""

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, Optional

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.modules.deepfake_audio.service import extract_acoustic_features


def compute_eer(y_true: np.ndarray, y_scores: np.ndarray) -> float:
    fpr, tpr, _ = roc_curve(y_true, y_scores, pos_label=1)
    fnr = 1 - tpr
    idx = np.nanargmin(np.abs(fnr - fpr))
    return float((fpr[idx] + fnr[idx]) / 2.0)


def train_audio_model(dataset_dir: Path, output_dir: Optional[Path] = None) -> Dict[str, Any]:
    bonafide_dir = dataset_dir / "bonafide"
    spoof_dir = dataset_dir / "spoof"
    if not bonafide_dir.exists() or not spoof_dir.exists():
        raise FileNotFoundError(
            f"Expected 'bonafide/' and 'spoof/' subdirectories under {dataset_dir}. "
            "See datasets/audio/README.md for ASVspoof 2019/2021 download instructions."
        )

    X_list, y_list = [], []
    for label, folder in [(0, bonafide_dir), (1, spoof_dir)]:
        for audio_p in sorted(
            list(folder.glob("*.wav")) + list(folder.glob("*.flac")) + list(folder.glob("*.mp3"))
        ):
            feats = extract_acoustic_features(audio_p)
            X_list.append(feats["feature_vector"][0])
            y_list.append(label)

    if len(X_list) < 20:
        raise ValueError("Insufficient audio samples (<20) found to train and evaluate an ASVspoof classifier.")

    X = np.vstack(X_list)
    y = np.array(y_list, dtype=int)

    # 3-way stratified split: 60% train, 20% validation, 20% held-out test
    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_val, y_train_val, test_size=0.25, random_state=42, stratify=y_train_val
    )

    candidates = {
        "mlp_mfcc": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", MLPClassifier(hidden_layer_sizes=(128, 64), max_iter=400, random_state=42)),
        ]),
        "rf_mfcc": RandomForestClassifier(n_estimators=200, random_state=42, class_weight="balanced"),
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
    preds = (probs >= 0.5).astype(int)
    eer = compute_eer(y_test, probs) if len(set(y_test)) > 1 else 0.0
    auc = float(roc_auc_score(y_test, probs)) if len(set(y_test)) > 1 else 0.0

    artifacts_dir = output_dir or (PROJECT_ROOT / "backend" / "models" / "artifacts")
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifacts_dir / "deepfake_audio_model.joblib"
    version = f"audio-{best_name}-1.0"
    joblib.dump({"model": best_model, "version": version}, artifact_path)

    report = {
        "module": "deepfake_audio",
        "status": "trained_and_evaluated",
        "dataset_source": str(dataset_dir.name),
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
            "eer": round(eer, 4),
            "confusion_matrix": confusion_matrix(y_test, preds).tolist(),
        },
        "artifact_path": artifact_path.relative_to(PROJECT_ROOT).as_posix() if artifact_path.is_relative_to(PROJECT_ROOT) else str(artifact_path),
    }
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", type=Path, required=True)
    args = parser.parse_args()
    train_audio_model(args.dataset_dir)
