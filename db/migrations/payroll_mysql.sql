CREATE TABLE IF NOT EXISTS payroll_runs (
    run_id CHAR(36) PRIMARY KEY,
    employee_id VARCHAR(80) NOT NULL,
    period_type VARCHAR(30) NOT NULL,
    gross_pay DECIMAL(18, 2) NOT NULL,
    net_pay DECIMAL(18, 2) NOT NULL,
    currency VARCHAR(10) NOT NULL,
    metadata_json JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payroll_receipts (
    receipt_id CHAR(36) PRIMARY KEY,
    run_id CHAR(36) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    output_format VARCHAR(20) NOT NULL,
    mime_type VARCHAR(120) NOT NULL,
    content LONGBLOB NOT NULL,
    sha256 VARCHAR(64) NOT NULL,
    signature VARCHAR(128) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payroll_receipts_run FOREIGN KEY (run_id) REFERENCES payroll_runs(run_id)
) ENGINE=InnoDB;

CREATE INDEX idx_payroll_runs_employee_id ON payroll_runs(employee_id);
CREATE INDEX idx_payroll_receipts_run_id ON payroll_receipts(run_id);
