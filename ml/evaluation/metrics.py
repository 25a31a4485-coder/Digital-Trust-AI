"""Standardized evaluation metrics (Accuracy, Precision, Recall, F1, ROC-AUC, EER) and MySQL sync."""

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

from backend.database import DatabaseUnavailableError, db

logger = logging.getLogger("digital_trust.ml.evaluation")
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def compute_eer(y_true: np.ndarray, y_scores: np.ndarray) -> float:
    fpr, tpr, _ = roc_curve(y_true, y_scores, pos_label=1)
    fnr = 1.0 - tpr
    idx = int(np.nanargmin(np.abs(fnr - fpr)))
    return round(float((fpr[idx] + fnr[idx]) / 2.0), 4)


def compute_classification_metrics(
    y_true: Any,
    y_pred: Any,
    y_prob: Optional[Any] = None,
    average: str = "binary",
) -> Dict[str, Any]:
    metrics: Dict[str, Any] = {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, average=average, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, average=average, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, average=average, zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }
    if y_prob is not None and average == "binary":
        metrics["roc_auc"] = round(float(roc_auc_score(y_true, y_prob)), 4)
    return metrics


def sync_report_to_mysql(summary: Dict[str, Any]) -> bool:
    """Upsert genuine evaluation records into model_training_records without recreating tables."""
    try:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS model_training_records (
              id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
              model_name VARCHAR(64) NOT NULL UNIQUE,
              model_version VARCHAR(64) NOT NULL,
              training_status ENUM('trained_and_evaluated', 'trained_on_curated_seed_corpus', 'awaiting_dataset', 'failed') NOT NULL DEFAULT 'awaiting_dataset',
              dataset_name VARCHAR(255) NOT NULL,
              dataset_size INT UNSIGNED NOT NULL DEFAULT 0,
              train_samples INT UNSIGNED NOT NULL DEFAULT 0,
              test_samples INT UNSIGNED NOT NULL DEFAULT 0,
              accuracy DECIMAL(6,4) NULL,
              precision_score DECIMAL(6,4) NULL,
              recall_score DECIMAL(6,4) NULL,
              f1_score DECIMAL(6,4) NULL,
              roc_auc DECIMAL(6,4) NULL,
              eer DECIMAL(6,4) NULL,
              confusion_matrix_json JSON NULL,
              per_language_json JSON NULL,
              notes TEXT NULL,
              trained_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
              updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
              INDEX idx_model_status (training_status),
              INDEX idx_model_trained_at (trained_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )

        models = summary.get("models", {})
        for model_key, info in models.items():
            raw_status = info.get("status", "awaiting_dataset")
            if raw_status in {"trained_and_evaluated", "trained_on_curated_seed_corpus", "failed"}:
                db_status = raw_status
            elif raw_status == "trained":
                db_status = "trained_and_evaluated"
            else:
                db_status = "awaiting_dataset"

            metrics = info.get("metrics") or {}
            train_n = int(info.get("train_samples") or 0)
            test_n = int(info.get("test_samples") or 0)
            ds_size = train_n + test_n
            version = str(
                metrics.get("model_architecture")
                or info.get("model_version")
                or ("untrained-0.0" if db_status == "awaiting_dataset" else "1.0")
            )[:64]
            dataset_name = str(info.get("dataset_source") or info.get("dataset_requirement") or "Not configured")[:255]
            notes = info.get("note") or info.get("notes") or None

            db.execute(
                """
                INSERT INTO model_training_records (
                    model_name, model_version, training_status, dataset_name, dataset_size,
                    train_samples, test_samples, accuracy, precision_score, recall_score,
                    f1_score, roc_auc, eer, confusion_matrix_json, per_language_json, notes, trained_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                ON DUPLICATE KEY UPDATE
                    model_version = VALUES(model_version),
                    training_status = VALUES(training_status),
                    dataset_name = VALUES(dataset_name),
                    dataset_size = VALUES(dataset_size),
                    train_samples = VALUES(train_samples),
                    test_samples = VALUES(test_samples),
                    accuracy = VALUES(accuracy),
                    precision_score = VALUES(precision_score),
                    recall_score = VALUES(recall_score),
                    f1_score = VALUES(f1_score),
                    roc_auc = VALUES(roc_auc),
                    eer = VALUES(eer),
                    confusion_matrix_json = VALUES(confusion_matrix_json),
                    per_language_json = VALUES(per_language_json),
                    notes = VALUES(notes),
                    trained_at = CURRENT_TIMESTAMP
                """,
                (
                    model_key[:64],
                    version,
                    db_status,
                    dataset_name,
                    ds_size,
                    train_n,
                    test_n,
                    metrics.get("accuracy"),
                    metrics.get("precision") if metrics.get("precision") is not None else metrics.get("precision_weighted"),
                    metrics.get("recall") if metrics.get("recall") is not None else metrics.get("recall_weighted"),
                    metrics.get("f1_score") if metrics.get("f1_score") is not None else metrics.get("f1_weighted"),
                    metrics.get("roc_auc"),
                    metrics.get("eer"),
                    json.dumps(metrics.get("confusion_matrix")) if metrics.get("confusion_matrix") is not None else None,
                    json.dumps(info.get("per_language_evaluation")) if info.get("per_language_evaluation") is not None else None,
                    notes,
                ),
            )
        return True
    except DatabaseUnavailableError as exc:
        logger.info("Skipping MySQL model_training_records sync while DB is unavailable: %s", exc)
        return False


def save_and_sync_reports(models_report: Dict[str, Any], sync_db: bool = True) -> Dict[str, Any]:
    summary = {
        "available": True,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "models": models_report,
    }
    payload = json.dumps(summary, indent=2, ensure_ascii=False)
    for out_path in [
        PROJECT_ROOT / "ml" / "reports" / "evaluation_report.json",
        PROJECT_ROOT / "training" / "evaluation_report.json",
    ]:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload, encoding="utf-8")

    if sync_db:
        summary["mysql_synced"] = sync_report_to_mysql(summary)
    return summary
