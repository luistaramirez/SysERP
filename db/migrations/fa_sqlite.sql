CREATE TABLE IF NOT EXISTS fa_assets (
    asset_id TEXT PRIMARY KEY,
    document_type TEXT NOT NULL,
    sequence_number INTEGER NOT NULL,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    asset_code TEXT NOT NULL,
    name TEXT NOT NULL,
    accounting_type TEXT NOT NULL,
    category TEXT NOT NULL,
    department TEXT NOT NULL,
    responsible TEXT NOT NULL,
    depreciation_method TEXT NOT NULL,
    useful_life_months INTEGER NOT NULL,
    purchase_amount TEXT NOT NULL,
    residual_value TEXT NOT NULL,
    accumulated_depreciation TEXT NOT NULL,
    net_book_value TEXT NOT NULL,
    status TEXT NOT NULL,
    in_inventory INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fa_movements (
    movement_id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL,
    movement_type TEXT NOT NULL,
    sequence_number INTEGER NOT NULL,
    amount TEXT NOT NULL,
    reason TEXT NOT NULL,
    department TEXT NOT NULL,
    responsible TEXT NOT NULL,
    happened_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fa_deferred_expenses (
    deferred_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    document_type TEXT NOT NULL,
    sequence_number INTEGER NOT NULL,
    expense_code TEXT NOT NULL,
    description TEXT NOT NULL,
    total_amount TEXT NOT NULL,
    monthly_amortization TEXT NOT NULL,
    start_date TEXT NOT NULL,
    months INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fa_audit_events (
    event_id TEXT PRIMARY KEY,
    process TEXT NOT NULL,
    action TEXT NOT NULL,
    context_json TEXT NOT NULL,
    happened_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_fa_assets_company_branch ON fa_assets(company_id, branch_id);
CREATE INDEX IF NOT EXISTS idx_fa_movements_asset_id ON fa_movements(asset_id);
