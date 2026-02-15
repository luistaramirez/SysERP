CREATE TABLE IF NOT EXISTS payroll_runs (
    run_id TEXT PRIMARY KEY,
    employee_id TEXT NOT NULL,
    period_type TEXT NOT NULL,
    gross_pay TEXT NOT NULL,
    net_pay TEXT NOT NULL,
    currency TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS payroll_receipts (
    receipt_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    file_name TEXT NOT NULL,
    output_format TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    content BLOB NOT NULL,
    sha256 TEXT NOT NULL,
    signature TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(run_id) REFERENCES payroll_runs(run_id)
);
