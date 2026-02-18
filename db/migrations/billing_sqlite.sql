CREATE TABLE IF NOT EXISTS billing_documents (
    document_id TEXT PRIMARY KEY,
    document_type TEXT NOT NULL,
    sequence_number INTEGER NOT NULL,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    seller_id TEXT NOT NULL,
    route_group TEXT NOT NULL,
    route_id TEXT NOT NULL,
    zone TEXT NOT NULL,
    customer_type TEXT NOT NULL,
    currency TEXT NOT NULL,
    exchange_rate TEXT NOT NULL,
    subtotal TEXT NOT NULL,
    total TEXT NOT NULL,
    installment_count INTEGER NOT NULL,
    installment_amount TEXT NOT NULL,
    status TEXT NOT NULL,
    ncf_type TEXT NOT NULL,
    encf_code TEXT NOT NULL,
    dgii_status TEXT NOT NULL,
    print_count INTEGER NOT NULL,
    email_sent INTEGER NOT NULL,
    lines_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS billing_price_lists (
    list_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    name TEXT NOT NULL,
    currency TEXT NOT NULL,
    active INTEGER NOT NULL,
    items_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS billing_carriers (
    carrier_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    name TEXT NOT NULL,
    vehicle_plate TEXT NOT NULL,
    vehicle_type TEXT NOT NULL,
    active INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS billing_customer_loyalty (
    customer_id TEXT PRIMARY KEY,
    points TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS billing_audit_events (
    event_id TEXT PRIMARY KEY,
    process TEXT NOT NULL,
    action TEXT NOT NULL,
    context_json TEXT NOT NULL,
    happened_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_billing_documents_company_branch ON billing_documents(company_id, branch_id);
CREATE INDEX IF NOT EXISTS idx_billing_documents_customer ON billing_documents(customer_id);
