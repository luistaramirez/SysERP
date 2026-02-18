from __future__ import annotations

import sqlite3
from typing import Protocol, runtime_checkable


@runtime_checkable
class ApRepository(Protocol):
    """Contrato del repositorio de cuentas por pagar."""

    def init_schema(self) -> None: ...
    def load_state(self) -> dict[str, object]: ...
    def upsert_supplier(self, record: dict[str, object]) -> None: ...
    def upsert_document(self, record: dict[str, object]) -> None: ...
    def add_payment_request(self, record: dict[str, object]) -> None: ...
    def add_support_file(self, record: dict[str, object]) -> None: ...
    def add_audit_event(self, record: dict[str, object]) -> None: ...


class SQLiteAccountsPayableRepository:
    """Persistencia SQLite para Cuentas por Pagar."""

    def __init__(self, db_path: str = "syserp_ap.db") -> None:
        self.db_path = db_path

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ap_suppliers (
                    supplier_id TEXT PRIMARY KEY,
                    company_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    accounting_type TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    informal INTEGER NOT NULL,
                    ncf_prefix TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ap_documents (
                    document_id TEXT PRIMARY KEY,
                    supplier_id TEXT NOT NULL,
                    company_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    document_type TEXT NOT NULL,
                    sequence_number INTEGER NOT NULL,
                    currency TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    balance TEXT NOT NULL,
                    credit_applied TEXT NOT NULL,
                    small_adjusted TEXT NOT NULL,
                    status TEXT NOT NULL,
                    encf_code TEXT NOT NULL,
                    dgii_status TEXT NOT NULL,
                    payment_locked INTEGER NOT NULL,
                    reversed INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ap_payment_requests (
                    request_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    bank_request_id TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ap_support_files (
                    support_id TEXT PRIMARY KEY,
                    company_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    file_name TEXT NOT NULL,
                    file_kind TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ap_audit_events (
                    event_id TEXT PRIMARY KEY,
                    process TEXT NOT NULL,
                    action TEXT NOT NULL,
                    context_json TEXT NOT NULL,
                    happened_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_ap_documents_company_branch ON ap_documents(company_id, branch_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_ap_documents_supplier ON ap_documents(supplier_id)"
            )
            conn.commit()

    def load_state(self) -> dict[str, object]:
        with self._connect() as conn:
            suppliers = conn.execute("SELECT * FROM ap_suppliers ORDER BY created_at ASC").fetchall()
            documents = conn.execute("SELECT * FROM ap_documents ORDER BY created_at ASC").fetchall()
            payments = conn.execute(
                "SELECT * FROM ap_payment_requests ORDER BY created_at ASC"
            ).fetchall()
            supports = conn.execute("SELECT * FROM ap_support_files ORDER BY created_at ASC").fetchall()
            audits = conn.execute("SELECT * FROM ap_audit_events ORDER BY happened_at ASC").fetchall()
        return {
            "suppliers": [dict(row) for row in suppliers],
            "documents": [dict(row) for row in documents],
            "payments": [dict(row) for row in payments],
            "supports": [dict(row) for row in supports],
            "audits": [dict(row) for row in audits],
        }

    def upsert_supplier(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ap_suppliers (
                    supplier_id, company_id, branch_id, name, accounting_type, currency, informal, ncf_prefix, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(supplier_id) DO UPDATE SET
                    name = excluded.name,
                    accounting_type = excluded.accounting_type,
                    currency = excluded.currency,
                    informal = excluded.informal,
                    ncf_prefix = excluded.ncf_prefix
                """,
                (
                    record["supplier_id"],
                    record["company_id"],
                    record["branch_id"],
                    record["name"],
                    record["accounting_type"],
                    record["currency"],
                    1 if bool(record["informal"]) else 0,
                    record["ncf_prefix"],
                    record["created_at"],
                ),
            )
            conn.commit()

    def upsert_document(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ap_documents (
                    document_id, supplier_id, company_id, branch_id, document_type, sequence_number, currency,
                    amount, balance, credit_applied, small_adjusted, status, encf_code, dgii_status, payment_locked,
                    reversed, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(document_id) DO UPDATE SET
                    balance = excluded.balance,
                    credit_applied = excluded.credit_applied,
                    small_adjusted = excluded.small_adjusted,
                    status = excluded.status,
                    encf_code = excluded.encf_code,
                    dgii_status = excluded.dgii_status,
                    payment_locked = excluded.payment_locked,
                    reversed = excluded.reversed
                """,
                (
                    record["document_id"],
                    record["supplier_id"],
                    record["company_id"],
                    record["branch_id"],
                    record["document_type"],
                    int(record["sequence_number"]),
                    record["currency"],
                    str(record["amount"]),
                    str(record["balance"]),
                    str(record["credit_applied"]),
                    str(record["small_adjusted"]),
                    record["status"],
                    record["encf_code"],
                    record["dgii_status"],
                    1 if bool(record["payment_locked"]) else 0,
                    1 if bool(record["reversed"]) else 0,
                    record["created_at"],
                ),
            )
            conn.commit()

    def add_payment_request(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ap_payment_requests (
                    request_id, document_id, bank_request_id, amount, currency, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["request_id"],
                    record["document_id"],
                    record["bank_request_id"],
                    str(record["amount"]),
                    record["currency"],
                    record["status"],
                    record["created_at"],
                ),
            )
            conn.commit()

    def add_support_file(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ap_support_files (
                    support_id, company_id, branch_id, document_id, file_name, file_kind, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["support_id"],
                    record["company_id"],
                    record["branch_id"],
                    record["document_id"],
                    record["file_name"],
                    record["file_kind"],
                    record["created_at"],
                ),
            )
            conn.commit()

    def add_audit_event(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ap_audit_events (event_id, process, action, context_json, happened_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    record["event_id"],
                    record["process"],
                    record["action"],
                    record["context_json"],
                    record["happened_at"],
                ),
            )
            conn.commit()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
