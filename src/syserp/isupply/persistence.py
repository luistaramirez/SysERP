from __future__ import annotations

import sqlite3
from typing import Protocol, runtime_checkable


@runtime_checkable
class IsupplyRepository(Protocol):
    """Contrato del repositorio de inventario y suministro."""

    def init_schema(self) -> None: ...
    def load_state(self) -> dict[str, object]: ...
    def upsert_product(self, record: dict[str, object]) -> None: ...
    def add_movement(self, record: dict[str, object]) -> None: ...
    def upsert_stock_snapshot(self, product_id: str, warehouse_id: str, quantity: str) -> None: ...
    def add_physical_count(self, record: dict[str, object]) -> None: ...
    def add_transmission(self, record: dict[str, object]) -> None: ...
    def add_audit_event(self, record: dict[str, object]) -> None: ...


class SQLiteInventorySupplyRepository:
    """Persistencia SQLite para Inventario y Suministro."""

    def __init__(self, db_path: str = "syserp_is.db") -> None:
        self.db_path = db_path

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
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
                )
                """
            )
            conn.execute(
                """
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
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS is_physical_counts (
                    session_id TEXT PRIMARY KEY,
                    company_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    warehouse_id TEXT NOT NULL,
                    rows_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS is_stock_snapshots (
                    product_id TEXT NOT NULL,
                    warehouse_id TEXT NOT NULL,
                    quantity TEXT NOT NULL,
                    PRIMARY KEY(product_id, warehouse_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS is_encf_transmissions (
                    transmission_id TEXT PRIMARY KEY,
                    company_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    transmission_type TEXT NOT NULL,
                    reference_document_id TEXT NOT NULL,
                    encf_code TEXT NOT NULL,
                    dgii_status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS is_audit_events (
                    event_id TEXT PRIMARY KEY,
                    process TEXT NOT NULL,
                    action TEXT NOT NULL,
                    context_json TEXT NOT NULL,
                    happened_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_is_products_company_branch ON is_products(company_id, branch_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_is_movements_product ON is_movements(product_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_is_movements_company_branch ON is_movements(company_id, branch_id)"
            )
            conn.commit()

    def load_state(self) -> dict[str, object]:
        with self._connect() as conn:
            products = conn.execute("SELECT * FROM is_products ORDER BY created_at ASC").fetchall()
            movements = conn.execute("SELECT * FROM is_movements ORDER BY happened_at ASC").fetchall()
            counts = conn.execute("SELECT * FROM is_physical_counts ORDER BY created_at ASC").fetchall()
            stock = conn.execute("SELECT * FROM is_stock_snapshots").fetchall()
            transmissions = conn.execute(
                "SELECT * FROM is_encf_transmissions ORDER BY created_at ASC"
            ).fetchall()
            audits = conn.execute("SELECT * FROM is_audit_events ORDER BY happened_at ASC").fetchall()
        return {
            "products": [dict(row) for row in products],
            "movements": [dict(row) for row in movements],
            "counts": [dict(row) for row in counts],
            "stock": [dict(row) for row in stock],
            "transmissions": [dict(row) for row in transmissions],
            "audits": [dict(row) for row in audits],
        }

    def upsert_product(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO is_products (
                    product_id, company_id, branch_id, sku, name, product_type, accounting_type, product_group,
                    line, subline, serial_tracking, packages_json, combo_items_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(product_id) DO UPDATE SET
                    sku = excluded.sku,
                    name = excluded.name,
                    product_type = excluded.product_type,
                    accounting_type = excluded.accounting_type,
                    product_group = excluded.product_group,
                    line = excluded.line,
                    subline = excluded.subline,
                    serial_tracking = excluded.serial_tracking,
                    packages_json = excluded.packages_json,
                    combo_items_json = excluded.combo_items_json
                """,
                (
                    record["product_id"],
                    record["company_id"],
                    record["branch_id"],
                    record["sku"],
                    record["name"],
                    record["product_type"],
                    record["accounting_type"],
                    record["product_group"],
                    record["line"],
                    record["subline"],
                    1 if bool(record["serial_tracking"]) else 0,
                    record["packages_json"],
                    record["combo_items_json"],
                    record["created_at"],
                ),
            )
            conn.commit()

    def add_movement(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO is_movements (
                    movement_id, document_type, sequence_number, company_id, branch_id, product_id, warehouse_id,
                    movement_type, quantity, serial_number, reference_document_id, reference_encf, currency,
                    unit_cost, happened_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["movement_id"],
                    record["document_type"],
                    int(record["sequence_number"]),
                    record["company_id"],
                    record["branch_id"],
                    record["product_id"],
                    record["warehouse_id"],
                    record["movement_type"],
                    str(record["quantity"]),
                    record["serial_number"],
                    record["reference_document_id"],
                    record["reference_encf"],
                    record["currency"],
                    str(record["unit_cost"]),
                    record["happened_at"],
                ),
            )
            conn.commit()

    def upsert_stock_snapshot(self, product_id: str, warehouse_id: str, quantity: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO is_stock_snapshots (product_id, warehouse_id, quantity)
                VALUES (?, ?, ?)
                ON CONFLICT(product_id, warehouse_id) DO UPDATE SET quantity = excluded.quantity
                """,
                (product_id, warehouse_id, quantity),
            )
            conn.commit()

    def add_physical_count(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO is_physical_counts (session_id, company_id, branch_id, warehouse_id, rows_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    record["session_id"],
                    record["company_id"],
                    record["branch_id"],
                    record["warehouse_id"],
                    record["rows_json"],
                    record["created_at"],
                ),
            )
            conn.commit()

    def add_transmission(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO is_encf_transmissions (
                    transmission_id, company_id, branch_id, transmission_type, reference_document_id, encf_code,
                    dgii_status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["transmission_id"],
                    record["company_id"],
                    record["branch_id"],
                    record["transmission_type"],
                    record["reference_document_id"],
                    record["encf_code"],
                    record["dgii_status"],
                    record["created_at"],
                ),
            )
            conn.commit()

    def add_audit_event(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO is_audit_events (event_id, process, action, context_json, happened_at)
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

