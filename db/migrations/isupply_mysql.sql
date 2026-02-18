CREATE TABLE IF NOT EXISTS is_products (
    product_id CHAR(36) PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    sku VARCHAR(80) NOT NULL,
    name VARCHAR(255) NOT NULL,
    product_type VARCHAR(30) NOT NULL,
    accounting_type VARCHAR(50) NOT NULL,
    product_group VARCHAR(80) NOT NULL,
    line VARCHAR(80) NOT NULL,
    subline VARCHAR(80) NOT NULL,
    serial_tracking TINYINT(1) NOT NULL DEFAULT 0,
    packages_json JSON NOT NULL,
    combo_items_json JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS is_movements (
    movement_id CHAR(36) PRIMARY KEY,
    document_type VARCHAR(40) NOT NULL,
    sequence_number INT NOT NULL,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    product_id CHAR(36) NOT NULL,
    warehouse_id VARCHAR(80) NOT NULL,
    movement_type VARCHAR(40) NOT NULL,
    quantity DECIMAL(18,2) NOT NULL,
    serial_number VARCHAR(120) NOT NULL,
    reference_document_id VARCHAR(120) NOT NULL,
    reference_encf VARCHAR(120) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    unit_cost DECIMAL(18,2) NOT NULL,
    happened_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_is_movements_product FOREIGN KEY (product_id) REFERENCES is_products(product_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS is_physical_counts (
    session_id CHAR(36) PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    warehouse_id VARCHAR(80) NOT NULL,
    rows_json JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS is_stock_snapshots (
    product_id CHAR(36) NOT NULL,
    warehouse_id VARCHAR(80) NOT NULL,
    quantity DECIMAL(18,2) NOT NULL,
    PRIMARY KEY(product_id, warehouse_id),
    CONSTRAINT fk_is_stock_product FOREIGN KEY (product_id) REFERENCES is_products(product_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS is_encf_transmissions (
    transmission_id CHAR(36) PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    transmission_type VARCHAR(40) NOT NULL,
    reference_document_id VARCHAR(120) NOT NULL,
    encf_code VARCHAR(120) NOT NULL,
    dgii_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS is_audit_events (
    event_id CHAR(36) PRIMARY KEY,
    process VARCHAR(80) NOT NULL,
    action VARCHAR(80) NOT NULL,
    context_json JSON NOT NULL,
    happened_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE INDEX idx_is_products_company_branch ON is_products(company_id, branch_id);
CREATE INDEX idx_is_movements_product ON is_movements(product_id);
CREATE INDEX idx_is_movements_company_branch ON is_movements(company_id, branch_id);
