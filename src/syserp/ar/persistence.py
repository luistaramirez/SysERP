from __future__ import annotations

import sqlite3
from decimal import Decimal
from typing import Protocol, runtime_checkable


@runtime_checkable
class ArRepository(Protocol):
    """Contrato del repositorio de cuentas por cobrar."""

    def init_schema(self) -> None: ...
    def load_state(self) -> dict[str, object]: ...
    def upsert_route_assignment(self, record: dict[str, object]) -> None: ...
    def upsert_document(self, record: dict[str, object]) -> None: ...
    def upsert_customer_credit(self, customer_id: str, amount: str) -> None: ...
    def add_receipt(self, record: dict[str, object]) -> None: ...
    def upsert_collector_document(self, collector_id: str, document_id: str) -> None: ...
    def upsert_future_check(self, record: dict[str, object]) -> None: ...
    def add_bounced_check(self, record: dict[str, object]) -> None: ...
    def upsert_scheduled_billing(self, record: dict[str, object]) -> None: ...
    def add_audit_event(self, record: dict[str, object]) -> None: ...


class SQLiteAccountsReceivableRepository:
    """Persistencia SQLite para cuentas por cobrar."""

    def __init__(self, db_path: str = "syserp_ar.db") -> None:
        self.db_path = db_path

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ar_route_assignments (
                    customer_id TEXT PRIMARY KEY,
                    seller_id TEXT NOT NULL,
                    route_group TEXT NOT NULL,
                    route_id TEXT NOT NULL,
                    visit_day TEXT NOT NULL,
                    visit_order INTEGER NOT NULL,
                    zone TEXT NOT NULL,
                    customer_type TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ar_documents (
                    document_id TEXT PRIMARY KEY,
                    document_type TEXT NOT NULL,
                    sequence_number INTEGER NOT NULL,
                    company_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    customer_id TEXT NOT NULL,
                    seller_id TEXT NOT NULL,
                    route_id TEXT NOT NULL,
                    customer_type TEXT NOT NULL,
                    zone TEXT NOT NULL,
                    issue_date TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    outstanding_amount TEXT NOT NULL,
                    status TEXT NOT NULL,
                    fiscal_code TEXT NOT NULL,
                    notes TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ar_receipts (
                    receipt_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL,
                    company_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    payment_method TEXT NOT NULL,
                    bank_deposit_id TEXT,
                    collector_id TEXT NOT NULL,
                    happened_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ar_future_checks (
                    check_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    check_number TEXT NOT NULL,
                    due_on TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ar_bounced_checks (
                    check_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    customer_id TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    happened_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ar_scheduled_billing (
                    schedule_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL,
                    period TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    next_run_on TEXT NOT NULL,
                    active INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ar_customer_credit (
                    customer_id TEXT PRIMARY KEY,
                    amount TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ar_collector_documents (
                    collector_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    PRIMARY KEY (collector_id, document_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ar_audit_events (
                    event_id TEXT PRIMARY KEY,
                    process TEXT NOT NULL,
                    action TEXT NOT NULL,
                    context_json TEXT NOT NULL,
                    happened_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def load_state(self) -> dict[str, object]:
        with self._connect() as conn:
            routes = conn.execute(
                """
                SELECT customer_id, seller_id, route_group, route_id, visit_day, visit_order, zone, customer_type, updated_at
                FROM ar_route_assignments
                ORDER BY customer_id ASC
                """
            ).fetchall()
            documents = conn.execute(
                """
                SELECT document_id, document_type, sequence_number, company_id, branch_id, customer_id, seller_id, route_id,
                       customer_type, zone, issue_date, due_date, amount, outstanding_amount, status, fiscal_code, notes, created_at
                FROM ar_documents
                ORDER BY created_at ASC
                """
            ).fetchall()
            receipts = conn.execute(
                """
                SELECT receipt_id, customer_id, company_id, branch_id, document_id, amount, payment_method,
                       bank_deposit_id, collector_id, happened_at
                FROM ar_receipts
                ORDER BY happened_at ASC
                """
            ).fetchall()
            future_checks = conn.execute(
                """
                SELECT check_id, customer_id, document_id, amount, check_number, due_on, status, created_at
                FROM ar_future_checks
                ORDER BY created_at ASC
                """
            ).fetchall()
            bounced_checks = conn.execute(
                """
                SELECT check_id, document_id, customer_id, amount, reason, happened_at
                FROM ar_bounced_checks
                ORDER BY happened_at ASC
                """
            ).fetchall()
            schedules = conn.execute(
                """
                SELECT schedule_id, customer_id, period, amount, next_run_on, active, created_at
                FROM ar_scheduled_billing
                ORDER BY created_at ASC
                """
            ).fetchall()
            credits = conn.execute(
                """
                SELECT customer_id, amount
                FROM ar_customer_credit
                ORDER BY customer_id ASC
                """
            ).fetchall()
            collector_rows = conn.execute(
                """
                SELECT collector_id, document_id
                FROM ar_collector_documents
                ORDER BY collector_id ASC, document_id ASC
                """
            ).fetchall()
            audits = conn.execute(
                """
                SELECT event_id, process, action, context_json, happened_at
                FROM ar_audit_events
                ORDER BY happened_at ASC
                """
            ).fetchall()
        return {
            "routes": [dict(row) for row in routes],
            "documents": [dict(row) for row in documents],
            "receipts": [dict(row) for row in receipts],
            "future_checks": [dict(row) for row in future_checks],
            "bounced_checks": [dict(row) for row in bounced_checks],
            "schedules": [dict(row) for row in schedules],
            "credits": [dict(row) for row in credits],
            "collector_rows": [dict(row) for row in collector_rows],
            "audits": [dict(row) for row in audits],
        }

    def upsert_route_assignment(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ar_route_assignments (
                    customer_id, seller_id, route_group, route_id, visit_day, visit_order, zone, customer_type, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(customer_id) DO UPDATE SET
                    seller_id = excluded.seller_id,
                    route_group = excluded.route_group,
                    route_id = excluded.route_id,
                    visit_day = excluded.visit_day,
                    visit_order = excluded.visit_order,
                    zone = excluded.zone,
                    customer_type = excluded.customer_type,
                    updated_at = excluded.updated_at
                """,
                (
                    record["customer_id"],
                    record["seller_id"],
                    record["route_group"],
                    record["route_id"],
                    record["visit_day"],
                    int(record["visit_order"]),
                    record["zone"],
                    record["customer_type"],
                    record["updated_at"],
                ),
            )
            conn.commit()

    def upsert_document(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ar_documents (
                    document_id, document_type, sequence_number, company_id, branch_id, customer_id, seller_id, route_id,
                    customer_type, zone, issue_date, due_date, amount, outstanding_amount, status, fiscal_code, notes, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(document_id) DO UPDATE SET
                    outstanding_amount = excluded.outstanding_amount,
                    status = excluded.status
                """,
                (
                    record["document_id"],
                    record["document_type"],
                    int(record["sequence_number"]),
                    record["company_id"],
                    record["branch_id"],
                    record["customer_id"],
                    record["seller_id"],
                    record["route_id"],
                    record["customer_type"],
                    record["zone"],
                    record["issue_date"],
                    record["due_date"],
                    str(record["amount"]),
                    str(record["outstanding_amount"]),
                    record["status"],
                    record["fiscal_code"],
                    record["notes"],
                    record["created_at"],
                ),
            )
            conn.commit()

    def add_receipt(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ar_receipts (
                    receipt_id, customer_id, company_id, branch_id, document_id, amount, payment_method, bank_deposit_id, collector_id, happened_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["receipt_id"],
                    record["customer_id"],
                    record["company_id"],
                    record["branch_id"],
                    record["document_id"],
                    str(record["amount"]),
                    record["payment_method"],
                    record["bank_deposit_id"],
                    record["collector_id"],
                    record["happened_at"],
                ),
            )
            conn.commit()

    def upsert_future_check(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ar_future_checks (
                    check_id, customer_id, document_id, amount, check_number, due_on, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(check_id) DO UPDATE SET
                    status = excluded.status
                """,
                (
                    record["check_id"],
                    record["customer_id"],
                    record["document_id"],
                    str(record["amount"]),
                    record["check_number"],
                    record["due_on"],
                    record["status"],
                    record["created_at"],
                ),
            )
            conn.commit()

    def add_bounced_check(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ar_bounced_checks (
                    check_id, document_id, customer_id, amount, reason, happened_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    record["check_id"],
                    record["document_id"],
                    record["customer_id"],
                    str(record["amount"]),
                    record["reason"],
                    record["happened_at"],
                ),
            )
            conn.commit()

    def upsert_scheduled_billing(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ar_scheduled_billing (
                    schedule_id, customer_id, period, amount, next_run_on, active, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(schedule_id) DO UPDATE SET
                    period = excluded.period,
                    amount = excluded.amount,
                    next_run_on = excluded.next_run_on,
                    active = excluded.active
                """,
                (
                    record["schedule_id"],
                    record["customer_id"],
                    record["period"],
                    str(record["amount"]),
                    record["next_run_on"],
                    1 if bool(record["active"]) else 0,
                    record["created_at"],
                ),
            )
            conn.commit()

    def upsert_customer_credit(self, customer_id: str, amount: Decimal) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ar_customer_credit (customer_id, amount)
                VALUES (?, ?)
                ON CONFLICT(customer_id) DO UPDATE SET amount = excluded.amount
                """,
                (customer_id, str(amount)),
            )
            conn.commit()

    def upsert_collector_document(self, collector_id: str, document_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO ar_collector_documents (collector_id, document_id)
                VALUES (?, ?)
                """,
                (collector_id, document_id),
            )
            conn.commit()

    def add_audit_event(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ar_audit_events (event_id, process, action, context_json, happened_at)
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
