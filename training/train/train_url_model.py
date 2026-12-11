"""Train and evaluate Scam Link & Phishing URL Detection (Random Forest vs XGBoost) with train/val/test split."""

import json
from pathlib import Path
import sys
from typing import Any, Dict, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.modules.scam_links.service import URL_FEATURE_NAMES, extract_url_features
from backend.utils.security import validate_external_url
from training.preprocess.prepare_datasets import download_phishing_and_legit_urls


def train_and_evaluate(output_dir: Optional[Path] = None) -> Dict[str, Any]:
    csv_path = PROJECT_ROOT / "datasets" / "phishing_urls" / "processed" / "urls_dataset.csv"
    if not csv_path.exists():
        csv_path = download_phishing_and_legit_urls()

    df = pd.read_csv(csv_path).dropna(subset=["url", "label"]).drop_duplicates(subset=["url"])
    X_rows = []
    y_rows = []
    for _, row in df.iterrows():
        try:
            norm_url, host, _ = validate_external_url(str(row["url"]), resolve_dns=False)
            vec, _ = extract_url_features(norm_url, host)
            X_rows.append(vec[0])
            y_rows.append(int(row["label"]))
        except Exception:
            continue

    X = np.vstack(X_rows)
    y = np.array(y_rows, dtype=int)

    # 3-way stratified split: 60% train, 20% validation, 20% held-out test
    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_val, y_train_val, test_size=0.25, random_state=42, stratify=y_train_val
    )

    models = {
        "random_forest": RandomForestClassifier(
            n_estimators=220, max_depth=14, random_state=42, class_weight="balanced"
        ),
        "xgboost": XGBClassifier(
            n_estimators=200, max_depth=6, learning_rate=0.08, eval_metric="logloss", random_state=42
        ),
    }

    best_name = ""
    best_model: Any = None
    best_val_auc = -1.0

    for name, clf in models.items():
        clf.fit(X_train, y_train)
        val_probs = clf.predict_proba(X_val)[:, 1]
        val_auc = float(roc_auc_score(y_val, val_probs)) if len(set(y_val)) > 1 else 0.0
        if val_auc > best_val_auc:
            best_val_auc = val_auc
            best_name = name
            best_model = clf

    preds = best_model.predict(X_test)
    probs = best_model.predict_proba(X_test)[:, 1]
    auc = float(roc_auc_score(y_test, probs)) if len(set(y_test)) > 1 else 0.0
    best_metrics = {
        "model_architecture": best_name,
        "validation_roc_auc": round(best_val_auc, 4),
        "accuracy": round(float(accuracy_score(y_test, preds)), 4),
        "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, preds, zero_division=0)), 4),
        "roc_auc": round(auc, 4),
        "confusion_matrix": confusion_matrix(y_test, preds).tolist(),
    }

    out_dir = output_dir or (PROJECT_ROOT / "backend" / "models" / "artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = out_dir / "url_phishing_model.joblib"
    version = f"url-{best_name}-1.0"
    joblib.dump({"model": best_model, "feature_names": URL_FEATURE_NAMES, "version": version}, artifact_path)

    report = {
        "module": "scam_links",
        "status": "trained_and_evaluated",
        "dataset_source": "OpenPhish + URLhaus + Tranco Top Domains + Curated Official Portals",
        "train_samples": int(len(X_train)),
        "validation_samples": int(len(X_val)),
        "test_samples": int(len(X_test)),
        "class_balance_train": {"legitimate": int((y_train == 0).sum()), "phishing": int((y_train == 1).sum())},
        "metrics": best_metrics,
        "artifact_path": artifact_path.relative_to(PROJECT_ROOT).as_posix() if artifact_path.is_relative_to(PROJECT_ROOT) else str(artifact_path),
    }
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    train_and_evaluate()
