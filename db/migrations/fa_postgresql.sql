CREATE TABLE IF NOT EXISTS fa_assets (
    asset_id UUID PRIMARY KEY,
    document_type VARCHAR(40) NOT NULL,
    sequence_number INTEGER NOT NULL,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    asset_code VARCHAR(80) NOT NULL,
    name VARCHAR(255) NOT NULL,
    accounting_type VARCHAR(80) NOT NULL,
    category VARCHAR(80) NOT NULL,
    department VARCHAR(80) NOT NULL,
    responsible VARCHAR(80) NOT NULL,
    depreciation_method VARCHAR(40) NOT NULL,
    useful_life_months INTEGER NOT NULL,
    purchase_amount NUMERIC(18, 2) NOT NULL,
    residual_value NUMERIC(18, 2) NOT NULL,
    accumulated_depreciation NUMERIC(18, 2) NOT NULL,
    net_book_value NUMERIC(18, 2) NOT NULL,
    status VARCHAR(40) NOT NULL,
    in_inventory BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fa_movements (
    movement_id UUID PRIMARY KEY,
    asset_id UUID NOT NULL REFERENCES fa_assets(asset_id),
    movement_type VARCHAR(40) NOT NULL,
    sequence_number INTEGER NOT NULL,
    amount NUMERIC(18, 2) NOT NULL,
    reason TEXT NOT NULL,
    department VARCHAR(80) NOT NULL,
    responsible VARCHAR(80) NOT NULL,
    happened_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fa_deferred_expenses (
    deferred_id UUID PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    document_type VARCHAR(40) NOT NULL,
    sequence_number INTEGER NOT NULL,
    expense_code VARCHAR(80) NOT NULL,
    description TEXT NOT NULL,
    total_amount NUMERIC(18, 2) NOT NULL,
    monthly_amortization NUMERIC(18, 2) NOT NULL,
    start_date DATE NOT NULL,
    months INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fa_audit_events (
    event_id UUID PRIMARY KEY,
    process VARCHAR(80) NOT NULL,
    action VARCHAR(80) NOT NULL,
    context_json JSONB NOT NULL,
    happened_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_fa_assets_company_branch ON fa_assets(company_id, branch_id);
CREATE INDEX IF NOT EXISTS idx_fa_movements_asset_id ON fa_movements(asset_id);
