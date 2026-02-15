from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Iterable


@dataclass(slots=True, frozen=True)
class Money:
    amount: Decimal
    currency: str


@dataclass(slots=True, frozen=True)
class InvoiceLine:
    sku: str
    description: str
    quantity: Decimal
    unit_price: Money


@dataclass(slots=True, frozen=True)
class PartyTaxProfile:
    name: str
    tax_id: str
    address: str
    country_code: str


@dataclass(slots=True, frozen=True)
class FiscalMetadata:
    document_type: str = "INVOICE"
    fiscal_sequence: str = ""
    issue_date: date | None = None
    payment_terms: str = "Contado"


@dataclass(slots=True)
class Invoice:
    invoice_id: str
    customer_id: str
    country_code: str
    issuer: PartyTaxProfile | None = None
    customer: PartyTaxProfile | None = None
    fiscal: FiscalMetadata = field(default_factory=FiscalMetadata)
    lines: list[InvoiceLine] = field(default_factory=list)


class InvoiceService:
    """Base de facturacion multi-divisa y lista para capa electronica."""

    def total(self, invoice: Invoice) -> Money:
        if not invoice.lines:
            return Money(amount=Decimal("0"), currency="USD")

        currency = invoice.lines[0].unit_price.currency
        amount = sum(
            (line.quantity * line.unit_price.amount for line in invoice.lines),
            start=Decimal("0"),
        )
        return Money(amount=amount, currency=currency)

    def add_lines(self, invoice: Invoice, lines: Iterable[InvoiceLine]) -> Invoice:
        invoice.lines.extend(lines)
        return invoice
