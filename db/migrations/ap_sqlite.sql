CREATE TABLE IF NOT EXISTS ap_suppliers (
    supplier_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    name TEXT NOT NULL,
    accounting_type TEXT NOT NULL,
    currency TEXT NOT NULL,
    informal INTEGER NOT NULL,
    ncf_prefix TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ap_documents (
    document_id TEXT PRIMARY KEY,
    supplier_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    document_type TEXT NOT NULL,
    sequence_number INTEGER NOT NULL,
    currency TEXT NOT NULL,
    amount TEXT NOT NULL,
    balance TEXT NOT NULL,
    credit_applied TEXT NOT NULL,
    small_adjusted TEXT NOT NULL,
    status TEXT NOT NULL,
    encf_code TEXT NOT NULL,
    dgii_status TEXT NOT NULL,
    payment_locked INTEGER NOT NULL,
    reversed INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ap_payment_requests (
    request_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    bank_request_id TEXT NOT NULL,
    amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ap_support_files (
    support_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    file_name TEXT NOT NULL,
    file_kind TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ap_audit_events (
    event_id TEXT PRIMARY KEY,
    process TEXT NOT NULL,
    action TEXT NOT NULL,
    context_json TEXT NOT NULL,
    happened_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ap_documents_company_branch ON ap_documents(company_id, branch_id);
CREATE INDEX IF NOT EXISTS idx_ap_documents_supplier ON ap_documents(supplier_id);
