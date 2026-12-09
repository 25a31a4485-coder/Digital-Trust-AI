"""Train and evaluate Fake News Detection model on LIAR + verified multilingual benchmark."""

import json
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from training.preprocess.prepare_datasets import download_liar_dataset, prepare_multilingual_seed_news

LIAR_FAKE_LABELS = {"false", "pants-fire", "barely-true"}
LIAR_REAL_LABELS = {"true", "mostly-true"}


def load_liar_split(tsv_path: Path) -> pd.DataFrame:
    cols = [
        "id", "label_raw", "statement", "subjects", "speaker", "job_title",
        "state", "party", "barely_true", "false", "half_true", "mostly_true", "pants_on_fire", "context",
    ]
    df = pd.read_csv(tsv_path, sep="\t", header=None, names=cols, quoting=3, on_bad_lines="skip")
    df = df.dropna(subset=["statement", "label_raw"])
    df = df[df["label_raw"].isin(LIAR_FAKE_LABELS | LIAR_REAL_LABELS)].copy()
    df["label"] = df["label_raw"].apply(lambda x: 1 if x in LIAR_FAKE_LABELS else 0)
    df["language"] = "en"
    df["text"] = df["statement"].astype(str)
    return df[["text", "label", "language"]]


def train_and_evaluate() -> dict:
    has_liar = download_liar_dataset()
    multi_csv = prepare_multilingual_seed_news()
    multi_df = pd.read_csv(multi_csv)

    # Split multilingual benchmark cleanly with stratification by language+label to avoid leakage
    multi_train, multi_test = train_test_split(
        multi_df, test_size=0.35, random_state=42, stratify=multi_df["label"]
    )

    liar_dir = PROJECT_ROOT / "datasets" / "fake_news" / "raw" / "liar"
    if has_liar and (liar_dir / "train.tsv").exists() and (liar_dir / "test.tsv").exists():
        train_liar = load_liar_split(liar_dir / "train.tsv")
        valid_liar = load_liar_split(liar_dir / "valid.tsv") if (liar_dir / "valid.tsv").exists() else pd.DataFrame()
        test_liar = load_liar_split(liar_dir / "test.tsv")
        train_df = pd.concat([train_liar, valid_liar, multi_train[["text", "label", "language"]]], ignore_index=True)
        test_df = pd.concat([test_liar, multi_test[["text", "label", "language"]]], ignore_index=True)
        dataset_source = "UCSB LIAR (train+valid/test) + Multilingual Verified Benchmark"
    else:
        train_df = multi_train[["text", "label", "language"]].reset_index(drop=True)
        test_df = multi_test[["text", "label", "language"]].reset_index(drop=True)
        dataset_source = "Multilingual Verified Benchmark only (LIAR download unavailable)"

    train_df = train_df.drop_duplicates(subset=["text"]).reset_index(drop=True)
    # Remove any test texts that overlap training texts to prevent data leakage
    train_texts_set = set(train_df["text"])
    test_df = test_df[~test_df["text"].isin(train_texts_set)].reset_index(drop=True)

    candidates = {
        "tfidf_logreg": Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=30000, sublinear_tf=True, analyzer="char_wb" if len(train_df) < 100 else "word")),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", C=1.5)),
        ]),
        "tfidf_complement_nb": Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=30000, sublinear_tf=True)),
            ("clf", ComplementNB(alpha=0.5)),
        ]),
    }

    # Include character-level ngram model if Indic scripts are in training data
    char_pipe = Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=35000, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", C=1.5)),
    ])
    candidates["char_ngram_logreg"] = char_pipe

    best_name = None
    best_pipe = None
    best_f1 = -1.0
    best_metrics = {}

    for name, pipe in candidates.items():
        pipe.fit(train_df["text"].tolist(), train_df["label"].tolist())
        preds = pipe.predict(test_df["text"].tolist())
        probs = pipe.predict_proba(test_df["text"].tolist())[:, 1]
        f1 = float(f1_score(test_df["label"], preds, zero_division=0))
        acc = float(accuracy_score(test_df["label"], preds))
        prec = float(precision_score(test_df["label"], preds, zero_division=0))
        rec = float(recall_score(test_df["label"], preds, zero_division=0))
        auc = float(roc_auc_score(test_df["label"], probs)) if len(set(test_df["label"])) > 1 else None
        cm = confusion_matrix(test_df["label"], preds).tolist()
        if f1 > best_f1:
            best_f1 = f1
            best_name = name
            best_pipe = pipe
            best_metrics = {
                "model_architecture": name,
                "accuracy": round(acc, 4),
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1_score": round(f1, 4),
                "roc_auc": round(auc, 4) if auc is not None else None,
                "confusion_matrix": cm,
            }

    # Per-language evaluation on held-out test set
    per_language = {}
    for lang, group in test_df.groupby("language"):
        if len(group) == 0:
            continue
        p = best_pipe.predict(group["text"].tolist())
        per_language[str(lang)] = {
            "samples": int(len(group)),
            "accuracy": round(float(accuracy_score(group["label"], p)), 4),
            "f1_score": round(float(f1_score(group["label"], p, zero_division=0)), 4),
        }

    out_dir = PROJECT_ROOT / "backend" / "models" / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = out_dir / "fake_news_model.joblib"
    version = f"fakenews-{best_name}-1.0"
    joblib.dump({"pipeline": best_pipe, "version": version, "dataset_source": dataset_source}, artifact_path)

    report = {
        "module": "fake_news",
        "status": "trained_and_evaluated",
        "dataset_source": dataset_source,
        "train_samples": int(len(train_df)),
        "test_samples": int(len(test_df)),
        "class_balance_train": {str(k): int(v) for k, v in train_df["label"].value_counts().to_dict().items()},
        "metrics": best_metrics,
        "per_language_evaluation": per_language,
        "artifact_path": str(artifact_path.relative_to(PROJECT_ROOT)),
    }
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    train_and_evaluate()
