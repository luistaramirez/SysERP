CREATE TABLE IF NOT EXISTS is_products (
    product_id UUID PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    sku VARCHAR(80) NOT NULL,
    name VARCHAR(255) NOT NULL,
    product_type VARCHAR(30) NOT NULL,
    accounting_type VARCHAR(50) NOT NULL,
    product_group VARCHAR(80) NOT NULL,
    line VARCHAR(80) NOT NULL,
    subline VARCHAR(80) NOT NULL,
    serial_tracking BOOLEAN NOT NULL DEFAULT FALSE,
    packages_json JSONB NOT NULL,
    combo_items_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS is_movements (
    movement_id UUID PRIMARY KEY,
    document_type VARCHAR(40) NOT NULL,
    sequence_number INTEGER NOT NULL,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    product_id UUID NOT NULL REFERENCES is_products(product_id),
    warehouse_id VARCHAR(80) NOT NULL,
    movement_type VARCHAR(40) NOT NULL,
    quantity NUMERIC(18,2) NOT NULL,
    serial_number VARCHAR(120) NOT NULL,
    reference_document_id VARCHAR(120) NOT NULL,
    reference_encf VARCHAR(120) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    unit_cost NUMERIC(18,2) NOT NULL,
    happened_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS is_physical_counts (
    session_id UUID PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    warehouse_id VARCHAR(80) NOT NULL,
    rows_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS is_stock_snapshots (
    product_id UUID NOT NULL REFERENCES is_products(product_id),
    warehouse_id VARCHAR(80) NOT NULL,
    quantity NUMERIC(18,2) NOT NULL,
    PRIMARY KEY(product_id, warehouse_id)
);

CREATE TABLE IF NOT EXISTS is_encf_transmissions (
    transmission_id UUID PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    transmission_type VARCHAR(40) NOT NULL,
    reference_document_id VARCHAR(120) NOT NULL,
    encf_code VARCHAR(120) NOT NULL,
    dgii_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS is_audit_events (
    event_id UUID PRIMARY KEY,
    process VARCHAR(80) NOT NULL,
    action VARCHAR(80) NOT NULL,
    context_json JSONB NOT NULL,
    happened_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_is_products_company_branch ON is_products(company_id, branch_id);
CREATE INDEX IF NOT EXISTS idx_is_movements_product ON is_movements(product_id);
CREATE INDEX IF NOT EXISTS idx_is_movements_company_branch ON is_movements(company_id, branch_id);
