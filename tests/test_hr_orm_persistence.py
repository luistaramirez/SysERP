from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

pytest.importorskip("sqlalchemy")

from syserp.hr import Employee, JobPosition, Salary
from syserp.hr.orm_persistence import SQLAlchemyPayrollRepository
from syserp.hr.payroll import PayrollService


def test_sqlalchemy_repository_persists_run_and_receipt(tmp_path: Path) -> None:
    db_url = f"sqlite+pysqlite:///{(tmp_path / 'orm_payroll.db').as_posix()}"
    repo = SQLAlchemyPayrollRepository(db_url=db_url)
    repo.init_schema()
    employee = Employee(
        employee_id="EMP-ORM-1",
        full_name="ORM User",
        position=JobPosition(position_id="POS-ORM", title="Analista", department="IT"),
        salary=Salary(amount=Decimal("20000"), currency="DOP", periodicity="monthly"),
    )
    result = PayrollService().calculate_period_pay(employee)
    run = repo.save_payroll_run(employee, result, metadata={"source": "test"})
    rows = repo.list_runs(employee.employee_id)
    assert len(rows) == 1
    assert rows[0].run_id == run.run_id

    receipt = repo.save_signed_receipt(
        run_id=run.run_id,
        file_name="recibo_orm",
        output_format="txt",
        mime_type="text/plain",
        content=b"demo",
    )
    fetched = repo.get_receipt(receipt.receipt_id)
    assert fetched is not None
    record, content = fetched
    assert record.receipt_id == receipt.receipt_id
    assert content == b"demo"
