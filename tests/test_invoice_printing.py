from datetime import date
from decimal import Decimal

from syserp.sales import (
    FiscalMetadata,
    Invoice,
    InvoiceLine,
    InvoicePrintService,
    Money,
    PartyTaxProfile,
)


def test_thermal_invoice_contains_legal_keys() -> None:
    service = InvoicePrintService()
    invoice = Invoice(
        invoice_id="FAC-1001",
        customer_id="C-1",
        country_code="DO",
        issuer=PartyTaxProfile(
            name="Mi Empresa SRL",
            tax_id="131000000",
            address="Santo Domingo",
            country_code="DO",
        ),
        customer=PartyTaxProfile(
            name="Cliente Demo",
            tax_id="101000000",
            address="Santo Domingo",
            country_code="DO",
        ),
        fiscal=FiscalMetadata(
            document_type="e-CF",
            fiscal_sequence="E310000001",
            issue_date=date(2026, 2, 15),
            payment_terms="Credito 30 dias",
        ),
        lines=[
            InvoiceLine(
                sku="A1",
                description="Servicio contable",
                quantity=Decimal("1"),
                unit_price=Money(amount=Decimal("1000"), currency="DOP"),
            )
        ],
    )

    text = service.render_thermal_text(invoice)
    assert "FACTURA" in text
    assert "Sec Fiscal: E310000001" in text
    assert "TOTAL:    1000.00 DOP" in text
