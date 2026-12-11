-- ==============================================================================
-- DIGITAL TRUST AI — MYSQL 8.0 SCHEMA
-- Database: digital_trust_db
-- Charset: utf8mb4 (supports English, Telugu, Hindi, Tamil, Kannada, Malayalam)
-- ==============================================================================

CREATE DATABASE IF NOT EXISTS digital_trust_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE digital_trust_db;

-- Migration tracking
CREATE TABLE IF NOT EXISTS schema_migrations (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  version VARCHAR(64) NOT NULL UNIQUE,
  description VARCHAR(255) NOT NULL,
  applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 1. users
CREATE TABLE IF NOT EXISTS users (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(120) NOT NULL,
  email VARCHAR(190) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('user', 'moderator', 'admin') NOT NULL DEFAULT 'user',
  preferred_language ENUM('en', 'te', 'hi', 'ta', 'kn', 'ml') NOT NULL DEFAULT 'en',
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_users_role (role),
  INDEX idx_users_lang (preferred_language)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. user_sessions
CREATE TABLE IF NOT EXISTS user_sessions (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NOT NULL,
  token_jti VARCHAR(64) NOT NULL UNIQUE,
  ip_address VARCHAR(64) NULL,
  user_agent VARCHAR(255) NULL,
  is_revoked TINYINT(1) NOT NULL DEFAULT 0,
  expires_at TIMESTAMP NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_sessions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_sessions_user (user_id),
  INDEX idx_sessions_expires (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. scans
CREATE TABLE IF NOT EXISTS scans (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NULL,
  module_type ENUM(
    'fake_news',
    'deepfake_audio',
    'scam_link',
    'deepfake_image',
    'deepfake_video',
    'qr_scanner',
    'fact_check',
    'student_shield'
  ) NOT NULL,
  input_summary VARCHAR(500) NOT NULL,
  input_language VARCHAR(16) NOT NULL DEFAULT 'en',
  output_language ENUM('en', 'te', 'hi', 'ta', 'kn', 'ml') NOT NULL DEFAULT 'en',
  file_path VARCHAR(500) NULL,
  file_hash_sha256 CHAR(64) NULL,
  status ENUM('pending', 'processing', 'completed', 'failed') NOT NULL DEFAULT 'completed',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_scans_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_scans_user_created (user_id, created_at),
  INDEX idx_scans_module_created (module_type, created_at),
  INDEX idx_scans_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. scan_results (Unified Risk Engine outputs)
CREATE TABLE IF NOT EXISTS scan_results (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  scan_id BIGINT UNSIGNED NOT NULL UNIQUE,
  prediction_label VARCHAR(120) NOT NULL,
  risk_level ENUM('Low Risk', 'Medium Risk', 'High Risk', 'Critical Risk', 'Inconclusive') NOT NULL,
  calibrated_confidence DECIMAL(5,4) NULL,
  risk_score DECIMAL(5,4) NULL,
  model_version VARCHAR(64) NOT NULL,
  summary_text TEXT NOT NULL,
  safety_recommendation TEXT NOT NULL,
  raw_signals_json JSON NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_scan_results_scan FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE,
  INDEX idx_scan_results_risk (risk_level),
  INDEX idx_scan_results_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. news_analysis
CREATE TABLE IF NOT EXISTS news_analysis (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  scan_id BIGINT UNSIGNED NOT NULL UNIQUE,
  content_text MEDIUMTEXT NOT NULL,
  detected_language VARCHAR(16) NOT NULL,
  language_confidence DECIMAL(5,4) NULL,
  classification_label ENUM(
    'Likely reliable',
    'Potentially misleading',
    'Contradicted by available evidence',
    'Insufficient evidence'
  ) NOT NULL,
  model_probability DECIMAL(5,4) NULL,
  key_indicators_json JSON NULL,
  extracted_urls_json JSON NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_news_scan FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE,
  INDEX idx_news_label (classification_label),
  INDEX idx_news_lang (detected_language)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. audio_analysis
CREATE TABLE IF NOT EXISTS audio_analysis (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  scan_id BIGINT UNSIGNED NOT NULL UNIQUE,
  duration_seconds DECIMAL(8,3) NOT NULL,
  sample_rate INT UNSIGNED NOT NULL,
  silence_ratio DECIMAL(5,4) NOT NULL,
  spectral_centroid_mean DECIMAL(10,4) NULL,
  zcr_mean DECIMAL(10,6) NULL,
  mfcc_summary_json JSON NULL,
  waveform_preview_json JSON NULL,
  classification_label ENUM(
    'Likely bona fide',
    'Potentially synthetic or manipulated',
    'Inconclusive'
  ) NOT NULL,
  synthetic_probability DECIMAL(5,4) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_audio_scan FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE,
  INDEX idx_audio_label (classification_label)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. link_analysis
CREATE TABLE IF NOT EXISTS link_analysis (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  scan_id BIGINT UNSIGNED NOT NULL UNIQUE,
  submitted_url VARCHAR(2048) NOT NULL,
  normalized_domain VARCHAR(255) NOT NULL,
  uses_https TINYINT(1) NOT NULL DEFAULT 0,
  is_ip_based TINYINT(1) NOT NULL DEFAULT 0,
  url_length INT UNSIGNED NOT NULL,
  subdomain_count INT UNSIGNED NOT NULL DEFAULT 0,
  special_char_count INT UNSIGNED NOT NULL DEFAULT 0,
  brand_impersonation_target VARCHAR(120) NULL,
  ssrf_blocked TINYINT(1) NOT NULL DEFAULT 0,
  threat_intel_match TINYINT(1) NOT NULL DEFAULT 0,
  threat_intel_sources_json JSON NULL,
  features_json JSON NULL,
  phishing_probability DECIMAL(5,4) NULL,
  verified_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_link_scan FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE,
  INDEX idx_link_domain (normalized_domain),
  INDEX idx_link_threat (threat_intel_match)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. media_analysis (image & video)
CREATE TABLE IF NOT EXISTS media_analysis (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  scan_id BIGINT UNSIGNED NOT NULL UNIQUE,
  media_type ENUM('image', 'video') NOT NULL,
  width INT UNSIGNED NULL,
  height INT UNSIGNED NULL,
  frame_count_analyzed INT UNSIGNED NOT NULL DEFAULT 1,
  faces_detected INT UNSIGNED NOT NULL DEFAULT 0,
  classification_label ENUM(
    'Potentially manipulated',
    'No manipulation detected by this model',
    'Inconclusive'
  ) NOT NULL,
  manipulation_probability DECIMAL(5,4) NULL,
  temporal_consistency_score DECIMAL(5,4) NULL,
  forensic_metrics_json JSON NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_media_scan FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE,
  INDEX idx_media_type (media_type),
  INDEX idx_media_label (classification_label)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. qr_analysis
CREATE TABLE IF NOT EXISTS qr_analysis (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  scan_id BIGINT UNSIGNED NOT NULL UNIQUE,
  decoded_payload TEXT NULL,
  payload_type ENUM('url', 'upi_payment', 'text', 'wifi', 'contact', 'unknown', 'decode_failed') NOT NULL,
  extracted_url VARCHAR(2048) NULL,
  upi_details_json JSON NULL,
  linked_link_scan_id BIGINT UNSIGNED NULL,
  suspicious_indicators_json JSON NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_qr_scan FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE,
  CONSTRAINT fk_qr_link_scan FOREIGN KEY (linked_link_scan_id) REFERENCES scans(id) ON DELETE SET NULL,
  INDEX idx_qr_type (payload_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. fact_check_evidence
CREATE TABLE IF NOT EXISTS fact_check_evidence (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  scan_id BIGINT UNSIGNED NOT NULL,
  extracted_claim TEXT NOT NULL,
  verification_status ENUM('Supported', 'Contradicted', 'Partially supported', 'Insufficient evidence') NOT NULL,
  evidence_stance ENUM('supporting', 'contradicting', 'neutral') NOT NULL,
  source_name VARCHAR(255) NOT NULL,
  source_url VARCHAR(2048) NULL,
  publication_date VARCHAR(64) NULL,
  excerpt TEXT NOT NULL,
  similarity_score DECIMAL(5,4) NULL,
  verified_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_fact_scan FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE,
  INDEX idx_fact_scan (scan_id),
  INDEX idx_fact_status (verification_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. ai_explanations
CREATE TABLE IF NOT EXISTS ai_explanations (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  scan_id BIGINT UNSIGNED NOT NULL,
  method ENUM('SHAP', 'LIME', 'FeatureImportance', 'AcousticFeatures', 'ForensicSignals', 'EvidenceAttribution') NOT NULL,
  feature_contributions_json JSON NOT NULL,
  highlighted_segments_json JSON NULL,
  explanation_text TEXT NOT NULL,
  limitations_note TEXT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_xai_scan FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE,
  INDEX idx_xai_scan (scan_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. threat_database
CREATE TABLE IF NOT EXISTS threat_database (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  indicator_type ENUM('url', 'domain', 'upi_id', 'hash', 'pattern') NOT NULL,
  indicator_value VARCHAR(512) NOT NULL,
  threat_category VARCHAR(120) NOT NULL,
  severity ENUM('Low', 'Medium', 'High', 'Critical') NOT NULL DEFAULT 'High',
  source_name VARCHAR(120) NOT NULL,
  source_reference VARCHAR(512) NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  first_seen TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_verified TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_threat_indicator (indicator_type, indicator_value),
  INDEX idx_threat_category (threat_category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 13. community_reports
CREATE TABLE IF NOT EXISTS community_reports (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NULL,
  category ENUM(
    'phishing_link',
    'fake_internship',
    'scholarship_scam',
    'fake_news',
    'deepfake_media',
    'voice_cloning_scam',
    'financial_upi_scam',
    'other'
  ) NOT NULL,
  title VARCHAR(200) NOT NULL,
  description TEXT NOT NULL,
  suspected_url_or_entity VARCHAR(1024) NULL,
  evidence_file_path VARCHAR(500) NULL,
  report_language ENUM('en', 'te', 'hi', 'ta', 'kn', 'ml') NOT NULL DEFAULT 'en',
  status ENUM('Pending review', 'Under investigation', 'Confirmed', 'Rejected', 'Resolved') NOT NULL DEFAULT 'Pending review',
  reviewer_notes TEXT NULL,
  reviewed_by BIGINT UNSIGNED NULL,
  reviewed_at TIMESTAMP NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_reports_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
  CONSTRAINT fk_reports_reviewer FOREIGN KEY (reviewed_by) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_reports_status (status),
  INDEX idx_reports_category (category),
  INDEX idx_reports_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 14. student_scam_analysis
CREATE TABLE IF NOT EXISTS student_scam_analysis (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  scan_id BIGINT UNSIGNED NOT NULL UNIQUE,
  offer_text MEDIUMTEXT NOT NULL,
  category_prediction ENUM(
    'Genuine internship',
    'Suspicious internship',
    'Fake internship indicators',
    'Genuine job notification',
    'Suspicious job offer',
    'Fake scholarship indicators',
    'Academic phishing',
    'Unverified recruitment claim'
  ) NOT NULL,
  claimed_organization VARCHAR(160) NULL,
  payment_request_detected TINYINT(1) NOT NULL DEFAULT 0,
  payment_amount_text VARCHAR(64) NULL,
  embedded_urls_json JSON NULL,
  official_domain_verified TINYINT(1) NULL,
  suspicious_indicators_json JSON NULL,
  model_confidence DECIMAL(5,4) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_student_scan FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE,
  INDEX idx_student_category (category_prediction)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 15. chat_history
CREATE TABLE IF NOT EXISTS chat_history (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NULL,
  session_key VARCHAR(64) NOT NULL,
  role ENUM('user', 'assistant') NOT NULL,
  language ENUM('en', 'te', 'hi', 'ta', 'kn', 'ml') NOT NULL DEFAULT 'en',
  message_text TEXT NOT NULL,
  sources_json JSON NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_chat_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_chat_session (session_key, created_at),
  INDEX idx_chat_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 16. user_feedback
CREATE TABLE IF NOT EXISTS user_feedback (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NULL,
  scan_id BIGINT UNSIGNED NULL,
  rating TINYINT UNSIGNED NULL,
  is_accurate TINYINT(1) NULL,
  comments TEXT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_feedback_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
  CONSTRAINT fk_feedback_scan FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE,
  INDEX idx_feedback_scan (scan_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 17. admin_users
CREATE TABLE IF NOT EXISTS admin_users (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NOT NULL UNIQUE,
  admin_level ENUM('super_admin', 'security_analyst', 'content_moderator') NOT NULL DEFAULT 'security_analyst',
  permissions_json JSON NULL,
  last_admin_action_at TIMESTAMP NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_admin_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 18. audit_logs
CREATE TABLE IF NOT EXISTS audit_logs (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NULL,
  action VARCHAR(120) NOT NULL,
  resource_type VARCHAR(80) NOT NULL,
  resource_id VARCHAR(80) NULL,
  ip_address VARCHAR(64) NULL,
  details_json JSON NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_audit_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
  INDEX idx_audit_action (action),
  INDEX idx_audit_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 19. model_training_records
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
VALUES ('001_initial_schema', 'Initial Digital Trust AI 18-table relational schema');
INSERT IGNORE INTO schema_migrations (version, description)
VALUES ('002_model_training_records', 'Add model_training_records table for tracking dataset provenance and evaluation metrics');
