CREATE TABLE IF NOT EXISTS ap_suppliers (
    supplier_id UUID PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    name VARCHAR(255) NOT NULL,
    accounting_type VARCHAR(80) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    informal BOOLEAN NOT NULL DEFAULT FALSE,
    ncf_prefix VARCHAR(20) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ap_documents (
    document_id UUID PRIMARY KEY,
    supplier_id UUID NOT NULL REFERENCES ap_suppliers(supplier_id),
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    document_type VARCHAR(40) NOT NULL,
    sequence_number INTEGER NOT NULL,
    currency VARCHAR(10) NOT NULL,
    amount NUMERIC(18,2) NOT NULL,
    balance NUMERIC(18,2) NOT NULL,
    credit_applied NUMERIC(18,2) NOT NULL DEFAULT 0,
    small_adjusted NUMERIC(18,2) NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL,
    encf_code VARCHAR(120) NOT NULL DEFAULT '',
    dgii_status VARCHAR(20) NOT NULL,
    payment_locked BOOLEAN NOT NULL DEFAULT FALSE,
    reversed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ap_payment_requests (
    request_id UUID PRIMARY KEY,
    document_id UUID NOT NULL REFERENCES ap_documents(document_id),
    bank_request_id VARCHAR(80) NOT NULL,
    amount NUMERIC(18,2) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ap_support_files (
    support_id UUID PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    document_id UUID NOT NULL REFERENCES ap_documents(document_id),
    file_name VARCHAR(255) NOT NULL,
    file_kind VARCHAR(60) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ap_audit_events (
    event_id UUID PRIMARY KEY,
    process VARCHAR(80) NOT NULL,
    action VARCHAR(80) NOT NULL,
    context_json JSONB NOT NULL,
    happened_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ap_documents_company_branch ON ap_documents(company_id, branch_id);
CREATE INDEX IF NOT EXISTS idx_ap_documents_supplier ON ap_documents(supplier_id);
