"""Train and evaluate Scam Link & Phishing URL Detection (Random Forest vs XGBoost)."""

import json
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.modules.scam_links.service import URL_FEATURE_NAMES, extract_url_features
from backend.utils.security import validate_external_url
from training.preprocess.prepare_datasets import download_phishing_and_legit_urls


def train_and_evaluate() -> dict:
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

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    models = {
        "random_forest": RandomForestClassifier(
            n_estimators=220, max_depth=14, random_state=42, class_weight="balanced"
        ),
        "xgboost": XGBClassifier(
            n_estimators=200, max_depth=6, learning_rate=0.08, eval_metric="logloss", random_state=42
        ),
    }

    best_name = None
    best_model = None
    best_auc = -1.0
    best_metrics = {}

    for name, clf in models.items():
        clf.fit(X_train, y_train)
        preds = clf.predict(X_test)
        probs = clf.predict_proba(X_test)[:, 1]
        auc = float(roc_auc_score(y_test, probs)) if len(set(y_test)) > 1 else 0.0
        f1 = float(f1_score(y_test, preds, zero_division=0))
        if auc > best_auc:
            best_auc = auc
            best_name = name
            best_model = clf
            best_metrics = {
                "model_architecture": name,
                "accuracy": round(float(accuracy_score(y_test, preds)), 4),
                "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
                "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
                "f1_score": round(f1, 4),
                "roc_auc": round(auc, 4),
                "confusion_matrix": confusion_matrix(y_test, preds).tolist(),
            }

    out_dir = PROJECT_ROOT / "backend" / "models" / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = out_dir / "url_phishing_model.joblib"
    version = f"url-{best_name}-1.0"
    joblib.dump({"model": best_model, "feature_names": URL_FEATURE_NAMES, "version": version}, artifact_path)

    report = {
        "module": "scam_links",
        "status": "trained_and_evaluated",
        "dataset_source": "OpenPhish + URLhaus + Tranco Top Domains + Curated Official Portals",
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "class_balance_train": {"legitimate": int((y_train == 0).sum()), "phishing": int((y_train == 1).sum())},
        "metrics": best_metrics,
        "artifact_path": str(artifact_path.relative_to(PROJECT_ROOT)),
    }
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    train_and_evaluate()
