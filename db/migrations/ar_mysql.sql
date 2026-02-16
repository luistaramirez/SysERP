CREATE TABLE IF NOT EXISTS ar_route_assignments (
    customer_id VARCHAR(80) PRIMARY KEY,
    seller_id VARCHAR(80) NOT NULL,
    route_group VARCHAR(80) NOT NULL,
    route_id VARCHAR(80) NOT NULL,
    visit_day VARCHAR(20) NOT NULL,
    visit_order INT NOT NULL,
    zone VARCHAR(80) NOT NULL,
    customer_type VARCHAR(50) NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ar_documents (
    document_id CHAR(36) PRIMARY KEY,
    document_type VARCHAR(30) NOT NULL,
    sequence_number INT NOT NULL,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    customer_id VARCHAR(80) NOT NULL,
    seller_id VARCHAR(80) NOT NULL,
    route_id VARCHAR(80) NOT NULL,
    customer_type VARCHAR(50) NOT NULL,
    zone VARCHAR(80) NOT NULL,
    issue_date DATE NOT NULL,
    due_date DATE NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    outstanding_amount DECIMAL(18, 2) NOT NULL,
    status VARCHAR(30) NOT NULL,
    fiscal_code VARCHAR(40) NOT NULL,
    notes TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ar_receipts (
    receipt_id CHAR(36) PRIMARY KEY,
    customer_id VARCHAR(80) NOT NULL,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    document_id CHAR(36) NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    payment_method VARCHAR(30) NOT NULL,
    bank_deposit_id CHAR(36) NULL,
    collector_id VARCHAR(80) NOT NULL,
    happened_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ar_receipts_document FOREIGN KEY (document_id) REFERENCES ar_documents(document_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ar_future_checks (
    check_id CHAR(36) PRIMARY KEY,
    customer_id VARCHAR(80) NOT NULL,
    document_id CHAR(36) NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    check_number VARCHAR(80) NOT NULL,
    due_on DATE NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ar_future_checks_document FOREIGN KEY (document_id) REFERENCES ar_documents(document_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ar_bounced_checks (
    check_id CHAR(36) NOT NULL,
    document_id CHAR(36) NOT NULL,
    customer_id VARCHAR(80) NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    reason TEXT NOT NULL,
    happened_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ar_bounced_checks_check FOREIGN KEY (check_id) REFERENCES ar_future_checks(check_id),
    CONSTRAINT fk_ar_bounced_checks_document FOREIGN KEY (document_id) REFERENCES ar_documents(document_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ar_scheduled_billing (
    schedule_id CHAR(36) PRIMARY KEY,
    customer_id VARCHAR(80) NOT NULL,
    period VARCHAR(20) NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    next_run_on DATE NOT NULL,
    active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ar_customer_credit (
    customer_id VARCHAR(80) PRIMARY KEY,
    amount DECIMAL(18, 2) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ar_collector_documents (
    collector_id VARCHAR(80) NOT NULL,
    document_id CHAR(36) NOT NULL,
    PRIMARY KEY (collector_id, document_id),
    CONSTRAINT fk_ar_collector_documents_document FOREIGN KEY (document_id) REFERENCES ar_documents(document_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ar_audit_events (
    event_id CHAR(36) PRIMARY KEY,
    process VARCHAR(80) NOT NULL,
    action VARCHAR(80) NOT NULL,
    context_json JSON NOT NULL,
    happened_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE INDEX idx_ar_documents_customer ON ar_documents(customer_id);
CREATE INDEX idx_ar_documents_company_branch ON ar_documents(company_id, branch_id);
CREATE INDEX idx_ar_receipts_document ON ar_receipts(document_id);
CREATE INDEX idx_ar_future_checks_document ON ar_future_checks(document_id);
