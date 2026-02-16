CREATE TABLE IF NOT EXISTS ar_route_assignments (
    customer_id TEXT PRIMARY KEY,
    seller_id TEXT NOT NULL,
    route_group TEXT NOT NULL,
    route_id TEXT NOT NULL,
    visit_day TEXT NOT NULL,
    visit_order INTEGER NOT NULL,
    zone TEXT NOT NULL,
    customer_type TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ar_documents (
    document_id TEXT PRIMARY KEY,
    document_type TEXT NOT NULL,
    sequence_number INTEGER NOT NULL,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    seller_id TEXT NOT NULL,
    route_id TEXT NOT NULL,
    customer_type TEXT NOT NULL,
    zone TEXT NOT NULL,
    issue_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    amount TEXT NOT NULL,
    outstanding_amount TEXT NOT NULL,
    status TEXT NOT NULL,
    fiscal_code TEXT NOT NULL,
    notes TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ar_receipts (
    receipt_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    amount TEXT NOT NULL,
    payment_method TEXT NOT NULL,
    bank_deposit_id TEXT,
    collector_id TEXT NOT NULL,
    happened_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ar_future_checks (
    check_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    amount TEXT NOT NULL,
    check_number TEXT NOT NULL,
    due_on TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ar_bounced_checks (
    check_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    amount TEXT NOT NULL,
    reason TEXT NOT NULL,
    happened_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ar_scheduled_billing (
    schedule_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    period TEXT NOT NULL,
    amount TEXT NOT NULL,
    next_run_on TEXT NOT NULL,
    active INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ar_customer_credit (
    customer_id TEXT PRIMARY KEY,
    amount TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ar_collector_documents (
    collector_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    PRIMARY KEY (collector_id, document_id)
);

CREATE TABLE IF NOT EXISTS ar_audit_events (
    event_id TEXT PRIMARY KEY,
    process TEXT NOT NULL,
    action TEXT NOT NULL,
    context_json TEXT NOT NULL,
    happened_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ar_documents_customer ON ar_documents(customer_id);
CREATE INDEX IF NOT EXISTS idx_ar_documents_company_branch ON ar_documents(company_id, branch_id);
CREATE INDEX IF NOT EXISTS idx_ar_receipts_document ON ar_receipts(document_id);
CREATE INDEX IF NOT EXISTS idx_ar_future_checks_document ON ar_future_checks(document_id);
