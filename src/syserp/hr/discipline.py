from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(slots=True, frozen=True)
class DisciplinaryAction:
    """Amonestacion con impacto economico en nomina."""

    action_id: str
    reason: str
    penalty_type: str = "fixed"
    penalty_value: Decimal = Decimal("0")
    action_date: date | None = None
    active: bool = True

    def penalty_amount(self, gross_pay: Decimal) -> Decimal:
        if not self.active:
            return Decimal("0")
        kind = self.penalty_type.strip().lower()
        if kind == "fixed":
            return self.penalty_value
        if kind == "percentage":
            return gross_pay * self.penalty_value
        raise ValueError(f"Unsupported penalty_type: {self.penalty_type}")
