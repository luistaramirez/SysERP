CREATE TABLE IF NOT EXISTS billing_documents (
    document_id CHAR(36) PRIMARY KEY,
    document_type VARCHAR(40) NOT NULL,
    sequence_number INT NOT NULL,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    customer_id VARCHAR(80) NOT NULL,
    seller_id VARCHAR(80) NOT NULL,
    route_group VARCHAR(80) NOT NULL,
    route_id VARCHAR(80) NOT NULL,
    zone VARCHAR(80) NOT NULL,
    customer_type VARCHAR(80) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    exchange_rate DECIMAL(18,2) NOT NULL,
    subtotal DECIMAL(18,2) NOT NULL,
    total DECIMAL(18,2) NOT NULL,
    installment_count INT NOT NULL,
    installment_amount DECIMAL(18,2) NOT NULL,
    status VARCHAR(30) NOT NULL,
    ncf_type VARCHAR(20) NOT NULL,
    encf_code VARCHAR(40) NOT NULL,
    dgii_status VARCHAR(20) NOT NULL,
    print_count INT NOT NULL,
    email_sent TINYINT(1) NOT NULL DEFAULT 0,
    lines_json JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS billing_price_lists (
    list_id CHAR(36) PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    name VARCHAR(120) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    active TINYINT(1) NOT NULL DEFAULT 1,
    items_json JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS billing_carriers (
    carrier_id CHAR(36) PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    name VARCHAR(120) NOT NULL,
    vehicle_plate VARCHAR(20) NOT NULL,
    vehicle_type VARCHAR(40) NOT NULL,
    active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS billing_customer_loyalty (
    customer_id VARCHAR(80) PRIMARY KEY,
    points DECIMAL(18,2) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS billing_audit_events (
    event_id CHAR(36) PRIMARY KEY,
    process VARCHAR(80) NOT NULL,
    action VARCHAR(80) NOT NULL,
    context_json JSON NOT NULL,
    happened_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE INDEX idx_billing_documents_company_branch ON billing_documents(company_id, branch_id);
CREATE INDEX idx_billing_documents_customer ON billing_documents(customer_id);
