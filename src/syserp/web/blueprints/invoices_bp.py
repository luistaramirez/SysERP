"""Blueprint de impresión de facturas."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from io import BytesIO

from flask import Blueprint, jsonify, send_file

from syserp.sales import (
    FiscalMetadata,
    Invoice,
    InvoiceLine,
    InvoicePrintService,
    Money,
    PartyTaxProfile,
)
from syserp.web.helpers import get_json_or_400


def create_invoices_blueprint(invoice_print_service: InvoicePrintService) -> Blueprint:
    bp = Blueprint("invoices", __name__, url_prefix="/api/invoices")

    @bp.post("/print")
    def print_invoice() -> object:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        output_format = payload.get("format", "pdf").strip().lower()
        invoice_data = payload["invoice"]

        issuer = None
        if invoice_data.get("issuer"):
            issuer = PartyTaxProfile(**invoice_data["issuer"])
        customer = None
        if invoice_data.get("customer"):
            customer = PartyTaxProfile(**invoice_data["customer"])

        fiscal_data = invoice_data.get("fiscal", {})
        issue_date_raw = fiscal_data.get("issue_date")
        issue_date = date.fromisoformat(issue_date_raw) if issue_date_raw else None
        fiscal = FiscalMetadata(
            document_type=fiscal_data.get("document_type", "INVOICE"),
            fiscal_sequence=fiscal_data.get("fiscal_sequence", ""),
            issue_date=issue_date,
            payment_terms=fiscal_data.get("payment_terms", "Contado"),
        )

        lines = [
            InvoiceLine(
                sku=line["sku"],
                description=line["description"],
                quantity=Decimal(str(line["quantity"])),
                unit_price=Money(
                    amount=Decimal(str(line["unit_price"]["amount"])),
                    currency=line["unit_price"]["currency"],
                ),
            )
            for line in invoice_data.get("lines", [])
        ]
        invoice = Invoice(
            invoice_id=invoice_data["invoice_id"],
            customer_id=invoice_data["customer_id"],
            country_code=invoice_data["country_code"],
            issuer=issuer,
            customer=customer,
            fiscal=fiscal,
            lines=lines,
        )

        if output_format == "pdf":
            try:
                document = invoice_print_service.render_pdf(
                    invoice, logo_path=payload.get("logo_path")
                )
            except RuntimeError as exc:
                return jsonify({"error": str(exc)}), 400
            return send_file(
                BytesIO(document),
                mimetype="application/pdf",
                as_attachment=True,
                download_name=f"{invoice.invoice_id}.pdf",
            )

        if output_format == "txt":
            document = invoice_print_service.render_thermal_text(invoice)
            return send_file(
                BytesIO(document.encode("utf-8")),
                mimetype="text/plain",
                as_attachment=True,
                download_name=f"{invoice.invoice_id}.txt",
            )

        return jsonify({"error": "Unsupported invoice format. Use pdf or txt"}), 400

    return bp
