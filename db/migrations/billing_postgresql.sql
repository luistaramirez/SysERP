CREATE TABLE IF NOT EXISTS billing_documents (
    document_id UUID PRIMARY KEY,
    document_type VARCHAR(40) NOT NULL,
    sequence_number INTEGER NOT NULL,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    customer_id VARCHAR(80) NOT NULL,
    seller_id VARCHAR(80) NOT NULL,
    route_group VARCHAR(80) NOT NULL,
    route_id VARCHAR(80) NOT NULL,
    zone VARCHAR(80) NOT NULL,
    customer_type VARCHAR(80) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    exchange_rate NUMERIC(18,2) NOT NULL,
    subtotal NUMERIC(18,2) NOT NULL,
    total NUMERIC(18,2) NOT NULL,
    installment_count INTEGER NOT NULL,
    installment_amount NUMERIC(18,2) NOT NULL,
    status VARCHAR(30) NOT NULL,
    ncf_type VARCHAR(20) NOT NULL,
    encf_code VARCHAR(40) NOT NULL,
    dgii_status VARCHAR(20) NOT NULL,
    print_count INTEGER NOT NULL,
    email_sent BOOLEAN NOT NULL DEFAULT FALSE,
    lines_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS billing_price_lists (
    list_id UUID PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    name VARCHAR(120) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    items_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS billing_carriers (
    carrier_id UUID PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    name VARCHAR(120) NOT NULL,
    vehicle_plate VARCHAR(20) NOT NULL,
    vehicle_type VARCHAR(40) NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS billing_customer_loyalty (
    customer_id VARCHAR(80) PRIMARY KEY,
    points NUMERIC(18,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS billing_audit_events (
    event_id UUID PRIMARY KEY,
    process VARCHAR(80) NOT NULL,
    action VARCHAR(80) NOT NULL,
    context_json JSONB NOT NULL,
    happened_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_billing_documents_company_branch ON billing_documents(company_id, branch_id);
CREATE INDEX IF NOT EXISTS idx_billing_documents_customer ON billing_documents(customer_id);
