from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(slots=True, frozen=True)
class JobPosition:
    position_id: str
    title: str
    department: str


@dataclass(slots=True, frozen=True)
class Salary:
    amount: Decimal
    currency: str
    periodicity: str = "monthly"


@dataclass(slots=True, frozen=True)
class Employee:
    employee_id: str
    full_name: str
    position: JobPosition
    salary: Salary
    active: bool = True
