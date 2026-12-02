-- ============================================================
-- Cart2Insights: MySQL Database Schema
-- Brazilian Olist E-Commerce Dataset
-- ============================================================

CREATE DATABASE IF NOT EXISTS cart2insights
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE cart2insights;

-- ============================================================
-- DROP TABLES (order matters due to FK constraints)
-- ============================================================
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS order_reviews;
DROP TABLE IF EXISTS order_payments;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS sellers;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS geolocation;
DROP TABLE IF EXISTS product_category_translation;
SET FOREIGN_KEY_CHECKS = 1;

-- ============================================================
-- TABLE: product_category_translation
-- ============================================================
CREATE TABLE product_category_translation (
    product_category_name           VARCHAR(100) PRIMARY KEY,
    product_category_name_english   VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: geolocation
-- ============================================================
CREATE TABLE geolocation (
    id                          INT AUTO_INCREMENT PRIMARY KEY,
    geolocation_zip_code_prefix INT          NOT NULL,
    geolocation_lat             DECIMAL(10,6),
    geolocation_lng             DECIMAL(10,6),
    geolocation_city            VARCHAR(100),
    geolocation_state           CHAR(2),
    INDEX idx_geo_zip (geolocation_zip_code_prefix)
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: customers
-- ============================================================
CREATE TABLE customers (
    customer_id                 VARCHAR(64) PRIMARY KEY,
    customer_unique_id          VARCHAR(64)  NOT NULL,
    customer_zip_code_prefix    INT,
    customer_city               VARCHAR(100),
    customer_state              CHAR(2),
    INDEX idx_cust_unique (customer_unique_id),
    INDEX idx_cust_state  (customer_state)
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: sellers
-- ============================================================
CREATE TABLE sellers (
    seller_id               VARCHAR(64) PRIMARY KEY,
    seller_zip_code_prefix  INT,
    seller_city             VARCHAR(100),
    seller_state            CHAR(2),
    INDEX idx_seller_state (seller_state)
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: products
-- ============================================================
CREATE TABLE products (
    product_id                   VARCHAR(64) PRIMARY KEY,
    product_category_name        VARCHAR(100),
    product_category_name_english VARCHAR(100),
    product_name_lenght          INT,
    product_description_lenght   INT,
    product_photos_qty           INT,
    product_weight_g             DECIMAL(10,2),
    product_length_cm            DECIMAL(10,2),
    product_height_cm            DECIMAL(10,2),
    product_width_cm             DECIMAL(10,2),
    INDEX idx_prod_category (product_category_name_english)
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: orders
-- ============================================================
CREATE TABLE orders (
    order_id                        VARCHAR(64) PRIMARY KEY,
    customer_id                     VARCHAR(64)  NOT NULL,
    order_status                    VARCHAR(30),
    order_purchase_timestamp        DATETIME,
    order_approved_at               DATETIME,
    order_delivered_carrier_date    DATETIME,
    order_delivered_customer_date   DATETIME,
    order_estimated_delivery_date   DATETIME,
    delivery_days                   INT,
    delay_days                      INT,
    is_delayed                      TINYINT(1) DEFAULT 0,
    INDEX idx_ord_customer   (customer_id),
    INDEX idx_ord_status     (order_status),
    INDEX idx_ord_purchase   (order_purchase_timestamp),
    CONSTRAINT fk_ord_customer FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: order_items
-- ============================================================
CREATE TABLE order_items (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    order_id        VARCHAR(64)   NOT NULL,
    order_item_id   INT           NOT NULL,
    product_id      VARCHAR(64),
    seller_id       VARCHAR(64),
    shipping_limit_date DATETIME,
    price           DECIMAL(10,2),
    freight_value   DECIMAL(10,2),
    total_value     DECIMAL(10,2),
    INDEX idx_oi_order   (order_id),
    INDEX idx_oi_product (product_id),
    INDEX idx_oi_seller  (seller_id),
    CONSTRAINT fk_oi_order   FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_oi_product FOREIGN KEY (product_id)
        REFERENCES products(product_id)
        ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_oi_seller  FOREIGN KEY (seller_id)
        REFERENCES sellers(seller_id)
        ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: order_payments
-- ============================================================
CREATE TABLE order_payments (
    id                      INT AUTO_INCREMENT PRIMARY KEY,
    order_id                VARCHAR(64)  NOT NULL,
    payment_sequential      INT,
    payment_type            VARCHAR(30),
    payment_installments    INT,
    payment_value           DECIMAL(10,2),
    INDEX idx_pay_order  (order_id),
    INDEX idx_pay_type   (payment_type),
    CONSTRAINT fk_pay_order FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: order_reviews
-- ============================================================
CREATE TABLE order_reviews (
    review_id               VARCHAR(64),
    order_id                VARCHAR(64)  NOT NULL,
    review_score            INT,
    review_comment_title    TEXT,
    review_comment_message  TEXT,
    review_creation_date    DATETIME,
    review_answer_timestamp DATETIME,
    PRIMARY KEY (review_id, order_id),
    INDEX idx_rev_order  (order_id),
    INDEX idx_rev_score  (review_score),
    CONSTRAINT fk_rev_order FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB;

