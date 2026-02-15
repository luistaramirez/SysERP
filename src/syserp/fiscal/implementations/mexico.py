from __future__ import annotations

from decimal import Decimal

from syserp.fiscal.engine import FiscalInvoicePayload, FiscalResult


class MexicoTaxEngine:
    country_code = "MX"

    def compute(self, payload: FiscalInvoicePayload) -> FiscalResult:
        iva = payload.subtotal * Decimal("0.16")
        return FiscalResult(
            tax_amount=iva,
            fiscal_document_type="CFDI",
            provider="SAT",
        )
