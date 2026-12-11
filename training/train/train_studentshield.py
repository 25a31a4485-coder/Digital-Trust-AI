"""Train and evaluate StudentShield AI multi-class classifier on curated seed dataset."""

import json
from pathlib import Path
import sys
from typing import Any, Dict, Optional

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def train_and_evaluate(output_dir: Optional[Path] = None) -> Dict[str, Any]:
    csv_path = PROJECT_ROOT / "datasets" / "student_scams" / "curated_seed_examples.csv"
    df = pd.read_csv(csv_path).dropna(subset=["text", "label"]).drop_duplicates(subset=["text"]).reset_index(drop=True)

    counts = df["label"].value_counts()
    can_stratify = (counts >= 2).all() and len(df) >= 20
    train_val_df, test_df = train_test_split(
        df,
        test_size=0.25,
        random_state=42,
        stratify=df["label"] if can_stratify else None,
    )
    val_counts = train_val_df["label"].value_counts()
    can_stratify_val = (val_counts >= 2).all() and len(train_val_df) >= 12
    train_df, val_df = train_test_split(
        train_val_df,
        test_size=0.20,
        random_state=42,
        stratify=train_val_df["label"] if can_stratify_val else None,
    )

    best_c = 2.0
    best_pipe: Any = None
    best_val_f1 = -1.0
    for c_val in (1.0, 2.0):
        pipe = Pipeline([
            ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=20000, sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", C=c_val)),
        ])
        pipe.fit(train_df["text"].tolist(), train_df["label"].tolist())
        val_preds = pipe.predict(val_df["text"].tolist())
        val_f1 = float(f1_score(val_df["label"], val_preds, average="weighted", zero_division=0))
        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            best_c = c_val
            best_pipe = pipe

    preds = best_pipe.predict(test_df["text"].tolist())
    acc = float(accuracy_score(test_df["label"], preds))
    f1_macro = float(f1_score(test_df["label"], preds, average="weighted", zero_division=0))
    prec = float(precision_score(test_df["label"], preds, average="weighted", zero_division=0))
    rec = float(recall_score(test_df["label"], preds, average="weighted", zero_division=0))
    cm = confusion_matrix(test_df["label"], preds).tolist()

    per_language = {}
    for lang, grp in test_df.groupby("language"):
        p = best_pipe.predict(grp["text"].tolist())
        per_language[str(lang)] = {
            "samples": int(len(grp)),
            "accuracy": round(float(accuracy_score(grp["label"], p)), 4),
        }

    out_dir = output_dir or (PROJECT_ROOT / "backend" / "models" / "artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = out_dir / "studentshield_model.joblib"
    joblib.dump({"pipeline": best_pipe, "version": f"studentshield-charngram-logreg-seed-c{best_c}"}, artifact_path)

    report = {
        "module": "studentshield",
        "status": "trained_on_curated_seed_corpus",
        "dataset_source": "datasets/student_scams/curated_seed_examples.csv (seed corpus; 6,000-sample collection target documented separately)",
        "train_samples": int(len(train_df)),
        "validation_samples": int(len(val_df)),
        "test_samples": int(len(test_df)),
        "metrics": {
            "model_architecture": "char_ngram_tfidf_logreg",
            "validation_f1_weighted": round(best_val_f1, 4),
            "accuracy": round(acc, 4),
            "precision_weighted": round(prec, 4),
            "recall_weighted": round(rec, 4),
            "f1_weighted": round(f1_macro, 4),
            "confusion_matrix": cm,
        },
        "per_language_evaluation": per_language,
        "artifact_path": artifact_path.relative_to(PROJECT_ROOT).as_posix() if artifact_path.is_relative_to(PROJECT_ROOT) else str(artifact_path),
    }
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    train_and_evaluate()
