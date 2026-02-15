from __future__ import annotations

from decimal import Decimal

from syserp.fiscal.engine import FiscalInvoicePayload, FiscalResult


class DominicanRepublicTaxEngine:
    country_code = "DO"

    def compute(self, payload: FiscalInvoicePayload) -> FiscalResult:
        itbis = payload.subtotal * Decimal("0.18")
        return FiscalResult(
            tax_amount=itbis,
            fiscal_document_type="e-CF",
            provider="DGII",
        )
