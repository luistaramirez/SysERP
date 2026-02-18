CREATE TABLE IF NOT EXISTS is_products (
    product_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    sku TEXT NOT NULL,
    name TEXT NOT NULL,
    product_type TEXT NOT NULL,
    accounting_type TEXT NOT NULL,
    product_group TEXT NOT NULL,
    line TEXT NOT NULL,
    subline TEXT NOT NULL,
    serial_tracking INTEGER NOT NULL,
    packages_json TEXT NOT NULL,
    combo_items_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS is_movements (
    movement_id TEXT PRIMARY KEY,
    document_type TEXT NOT NULL,
    sequence_number INTEGER NOT NULL,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    product_id TEXT NOT NULL,
    warehouse_id TEXT NOT NULL,
    movement_type TEXT NOT NULL,
    quantity TEXT NOT NULL,
    serial_number TEXT NOT NULL,
    reference_document_id TEXT NOT NULL,
    reference_encf TEXT NOT NULL,
    currency TEXT NOT NULL,
    unit_cost TEXT NOT NULL,
    happened_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS is_physical_counts (
    session_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    warehouse_id TEXT NOT NULL,
    rows_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS is_stock_snapshots (
    product_id TEXT NOT NULL,
    warehouse_id TEXT NOT NULL,
    quantity TEXT NOT NULL,
    PRIMARY KEY(product_id, warehouse_id)
);

CREATE TABLE IF NOT EXISTS is_encf_transmissions (
    transmission_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    transmission_type TEXT NOT NULL,
    reference_document_id TEXT NOT NULL,
    encf_code TEXT NOT NULL,
    dgii_status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS is_audit_events (
    event_id TEXT PRIMARY KEY,
    process TEXT NOT NULL,
    action TEXT NOT NULL,
    context_json TEXT NOT NULL,
    happened_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_is_products_company_branch ON is_products(company_id, branch_id);
CREATE INDEX IF NOT EXISTS idx_is_movements_product ON is_movements(product_id);
CREATE INDEX IF NOT EXISTS idx_is_movements_company_branch ON is_movements(company_id, branch_id);
