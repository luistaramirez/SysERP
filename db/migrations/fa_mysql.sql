CREATE TABLE IF NOT EXISTS fa_assets (
    asset_id CHAR(36) PRIMARY KEY,
    document_type VARCHAR(40) NOT NULL,
    sequence_number INT NOT NULL,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    asset_code VARCHAR(80) NOT NULL,
    name VARCHAR(255) NOT NULL,
    accounting_type VARCHAR(80) NOT NULL,
    category VARCHAR(80) NOT NULL,
    department VARCHAR(80) NOT NULL,
    responsible VARCHAR(80) NOT NULL,
    depreciation_method VARCHAR(40) NOT NULL,
    useful_life_months INT NOT NULL,
    purchase_amount DECIMAL(18, 2) NOT NULL,
    residual_value DECIMAL(18, 2) NOT NULL,
    accumulated_depreciation DECIMAL(18, 2) NOT NULL,
    net_book_value DECIMAL(18, 2) NOT NULL,
    status VARCHAR(40) NOT NULL,
    in_inventory TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fa_movements (
    movement_id CHAR(36) PRIMARY KEY,
    asset_id CHAR(36) NOT NULL,
    movement_type VARCHAR(40) NOT NULL,
    sequence_number INT NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    reason TEXT NOT NULL,
    department VARCHAR(80) NOT NULL,
    responsible VARCHAR(80) NOT NULL,
    happened_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_fa_movement_asset FOREIGN KEY (asset_id) REFERENCES fa_assets(asset_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fa_deferred_expenses (
    deferred_id CHAR(36) PRIMARY KEY,
    company_id VARCHAR(80) NOT NULL,
    branch_id VARCHAR(80) NOT NULL,
    document_type VARCHAR(40) NOT NULL,
    sequence_number INT NOT NULL,
    expense_code VARCHAR(80) NOT NULL,
    description TEXT NOT NULL,
    total_amount DECIMAL(18, 2) NOT NULL,
    monthly_amortization DECIMAL(18, 2) NOT NULL,
    start_date DATE NOT NULL,
    months INT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fa_audit_events (
    event_id CHAR(36) PRIMARY KEY,
    process VARCHAR(80) NOT NULL,
    action VARCHAR(80) NOT NULL,
    context_json JSON NOT NULL,
    happened_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE INDEX idx_fa_assets_company_branch ON fa_assets(company_id, branch_id);
CREATE INDEX idx_fa_movements_asset_id ON fa_movements(asset_id);
