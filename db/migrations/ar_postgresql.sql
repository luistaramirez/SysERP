CREATE TABLE IF NOT EXISTS ar_route_assignments (
    customer_id VARCHAR(80) PRIMARY KEY,
    seller_id VARCHAR(80) NOT NULL,
    route_group VARCHAR(80) NOT NULL,
    route_id VARCHAR(80) NOT NULL,
    visit_day VARCHAR(20) NOT NULL,
    visit_order INTEGER NOT NULL,
    zone VARCHAR(80) NOT NULL,
    customer_type VARCHAR(50) NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ar_documents (
    document_id UUID PRIMARY KEY,
    document_type VARCHAR(30) NOT NULL,
    sequence_number INTEGER NOT NULL,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    customer_id VARCHAR(80) NOT NULL,
    seller_id VARCHAR(80) NOT NULL,
    route_id VARCHAR(80) NOT NULL,
    customer_type VARCHAR(50) NOT NULL,
    zone VARCHAR(80) NOT NULL,
    issue_date DATE NOT NULL,
    due_date DATE NOT NULL,
    amount NUMERIC(18, 2) NOT NULL,
    outstanding_amount NUMERIC(18, 2) NOT NULL,
    status VARCHAR(30) NOT NULL,
    fiscal_code VARCHAR(40) NOT NULL,
    notes TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ar_receipts (
    receipt_id UUID PRIMARY KEY,
    customer_id VARCHAR(80) NOT NULL,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    document_id UUID NOT NULL REFERENCES ar_documents(document_id),
    amount NUMERIC(18, 2) NOT NULL,
    payment_method VARCHAR(30) NOT NULL,
    bank_deposit_id UUID,
    collector_id VARCHAR(80) NOT NULL,
    happened_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ar_future_checks (
    check_id UUID PRIMARY KEY,
    customer_id VARCHAR(80) NOT NULL,
    document_id UUID NOT NULL REFERENCES ar_documents(document_id),
    amount NUMERIC(18, 2) NOT NULL,
    check_number VARCHAR(80) NOT NULL,
    due_on DATE NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ar_bounced_checks (
    check_id UUID NOT NULL REFERENCES ar_future_checks(check_id),
    document_id UUID NOT NULL REFERENCES ar_documents(document_id),
    customer_id VARCHAR(80) NOT NULL,
    amount NUMERIC(18, 2) NOT NULL,
    reason TEXT NOT NULL,
    happened_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ar_scheduled_billing (
    schedule_id UUID PRIMARY KEY,
    customer_id VARCHAR(80) NOT NULL,
    period VARCHAR(20) NOT NULL,
    amount NUMERIC(18, 2) NOT NULL,
    next_run_on DATE NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ar_customer_credit (
    customer_id VARCHAR(80) PRIMARY KEY,
    amount NUMERIC(18, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS ar_collector_documents (
    collector_id VARCHAR(80) NOT NULL,
    document_id UUID NOT NULL REFERENCES ar_documents(document_id),
    PRIMARY KEY (collector_id, document_id)
);

CREATE TABLE IF NOT EXISTS ar_audit_events (
    event_id UUID PRIMARY KEY,
    process VARCHAR(80) NOT NULL,
    action VARCHAR(80) NOT NULL,
    context_json JSONB NOT NULL,
    happened_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ar_documents_customer ON ar_documents(customer_id);
CREATE INDEX IF NOT EXISTS idx_ar_documents_company_branch ON ar_documents(company_id, branch_id);
CREATE INDEX IF NOT EXISTS idx_ar_receipts_document ON ar_receipts(document_id);
CREATE INDEX IF NOT EXISTS idx_ar_future_checks_document ON ar_future_checks(document_id);
