from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(slots=True, frozen=True)
class AccountingEntry:
    entry_id: str
    account: str
    debit: Decimal
    credit: Decimal
    cost_center: str | None = None
    inventory_accounting_ref: str | None = None


@dataclass(slots=True, frozen=True)
class PeriodClose:
    period: str
    close_date: date
    standard: str = "IFRS"


class Ledger:
    """Libro mayor base para IFRS/GAAP con cierres mensuales/anuales."""

    def __init__(self) -> None:
        self._entries: list[AccountingEntry] = []
        self._closes: list[PeriodClose] = []

    def post(self, entry: AccountingEntry) -> None:
        if entry.debit < 0 or entry.credit < 0:
            raise ValueError("Debit/Credit cannot be negative")
        self._entries.append(entry)

    def trial_balance(self) -> tuple[Decimal, Decimal]:
        debit = sum((e.debit for e in self._entries), start=Decimal("0"))
        credit = sum((e.credit for e in self._entries), start=Decimal("0"))
        return debit, credit

    def close_period(self, close: PeriodClose) -> None:
        self._closes.append(close)
