CREATE TABLE IF NOT EXISTS payroll_runs (
    run_id UUID PRIMARY KEY,
    employee_id VARCHAR(80) NOT NULL,
    period_type VARCHAR(30) NOT NULL,
    gross_pay NUMERIC(18, 2) NOT NULL,
    net_pay NUMERIC(18, 2) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    metadata_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS payroll_receipts (
    receipt_id UUID PRIMARY KEY,
    run_id UUID NOT NULL REFERENCES payroll_runs(run_id),
    file_name VARCHAR(255) NOT NULL,
    output_format VARCHAR(20) NOT NULL,
    mime_type VARCHAR(120) NOT NULL,
    content BYTEA NOT NULL,
    sha256 VARCHAR(64) NOT NULL,
    signature VARCHAR(128) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_payroll_runs_employee_id ON payroll_runs(employee_id);
CREATE INDEX IF NOT EXISTS idx_payroll_receipts_run_id ON payroll_receipts(run_id);
