from __future__ import annotations

import csv
from dataclasses import dataclass
from enum import Enum
from io import BytesIO, StringIO
from typing import Any


class ReportFormat(str, Enum):
    PDF = "pdf"
    EXCEL = "excel"
    CSV = "csv"

    @classmethod
    def from_value(cls, value: str) -> "ReportFormat":
        normalized = value.strip().lower()
        aliases = {"xlsx": cls.EXCEL, "xls": cls.EXCEL}
        if normalized in aliases:
            return aliases[normalized]
        return cls(normalized)


@dataclass(slots=True)
class ReportPayload:
    title: str
    columns: list[str]
    rows: list[dict[str, Any]]


class ReportService:
    def generate(self, payload: ReportPayload, report_format: ReportFormat) -> bytes:
        if report_format == ReportFormat.CSV:
            return self._to_csv(payload)
        if report_format == ReportFormat.EXCEL:
            return self._to_excel(payload)
        if report_format == ReportFormat.PDF:
            return self._to_pdf(payload)
        raise ValueError(f"Unsupported format: {report_format}")

    def _to_csv(self, payload: ReportPayload) -> bytes:
        buffer = StringIO()
        writer = csv.writer(buffer)
        writer.writerow(payload.columns)
        for row in payload.rows:
            writer.writerow([row.get(column, "") for column in payload.columns])
        return buffer.getvalue().encode("utf-8")

    def _to_excel(self, payload: ReportPayload) -> bytes:
        try:
            from openpyxl import Workbook
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "Excel export requires openpyxl. Install with: pip install -e .[reports]"
            ) from exc

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = payload.title[:31] if payload.title else "Report"
        worksheet.append(payload.columns)
        for row in payload.rows:
            worksheet.append([row.get(column, "") for column in payload.columns])

        output = BytesIO()
        workbook.save(output)
        return output.getvalue()

    def _to_pdf(self, payload: ReportPayload) -> bytes:
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfgen import canvas
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "PDF export requires reportlab. Install with: pip install -e .[reports]"
            ) from exc

        output = BytesIO()
        pdf = canvas.Canvas(output, pagesize=letter)
        width, height = letter
        y = height - 50

        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(40, y, payload.title or "Report")
        y -= 30

        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(40, y, " | ".join(payload.columns))
        y -= 18
        pdf.setFont("Helvetica", 10)

        for row in payload.rows:
            line = " | ".join(str(row.get(column, "")) for column in payload.columns)
            pdf.drawString(40, y, line[:120])
            y -= 16
            if y < 40:
                pdf.showPage()
                y = height - 40
                pdf.setFont("Helvetica", 10)

        pdf.save()
        return output.getvalue()
