from __future__ import annotations

import sqlite3
from typing import Protocol, runtime_checkable


@runtime_checkable
class BillingRepository(Protocol):
    """Contrato del repositorio de facturacion (permite mocks y otras implementaciones)."""

    def init_schema(self) -> None: ...
    def load_state(self) -> dict[str, object]: ...
    def upsert_price_list(self, record: dict[str, object]) -> None: ...
    def upsert_carrier(self, record: dict[str, object]) -> None: ...
    def upsert_loyalty(self, customer_id: str, points: str) -> None: ...
    def upsert_document(self, record: dict[str, object]) -> None: ...
    def add_audit_event(self, record: dict[str, object]) -> None: ...


class SQLiteBillingRepository:
    """Persistencia SQLite para modulo de facturacion."""

    def __init__(self, db_path: str = "syserp_billing.db") -> None:
        self.db_path = db_path

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS billing_documents (
                    document_id TEXT PRIMARY KEY,
                    document_type TEXT NOT NULL,
                    sequence_number INTEGER NOT NULL,
                    company_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    customer_id TEXT NOT NULL,
                    seller_id TEXT NOT NULL,
                    route_group TEXT NOT NULL,
                    route_id TEXT NOT NULL,
                    zone TEXT NOT NULL,
                    customer_type TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    exchange_rate TEXT NOT NULL,
                    subtotal TEXT NOT NULL,
                    total TEXT NOT NULL,
                    installment_count INTEGER NOT NULL,
                    installment_amount TEXT NOT NULL,
                    status TEXT NOT NULL,
                    ncf_type TEXT NOT NULL,
                    encf_code TEXT NOT NULL,
                    dgii_status TEXT NOT NULL,
                    print_count INTEGER NOT NULL,
                    email_sent INTEGER NOT NULL,
                    lines_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS billing_price_lists (
                    list_id TEXT PRIMARY KEY,
                    company_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    active INTEGER NOT NULL,
                    items_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS billing_carriers (
                    carrier_id TEXT PRIMARY KEY,
                    company_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    vehicle_plate TEXT NOT NULL,
                    vehicle_type TEXT NOT NULL,
                    active INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS billing_customer_loyalty (
                    customer_id TEXT PRIMARY KEY,
                    points TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS billing_audit_events (
                    event_id TEXT PRIMARY KEY,
                    process TEXT NOT NULL,
                    action TEXT NOT NULL,
                    context_json TEXT NOT NULL,
                    happened_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_billing_documents_company_branch ON billing_documents(company_id, branch_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_billing_documents_customer ON billing_documents(customer_id)"
            )
            conn.commit()

    def load_state(self) -> dict[str, object]:
        with self._connect() as conn:
            documents = conn.execute("SELECT * FROM billing_documents ORDER BY created_at ASC").fetchall()
            price_lists = conn.execute(
                "SELECT * FROM billing_price_lists ORDER BY created_at ASC"
            ).fetchall()
            carriers = conn.execute("SELECT * FROM billing_carriers ORDER BY created_at ASC").fetchall()
            loyalty = conn.execute(
                "SELECT customer_id, points FROM billing_customer_loyalty ORDER BY customer_id ASC"
            ).fetchall()
            audits = conn.execute(
                "SELECT * FROM billing_audit_events ORDER BY happened_at ASC"
            ).fetchall()
        return {
            "documents": [dict(row) for row in documents],
            "price_lists": [dict(row) for row in price_lists],
            "carriers": [dict(row) for row in carriers],
            "loyalty": [dict(row) for row in loyalty],
            "audits": [dict(row) for row in audits],
        }

    def upsert_document(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO billing_documents (
                    document_id, document_type, sequence_number, company_id, branch_id, customer_id, seller_id,
                    route_group, route_id, zone, customer_type, currency, exchange_rate, subtotal, total,
                    installment_count, installment_amount, status, ncf_type, encf_code, dgii_status,
                    print_count, email_sent, lines_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(document_id) DO UPDATE SET
                    status = excluded.status,
                    dgii_status = excluded.dgii_status,
                    print_count = excluded.print_count,
                    email_sent = excluded.email_sent
                """,
                (
                    record["document_id"],
                    record["document_type"],
                    int(record["sequence_number"]),
                    record["company_id"],
                    record["branch_id"],
                    record["customer_id"],
                    record["seller_id"],
                    record["route_group"],
                    record["route_id"],
                    record["zone"],
                    record["customer_type"],
                    record["currency"],
                    str(record["exchange_rate"]),
                    str(record["subtotal"]),
                    str(record["total"]),
                    int(record["installment_count"]),
                    str(record["installment_amount"]),
                    record["status"],
                    record["ncf_type"],
                    record["encf_code"],
                    record["dgii_status"],
                    int(record["print_count"]),
                    1 if bool(record["email_sent"]) else 0,
                    record["lines_json"],
                    record["created_at"],
                ),
            )
            conn.commit()

    def upsert_price_list(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO billing_price_lists (
                    list_id, company_id, branch_id, name, currency, active, items_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(list_id) DO UPDATE SET
                    name = excluded.name,
                    currency = excluded.currency,
                    active = excluded.active,
                    items_json = excluded.items_json
                """,
                (
                    record["list_id"],
                    record["company_id"],
                    record["branch_id"],
                    record["name"],
                    record["currency"],
                    1 if bool(record["active"]) else 0,
                    record["items_json"],
                    record["created_at"],
                ),
            )
            conn.commit()

    def upsert_carrier(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO billing_carriers (
                    carrier_id, company_id, branch_id, name, vehicle_plate, vehicle_type, active, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(carrier_id) DO UPDATE SET
                    name = excluded.name,
                    vehicle_plate = excluded.vehicle_plate,
                    vehicle_type = excluded.vehicle_type,
                    active = excluded.active
                """,
                (
                    record["carrier_id"],
                    record["company_id"],
                    record["branch_id"],
                    record["name"],
                    record["vehicle_plate"],
                    record["vehicle_type"],
                    1 if bool(record["active"]) else 0,
                    record["created_at"],
                ),
            )
            conn.commit()

    def upsert_loyalty(self, customer_id: str, points: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO billing_customer_loyalty (customer_id, points)
                VALUES (?, ?)
                ON CONFLICT(customer_id) DO UPDATE SET points = excluded.points
                """,
                (customer_id, points),
            )
            conn.commit()

    def add_audit_event(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO billing_audit_events (event_id, process, action, context_json, happened_at)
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

