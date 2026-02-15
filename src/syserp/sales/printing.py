from __future__ import annotations

from decimal import Decimal
from io import BytesIO

from syserp.sales.invoicing import Invoice, InvoiceService


class InvoicePrintService:
    """Renderiza factura para impresion legal (PDF) o ticket termico (TXT)."""

    def __init__(self) -> None:
        self._invoice_service = InvoiceService()

    def render_pdf(self, invoice: Invoice, logo_path: str | None = None) -> bytes:
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfgen import canvas
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "PDF invoice rendering requires reportlab. Install with: pip install -e .[reports]"
            ) from exc

        total = self._invoice_service.total(invoice)
        subtotal = self._subtotal(invoice)
        tax = total.amount - subtotal
        issue_date = (
            str(invoice.fiscal.issue_date)
            if invoice.fiscal.issue_date is not None
            else "N/A"
        )

        output = BytesIO()
        pdf = canvas.Canvas(output, pagesize=letter)
        width, height = letter
        y = height - 40

        if logo_path:
            try:
                pdf.drawImage(logo_path, 40, y - 45, width=100, height=35, preserveAspectRatio=True)
                y -= 50
            except Exception:
                # Continue without logo if the path/image is invalid.
                pass

        pdf.setFont("Helvetica-Bold", 14)
        pdf.drawString(40, y, "FACTURA")
        y -= 24

        pdf.setFont("Helvetica", 10)
        pdf.drawString(40, y, f"Factura No: {invoice.invoice_id}")
        y -= 14
        pdf.drawString(40, y, f"Secuencia Fiscal: {invoice.fiscal.fiscal_sequence or 'N/A'}")
        y -= 14
        pdf.drawString(40, y, f"Tipo Documento: {invoice.fiscal.document_type}")
        y -= 14
        pdf.drawString(40, y, f"Fecha Emision: {issue_date}")
        y -= 20

        issuer_name = invoice.issuer.name if invoice.issuer else "N/A"
        issuer_tax = invoice.issuer.tax_id if invoice.issuer else "N/A"
        customer_name = invoice.customer.name if invoice.customer else "N/A"
        customer_tax = invoice.customer.tax_id if invoice.customer else "N/A"

        pdf.drawString(40, y, f"Emisor: {issuer_name} ({issuer_tax})")
        y -= 14
        pdf.drawString(40, y, f"Cliente: {customer_name} ({customer_tax})")
        y -= 20

        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(40, y, "SKU")
        pdf.drawString(120, y, "Descripcion")
        pdf.drawString(320, y, "Cant")
        pdf.drawString(370, y, "P. Unit")
        pdf.drawString(450, y, "Total")
        y -= 14
        pdf.line(40, y, width - 40, y)
        y -= 12
        pdf.setFont("Helvetica", 10)

        for line in invoice.lines:
            line_total = line.quantity * line.unit_price.amount
            pdf.drawString(40, y, line.sku[:12])
            pdf.drawString(120, y, line.description[:30])
            pdf.drawRightString(350, y, str(line.quantity))
            pdf.drawRightString(430, y, f"{line.unit_price.amount:.2f}")
            pdf.drawRightString(540, y, f"{line_total:.2f}")
            y -= 14
            if y < 80:
                pdf.showPage()
                y = height - 40
                pdf.setFont("Helvetica", 10)

        y -= 10
        pdf.line(340, y, 540, y)
        y -= 14
        pdf.drawRightString(430, y, "Subtotal:")
        pdf.drawRightString(540, y, f"{subtotal:.2f} {total.currency}")
        y -= 14
        pdf.drawRightString(430, y, "Impuesto:")
        pdf.drawRightString(540, y, f"{tax:.2f} {total.currency}")
        y -= 14
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawRightString(430, y, "Total:")
        pdf.drawRightString(540, y, f"{total.amount:.2f} {total.currency}")
        y -= 20
        pdf.setFont("Helvetica", 9)
        pdf.drawString(40, y, f"Terminos: {invoice.fiscal.payment_terms}")

        pdf.save()
        return output.getvalue()

    def render_thermal_text(self, invoice: Invoice, width: int = 40) -> str:
        total = self._invoice_service.total(invoice)
        subtotal = self._subtotal(invoice)
        tax = total.amount - subtotal
        issue_date = (
            str(invoice.fiscal.issue_date)
            if invoice.fiscal.issue_date is not None
            else "N/A"
        )
        issuer_name = invoice.issuer.name if invoice.issuer else "N/A"
        customer_name = invoice.customer.name if invoice.customer else "N/A"

        lines: list[str] = []
        lines.append(self._center("FACTURA", width))
        lines.append("-" * width)
        lines.append(f"No: {invoice.invoice_id}")
        lines.append(f"Sec Fiscal: {invoice.fiscal.fiscal_sequence or 'N/A'}")
        lines.append(f"Fecha: {issue_date}")
        lines.append(f"Emisor: {issuer_name}")
        lines.append(f"Cliente: {customer_name}")
        lines.append("-" * width)
        for item in invoice.lines:
            line_total = item.quantity * item.unit_price.amount
            lines.append(item.description[:width])
            lines.append(
                f"{item.quantity} x {item.unit_price.amount:.2f} = {line_total:.2f}"
            )
        lines.append("-" * width)
        lines.append(f"Subtotal: {subtotal:.2f} {total.currency}")
        lines.append(f"Impuesto: {tax:.2f} {total.currency}")
        lines.append(f"TOTAL:    {total.amount:.2f} {total.currency}")
        lines.append("-" * width)
        return "\n".join(lines)

    def _subtotal(self, invoice: Invoice) -> Decimal:
        return sum(
            (line.quantity * line.unit_price.amount for line in invoice.lines),
            start=Decimal("0"),
        )

    def _center(self, value: str, width: int) -> str:
        if len(value) >= width:
            return value
        padding = (width - len(value)) // 2
        return (" " * padding) + value
