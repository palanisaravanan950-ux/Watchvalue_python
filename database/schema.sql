-- WATCHVALUE schema (MySQL 8+)
CREATE DATABASE IF NOT EXISTS watchvalue_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE watchvalue_db;

CREATE TABLE IF NOT EXISTS users (
  id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  username      VARCHAR(50)  NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role          ENUM('admin','user') NOT NULL DEFAULT 'user',
  created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS watch_brands (
  id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  name         VARCHAR(60) NOT NULL UNIQUE,
  tier         ENUM('Premium','Mid-range','Value') NOT NULL DEFAULT 'Mid-range',
  brand_factor DECIMAL(4,2) NOT NULL DEFAULT 1.00,
  is_active    TINYINT(1) NOT NULL DEFAULT 1,
  created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT chk_brand_factor CHECK (brand_factor BETWEEN 0.50 AND 1.50)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS watch_estimations (
  id               INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id          INT UNSIGNED NULL,
  brand_id         INT UNSIGNED NOT NULL,
  model_name       VARCHAR(120) NOT NULL,
  category         ENUM('Analog','Digital','Smartwatch','Automatic') NOT NULL,
  condition_grade  ENUM('Excellent','Good','Fair','Poor') NOT NULL,
  purchase_price   DECIMAL(12,2) NOT NULL,
  purchase_date    DATE NOT NULL,
  age_days         INT UNSIGNED NOT NULL,
  age_years        DECIMAL(5,2) NOT NULL,
  has_box          TINYINT(1) NOT NULL DEFAULT 0,
  has_invoice      TINYINT(1) NOT NULL DEFAULT 0,
  depreciation_pct DECIMAL(5,2) NOT NULL,
  estimated_price  DECIMAL(12,2) NOT NULL,
  value_difference DECIMAL(12,2) NOT NULL,
  image_path       VARCHAR(255) NULL,
  record_source    ENUM('USER','REFERENCE') NOT NULL DEFAULT 'USER',
  source_note      VARCHAR(255) NULL,
  created_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_est_user  FOREIGN KEY (user_id)  REFERENCES users(id)        ON DELETE SET NULL,
  CONSTRAINT fk_est_brand FOREIGN KEY (brand_id) REFERENCES watch_brands(id) ON DELETE RESTRICT,
  CONSTRAINT chk_price    CHECK (purchase_price > 0),
  CONSTRAINT chk_estimate CHECK (estimated_price >= 0),
  INDEX idx_est_created (created_at),
  INDEX idx_est_brand   (brand_id),
  INDEX idx_est_source  (record_source)
) ENGINE=InnoDB;
