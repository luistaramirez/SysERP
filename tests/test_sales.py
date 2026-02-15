from decimal import Decimal

from syserp.sales.invoicing import Invoice, InvoiceLine, InvoiceService, Money


def test_invoice_total_multi_currency_base() -> None:
    invoice = Invoice(invoice_id="INV-001", customer_id="C001", country_code="MX")
    service = InvoiceService()
    service.add_lines(
        invoice,
        [
            InvoiceLine(
                sku="A1",
                description="Producto A",
                quantity=Decimal("2"),
                unit_price=Money(amount=Decimal("50"), currency="USD"),
            )
        ],
    )

    total = service.total(invoice)
    assert total.amount == Decimal("100")
    assert total.currency == "USD"
