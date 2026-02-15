from __future__ import annotations

import hashlib
import hmac
import json
import os
from contextlib import contextmanager
from datetime import UTC, datetime
from decimal import Decimal
from typing import Iterator
from uuid import uuid4

from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import Session

from syserp.hr.models import Employee
from syserp.hr.orm_migrations import migrate
from syserp.hr.orm_models import PayrollReceiptORM, PayrollRunORM
from syserp.hr.payroll import PayrollResult
from syserp.hr.persistence import PayrollReceiptRecord, PayrollRunRecord


class SQLAlchemyPayrollRepository:
    """Persistencia de nomina y recibos firmados usando SQLAlchemy ORM."""

    def __init__(self, db_url: str, signing_key: str | None = None) -> None:
        self.db_url = db_url
        self.signing_key = (
            signing_key or os.getenv("SYSERP_RECEIPT_SIGNING_KEY") or "syserp-dev-key"
        ).encode("utf-8")
        self._engine = create_engine(db_url, future=True)

    @property
    def engine(self) -> Engine:
        return self._engine

    def init_schema(self) -> None:
        migrate(self._engine)

    def save_payroll_run(
        self, employee: Employee, result: PayrollResult, metadata: dict[str, object]
    ) -> PayrollRunRecord:
        now = datetime.now(UTC)
        run_id = str(uuid4())
        metadata_json = json.dumps(metadata, ensure_ascii=True)
        row = PayrollRunORM(
            run_id=run_id,
            employee_id=employee.employee_id,
            period_type=result.period_type,
            gross_pay=result.gross_pay,
            net_pay=result.net_pay,
            currency=result.currency,
            metadata_json=metadata_json,
            created_at=now,
        )
        with self._session() as session:
            session.add(row)
            session.commit()
        return PayrollRunRecord(
            run_id=row.run_id,
            employee_id=row.employee_id,
            period_type=row.period_type,
            gross_pay=Decimal(str(row.gross_pay)),
            net_pay=Decimal(str(row.net_pay)),
            currency=row.currency,
            created_at=row.created_at.isoformat(),
            metadata_json=row.metadata_json,
        )

    def list_runs(self, employee_id: str, limit: int = 50) -> list[PayrollRunRecord]:
        with self._session() as session:
            rows = (
                session.execute(
                    select(PayrollRunORM)
                    .where(PayrollRunORM.employee_id == employee_id)
                    .order_by(PayrollRunORM.created_at.desc())
                    .limit(int(limit))
                )
                .scalars()
                .all()
            )
        return [
            PayrollRunRecord(
                run_id=row.run_id,
                employee_id=row.employee_id,
                period_type=row.period_type,
                gross_pay=Decimal(str(row.gross_pay)),
                net_pay=Decimal(str(row.net_pay)),
                currency=row.currency,
                created_at=row.created_at.isoformat(),
                metadata_json=row.metadata_json,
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
        now = datetime.now(UTC)
        receipt_id = str(uuid4())
        sha = hashlib.sha256(content).hexdigest()
        signature = hmac.new(self.signing_key, content, hashlib.sha256).hexdigest()
        row = PayrollReceiptORM(
            receipt_id=receipt_id,
            run_id=run_id,
            file_name=file_name,
            output_format=output_format,
            mime_type=mime_type,
            content=content,
            sha256=sha,
            signature=signature,
            created_at=now,
        )
        with self._session() as session:
            session.add(row)
            session.commit()
        return PayrollReceiptRecord(
            receipt_id=row.receipt_id,
            run_id=row.run_id,
            file_name=row.file_name,
            output_format=row.output_format,
            mime_type=row.mime_type,
            sha256=row.sha256,
            signature=row.signature,
            created_at=row.created_at.isoformat(),
        )

    def get_receipt(self, receipt_id: str) -> tuple[PayrollReceiptRecord, bytes] | None:
        with self._session() as session:
            row = session.get(PayrollReceiptORM, receipt_id)
            if row is None:
                return None
            record = PayrollReceiptRecord(
                receipt_id=row.receipt_id,
                run_id=row.run_id,
                file_name=row.file_name,
                output_format=row.output_format,
                mime_type=row.mime_type,
                sha256=row.sha256,
                signature=row.signature,
                created_at=row.created_at.isoformat(),
            )
            return record, bytes(row.content)

    @contextmanager
    def _session(self) -> Iterator[Session]:
        session = Session(self._engine)
        try:
            yield session
        finally:
            session.close()
