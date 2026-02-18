from __future__ import annotations

import sqlite3
from decimal import Decimal
from typing import Protocol, runtime_checkable


@runtime_checkable
class FaRepository(Protocol):
    """Contrato del repositorio de activos fijos y diferidos."""

    def init_schema(self) -> None: ...
    def load_state(self) -> dict[str, object]: ...
    def upsert_asset(self, record: dict[str, object]) -> None: ...
    def upsert_deferred_expense(self, record: dict[str, object]) -> None: ...
    def add_movement(self, record: dict[str, object]) -> None: ...
    def add_audit_event(self, record: dict[str, object]) -> None: ...


class SQLiteFixedAssetsRepository:
    """Persistencia SQLite para activos fijos y diferidos."""

    def __init__(self, db_path: str = "syserp_fa.db") -> None:
        self.db_path = db_path

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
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
                )
                """
            )
            conn.execute(
                """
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
                )
                """
            )
            conn.execute(
                """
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
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS fa_audit_events (
                    event_id TEXT PRIMARY KEY,
                    process TEXT NOT NULL,
                    action TEXT NOT NULL,
                    context_json TEXT NOT NULL,
                    happened_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_fa_assets_company_branch ON fa_assets(company_id, branch_id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_fa_movements_asset_id ON fa_movements(asset_id)"
            )
            conn.commit()

    def load_state(self) -> dict[str, object]:
        with self._connect() as conn:
            assets = conn.execute(
                """
                SELECT asset_id, document_type, sequence_number, company_id, branch_id, asset_code, name,
                       accounting_type, category, department, responsible, depreciation_method,
                       useful_life_months, purchase_amount, residual_value, accumulated_depreciation,
                       net_book_value, status, in_inventory, created_at
                FROM fa_assets
                ORDER BY created_at ASC
                """
            ).fetchall()
            movements = conn.execute(
                """
                SELECT movement_id, asset_id, movement_type, sequence_number, amount, reason, department,
                       responsible, happened_at
                FROM fa_movements
                ORDER BY happened_at ASC
                """
            ).fetchall()
            deferred = conn.execute(
                """
                SELECT deferred_id, company_id, branch_id, document_type, sequence_number, expense_code,
                       description, total_amount, monthly_amortization, start_date, months, created_at
                FROM fa_deferred_expenses
                ORDER BY created_at ASC
                """
            ).fetchall()
            audits = conn.execute(
                """
                SELECT event_id, process, action, context_json, happened_at
                FROM fa_audit_events
                ORDER BY happened_at ASC
                """
            ).fetchall()
        return {
            "assets": [dict(row) for row in assets],
            "movements": [dict(row) for row in movements],
            "deferred_expenses": [dict(row) for row in deferred],
            "audits": [dict(row) for row in audits],
        }

    def upsert_asset(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO fa_assets (
                    asset_id, document_type, sequence_number, company_id, branch_id, asset_code, name,
                    accounting_type, category, department, responsible, depreciation_method,
                    useful_life_months, purchase_amount, residual_value, accumulated_depreciation,
                    net_book_value, status, in_inventory, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(asset_id) DO UPDATE SET
                    accumulated_depreciation = excluded.accumulated_depreciation,
                    net_book_value = excluded.net_book_value,
                    status = excluded.status,
                    department = excluded.department,
                    responsible = excluded.responsible,
                    in_inventory = excluded.in_inventory
                """,
                (
                    record["asset_id"],
                    record["document_type"],
                    int(record["sequence_number"]),
                    record["company_id"],
                    record["branch_id"],
                    record["asset_code"],
                    record["name"],
                    record["accounting_type"],
                    record["category"],
                    record["department"],
                    record["responsible"],
                    record["depreciation_method"],
                    int(record["useful_life_months"]),
                    str(record["purchase_amount"]),
                    str(record["residual_value"]),
                    str(record["accumulated_depreciation"]),
                    str(record["net_book_value"]),
                    record["status"],
                    1 if bool(record["in_inventory"]) else 0,
                    record["created_at"],
                ),
            )
            conn.commit()

    def add_movement(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO fa_movements (
                    movement_id, asset_id, movement_type, sequence_number, amount, reason, department,
                    responsible, happened_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["movement_id"],
                    record["asset_id"],
                    record["movement_type"],
                    int(record["sequence_number"]),
                    str(record["amount"]),
                    record["reason"],
                    record["department"],
                    record["responsible"],
                    record["happened_at"],
                ),
            )
            conn.commit()

    def upsert_deferred_expense(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO fa_deferred_expenses (
                    deferred_id, company_id, branch_id, document_type, sequence_number, expense_code, description,
                    total_amount, monthly_amortization, start_date, months, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(deferred_id) DO UPDATE SET
                    description = excluded.description,
                    total_amount = excluded.total_amount,
                    monthly_amortization = excluded.monthly_amortization,
                    months = excluded.months
                """,
                (
                    record["deferred_id"],
                    record["company_id"],
                    record["branch_id"],
                    record["document_type"],
                    int(record["sequence_number"]),
                    record["expense_code"],
                    record["description"],
                    str(record["total_amount"]),
                    str(record["monthly_amortization"]),
                    record["start_date"],
                    int(record["months"]),
                    record["created_at"],
                ),
            )
            conn.commit()

    def add_audit_event(self, record: dict[str, object]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO fa_audit_events (event_id, process, action, context_json, happened_at)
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

