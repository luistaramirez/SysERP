from decimal import Decimal

from syserp.fiscal.engine import CountryTaxSelector, FiscalInvoicePayload
from syserp.fiscal.implementations import DominicanRepublicTaxEngine, MexicoTaxEngine


def test_selector_by_country() -> None:
    selector = CountryTaxSelector([DominicanRepublicTaxEngine(), MexicoTaxEngine()])

    result = selector.select("DO").compute(
        FiscalInvoicePayload(
            invoice_id="INV-1",
            country_code="DO",
            subtotal=Decimal("100"),
        )
    )

    assert result.fiscal_document_type == "e-CF"
    assert result.provider == "DGII"
