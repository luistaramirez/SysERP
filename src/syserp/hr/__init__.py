from .discipline import DisciplinaryAction
from .models import Employee, JobPosition, Salary
from .persistence import PayrollReceiptRecord, PayrollRunRecord, SQLitePayrollRepository
from .payroll import (
    PayrollAmountLine,
    PayrollFixedBonus,
    PayrollFixedDeduction,
    PayrollRateRule,
    PayrollResult,
    PayrollService,
)

__all__ = [
    "Employee",
    "JobPosition",
    "Salary",
    "DisciplinaryAction",
    "PayrollAmountLine",
    "PayrollFixedBonus",
    "PayrollFixedDeduction",
    "PayrollRateRule",
    "PayrollResult",
    "PayrollService",
    "PayrollRunRecord",
    "PayrollReceiptRecord",
    "SQLitePayrollRepository",
]

try:
    from .orm_persistence import SQLAlchemyPayrollRepository
except ModuleNotFoundError:
    SQLAlchemyPayrollRepository = None  # type: ignore[assignment]
else:
    __all__.append("SQLAlchemyPayrollRepository")
