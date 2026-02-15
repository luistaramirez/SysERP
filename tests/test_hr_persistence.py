from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from syserp.hr import (
    Employee,
    JobPosition,
    PayrollService,
    Salary,
    SQLitePayrollRepository,
)


def test_sqlite_payroll_persistence_run_and_history(tmp_path: Path) -> None:
    db_path = tmp_path / "payroll.db"
    repo = SQLitePayrollRepository(str(db_path), signing_key="test-key")
    repo.init_schema()

    employee = Employee(
        employee_id="EMP-PERSIST-1",
        full_name="Persist Test",
        position=JobPosition(position_id="POS-1", title="Analista", department="RRHH"),
        salary=Salary(amount=Decimal("30000"), currency="DOP", periodicity="monthly"),
    )
    result = PayrollService().calculate_period_pay(employee)
    created = repo.save_payroll_run(employee, result, metadata={"source": "test"})

    history = repo.list_runs("EMP-PERSIST-1")
    assert len(history) == 1
    assert history[0].run_id == created.run_id
    assert history[0].net_pay == Decimal("30000.00")


def test_sqlite_payroll_signed_receipt_roundtrip(tmp_path: Path) -> None:
    db_path = tmp_path / "payroll.db"
    repo = SQLitePayrollRepository(str(db_path), signing_key="test-key")
    repo.init_schema()

    employee = Employee(
        employee_id="EMP-PERSIST-2",
        full_name="Receipt Test",
        position=JobPosition(position_id="POS-2", title="Tecnico", department="Ops"),
        salary=Salary(amount=Decimal("250"), currency="DOP", periodicity="hourly"),
    )
    result = PayrollService().calculate_period_pay(employee, worked_hours=Decimal("8"))
    run = repo.save_payroll_run(employee, result, metadata={"worked_hours": "8"})

    saved = repo.save_signed_receipt(
        run_id=run.run_id,
        file_name="recibo_emp2",
        output_format="txt",
        mime_type="text/plain",
        content=b"RECIBO TEST",
    )
    lookup = repo.get_receipt(saved.receipt_id)
    assert lookup is not None
    record, content = lookup
    assert record.sha256
    assert record.signature
    assert content == b"RECIBO TEST"
