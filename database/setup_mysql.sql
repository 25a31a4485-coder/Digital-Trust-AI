-- Safe MySQL initialization script for Digital Trust AI
-- Run as MySQL root (replace YOUR_STRONG_PASSWORD before running):
--   mysql -u root -p < database\setup_mysql.sql

CREATE DATABASE IF NOT EXISTS digital_trust_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'digital_trust_user'@'localhost' IDENTIFIED BY 'YOUR_STRONG_PASSWORD';
CREATE USER IF NOT EXISTS 'digital_trust_user'@'127.0.0.1' IDENTIFIED BY 'YOUR_STRONG_PASSWORD';

GRANT ALL PRIVILEGES ON digital_trust_db.* TO 'digital_trust_user'@'localhost';
GRANT ALL PRIVILEGES ON digital_trust_db.* TO 'digital_trust_user'@'127.0.0.1';
FLUSH PRIVILEGES;
