from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(slots=True, frozen=True)
class FiscalInvoicePayload:
    invoice_id: str
    country_code: str
    subtotal: Decimal


@dataclass(slots=True, frozen=True)
class FiscalResult:
    tax_amount: Decimal
    fiscal_document_type: str
    provider: str


class TaxEngine(Protocol):
    country_code: str

    def compute(self, payload: FiscalInvoicePayload) -> FiscalResult:
        ...


class CountryTaxSelector:
    def __init__(self, engines: list[TaxEngine]) -> None:
        self._engines = {engine.country_code: engine for engine in engines}

    def select(self, country_code: str) -> TaxEngine:
        key = country_code.upper()
        if key not in self._engines:
            raise ValueError(f"No fiscal engine for country: {country_code}")
        return self._engines[key]
