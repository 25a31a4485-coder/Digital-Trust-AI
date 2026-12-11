-- Migration 002: Model training & evaluation registry table (non-destructive)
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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO schema_migrations (version, description)
VALUES ('002_model_training_records', 'Add model_training_records table for tracking dataset provenance and evaluation metrics');
