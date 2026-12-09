"""Train and evaluate StudentShield AI multi-class classifier on curated seed dataset."""

import json
from pathlib import Path
import sys

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def train_and_evaluate() -> dict:
    csv_path = PROJECT_ROOT / "datasets" / "student_scams" / "curated_seed_examples.csv"
    df = pd.read_csv(csv_path).dropna(subset=["text", "label"]).drop_duplicates(subset=["text"])

    # Collapse rare classes with <2 samples only in stratified split fallback; otherwise stratified split
    counts = df["label"].value_counts()
    can_stratify = (counts >= 2).all()
    train_df, test_df = train_test_split(
        df,
        test_size=0.30,
        random_state=42,
        stratify=df["label"] if can_stratify else None,
    )

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=20000, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", C=2.0)),
    ])
    pipeline.fit(train_df["text"].tolist(), train_df["label"].tolist())

    preds = pipeline.predict(test_df["text"].tolist())
    acc = float(accuracy_score(test_df["label"], preds))
    f1_macro = float(f1_score(test_df["label"], preds, average="weighted", zero_division=0))
    prec = float(precision_score(test_df["label"], preds, average="weighted", zero_division=0))
    rec = float(recall_score(test_df["label"], preds, average="weighted", zero_division=0))

    per_language = {}
    for lang, grp in test_df.groupby("language"):
        p = pipeline.predict(grp["text"].tolist())
        per_language[str(lang)] = {
            "samples": int(len(grp)),
            "accuracy": round(float(accuracy_score(grp["label"], p)), 4),
        }

    out_dir = PROJECT_ROOT / "backend" / "models" / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = out_dir / "studentshield_model.joblib"
    joblib.dump({"pipeline": pipeline, "version": "studentshield-charngram-logreg-seed-1.0"}, artifact_path)

    report = {
        "module": "studentshield",
        "status": "trained_on_curated_seed_corpus",
        "dataset_source": "datasets/student_scams/curated_seed_examples.csv (seed corpus; 6,000-sample collection target documented separately)",
        "train_samples": int(len(train_df)),
        "test_samples": int(len(test_df)),
        "metrics": {
            "model_architecture": "char_ngram_tfidf_logreg",
            "accuracy": round(acc, 4),
            "precision_weighted": round(prec, 4),
            "recall_weighted": round(rec, 4),
            "f1_weighted": round(f1_macro, 4),
        },
        "per_language_evaluation": per_language,
        "artifact_path": str(artifact_path.relative_to(PROJECT_ROOT)),
    }
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    train_and_evaluate()
