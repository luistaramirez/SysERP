from __future__ import annotations

import hashlib
import hmac
import json
import os
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from syserp.hr.models import Employee
from syserp.hr.payroll import PayrollResult


@dataclass(slots=True, frozen=True)
class PayrollRunRecord:
    run_id: str
    employee_id: str
    period_type: str
    gross_pay: Decimal
    net_pay: Decimal
    currency: str
    created_at: str
    metadata_json: str


@dataclass(slots=True, frozen=True)
class PayrollReceiptRecord:
    receipt_id: str
    run_id: str
    file_name: str
    output_format: str
    mime_type: str
    sha256: str
    signature: str
    created_at: str


class SQLitePayrollRepository:
    """Persistencia de nomina y recibos firmados en SQLite."""

    def __init__(
        self, db_path: str = "syserp_payroll.db", signing_key: str | None = None
    ) -> None:
        self.db_path = db_path
        self.signing_key = (signing_key or os.getenv("SYSERP_RECEIPT_SIGNING_KEY") or "syserp-dev-key").encode(
            "utf-8"
        )

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS payroll_runs (
                    run_id TEXT PRIMARY KEY,
                    employee_id TEXT NOT NULL,
                    period_type TEXT NOT NULL,
                    gross_pay TEXT NOT NULL,
                    net_pay TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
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
                )
                """
            )
            conn.commit()

    def save_payroll_run(
        self, employee: Employee, result: PayrollResult, metadata: dict[str, object]
    ) -> PayrollRunRecord:
        now = datetime.now(UTC).isoformat()
        run_id = str(uuid4())
        metadata_json = json.dumps(metadata, ensure_ascii=True)
        record = PayrollRunRecord(
            run_id=run_id,
            employee_id=employee.employee_id,
            period_type=result.period_type,
            gross_pay=result.gross_pay,
            net_pay=result.net_pay,
            currency=result.currency,
            created_at=now,
            metadata_json=metadata_json,
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO payroll_runs (
                    run_id, employee_id, period_type, gross_pay, net_pay, currency, metadata_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.run_id,
                    record.employee_id,
                    record.period_type,
                    str(record.gross_pay),
                    str(record.net_pay),
                    record.currency,
                    record.metadata_json,
                    record.created_at,
                ),
            )
            conn.commit()
        return record

    def list_runs(self, employee_id: str, limit: int = 50) -> list[PayrollRunRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT run_id, employee_id, period_type, gross_pay, net_pay, currency, created_at, metadata_json
                FROM payroll_runs
                WHERE employee_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (employee_id, int(limit)),
            ).fetchall()
        return [
            PayrollRunRecord(
                run_id=row["run_id"],
                employee_id=row["employee_id"],
                period_type=row["period_type"],
                gross_pay=Decimal(row["gross_pay"]),
                net_pay=Decimal(row["net_pay"]),
                currency=row["currency"],
                created_at=row["created_at"],
                metadata_json=row["metadata_json"],
            )
            for row in rows
        ]

    def save_signed_receipt(
        self,
        run_id: str,
        file_name: str,
        output_format: str,
        mime_type: str,
        content: bytes,
    ) -> PayrollReceiptRecord:
        now = datetime.now(UTC).isoformat()
        receipt_id = str(uuid4())
        sha = hashlib.sha256(content).hexdigest()
        signature = hmac.new(self.signing_key, content, hashlib.sha256).hexdigest()
        record = PayrollReceiptRecord(
            receipt_id=receipt_id,
            run_id=run_id,
            file_name=file_name,
            output_format=output_format,
            mime_type=mime_type,
            sha256=sha,
            signature=signature,
            created_at=now,
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO payroll_receipts (
                    receipt_id, run_id, file_name, output_format, mime_type, content, sha256, signature, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.receipt_id,
                    record.run_id,
                    record.file_name,
                    record.output_format,
                    record.mime_type,
                    content,
                    record.sha256,
                    record.signature,
                    record.created_at,
                ),
            )
            conn.commit()
        return record

    def get_receipt(self, receipt_id: str) -> tuple[PayrollReceiptRecord, bytes] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT receipt_id, run_id, file_name, output_format, mime_type, content, sha256, signature, created_at
                FROM payroll_receipts
                WHERE receipt_id = ?
                """,
                (receipt_id,),
            ).fetchone()
        if row is None:
            return None
        record = PayrollReceiptRecord(
            receipt_id=row["receipt_id"],
            run_id=row["run_id"],
            file_name=row["file_name"],
            output_format=row["output_format"],
            mime_type=row["mime_type"],
            sha256=row["sha256"],
            signature=row["signature"],
            created_at=row["created_at"],
        )
        return record, bytes(row["content"])

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
