CREATE TABLE IF NOT EXISTS ap_suppliers (
    supplier_id CHAR(36) PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    name VARCHAR(255) NOT NULL,
    accounting_type VARCHAR(80) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    informal TINYINT(1) NOT NULL DEFAULT 0,
    ncf_prefix VARCHAR(20) NOT NULL DEFAULT '',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ap_documents (
    document_id CHAR(36) PRIMARY KEY,
    supplier_id CHAR(36) NOT NULL,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    document_type VARCHAR(40) NOT NULL,
    sequence_number INT NOT NULL,
    currency VARCHAR(10) NOT NULL,
    amount DECIMAL(18,2) NOT NULL,
    balance DECIMAL(18,2) NOT NULL,
    credit_applied DECIMAL(18,2) NOT NULL DEFAULT 0,
    small_adjusted DECIMAL(18,2) NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL,
    encf_code VARCHAR(120) NOT NULL DEFAULT '',
    dgii_status VARCHAR(20) NOT NULL,
    payment_locked TINYINT(1) NOT NULL DEFAULT 0,
    reversed TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ap_documents_supplier FOREIGN KEY (supplier_id) REFERENCES ap_suppliers(supplier_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ap_payment_requests (
    request_id CHAR(36) PRIMARY KEY,
    document_id CHAR(36) NOT NULL,
    bank_request_id VARCHAR(80) NOT NULL,
    amount DECIMAL(18,2) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ap_payment_document FOREIGN KEY (document_id) REFERENCES ap_documents(document_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ap_support_files (
    support_id CHAR(36) PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    document_id CHAR(36) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_kind VARCHAR(60) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ap_support_document FOREIGN KEY (document_id) REFERENCES ap_documents(document_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ap_audit_events (
    event_id CHAR(36) PRIMARY KEY,
    process VARCHAR(80) NOT NULL,
    action VARCHAR(80) NOT NULL,
    context_json JSON NOT NULL,
    happened_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE INDEX idx_ap_documents_company_branch ON ap_documents(company_id, branch_id);
CREATE INDEX idx_ap_documents_supplier ON ap_documents(supplier_id);
