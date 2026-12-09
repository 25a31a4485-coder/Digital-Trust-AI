"""ASVspoof Deepfake Audio Training & EER Evaluation Pipeline.

Requires genuine ASVspoof 2019/2021 audio files placed under --dataset-dir.
"""

import argparse
import json
from pathlib import Path
import sys

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.modules.deepfake_audio.service import extract_acoustic_features


def compute_eer(y_true: np.ndarray, y_scores: np.ndarray) -> float:
    fpr, tpr, _ = roc_curve(y_true, y_scores, pos_label=1)
    fnr = 1 - tpr
    idx = np.nanargmin(np.abs(fnr - fpr))
    return float((fpr[idx] + fnr[idx]) / 2.0)


def train_audio_model(dataset_dir: Path) -> dict:
    bonafide_dir = dataset_dir / "bonafide"
    spoof_dir = dataset_dir / "spoof"
    if not bonafide_dir.exists() or not spoof_dir.exists():
        raise FileNotFoundError(
            f"Expected 'bonafide/' and 'spoof/' subdirectories under {dataset_dir}. "
            "See datasets/audio/README.md for ASVspoof 2019/2021 download instructions."
        )

    X_list, y_list = [], []
    for label, folder in [(0, bonafide_dir), (1, spoof_dir)]:
        for wav in list(folder.glob("*.wav")) + list(folder.glob("*.flac")) + list(folder.glob("*.mp3")):
            feats = extract_acoustic_features(wav)
            X_list.append(feats["feature_vector"][0])
            y_list.append(label)

    if len(X_list) < 20:
        raise ValueError("Insufficient audio samples (<20) found to train and evaluate an ASVspoof classifier.")

    X = np.vstack(X_list)
    y = np.array(y_list, dtype=int)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)

    pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", MLPClassifier(hidden_layer_sizes=(128, 64), max_iter=400, random_state=42)),
    ])
    pipe.fit(X_train, y_train)

    probs = pipe.predict_proba(X_test)[:, 1]
    preds = (probs >= 0.5).astype(int)
    eer = compute_eer(y_test, probs)
    report = {
        "module": "deepfake_audio",
        "status": "trained_and_evaluated",
        "metrics": {
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "f1_score": round(float(f1_score(y_test, preds, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, probs)), 4),
            "eer": round(eer, 4),
        },
    }
    out_path = PROJECT_ROOT / "backend" / "models" / "artifacts" / "deepfake_audio_model.joblib"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": pipe, "version": "audio-mfcc-mlp-1.0"}, out_path)
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", type=Path, required=True)
    args = parser.parse_args()
    train_audio_model(args.dataset_dir)
