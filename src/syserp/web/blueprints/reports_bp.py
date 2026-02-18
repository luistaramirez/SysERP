"""Blueprint de exportación de reportes."""

from __future__ import annotations

from io import BytesIO

from flask import Blueprint, jsonify, send_file

from syserp.reports import ReportFormat, ReportPayload, ReportService
from syserp.web.helpers import get_json_or_400


def create_reports_blueprint(report_service: ReportService) -> Blueprint:
    bp = Blueprint("reports", __name__, url_prefix="/api/reports")

    @bp.post("/export")
    def export_report() -> object:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            report_format = ReportFormat.from_value(payload["format"])
        except ValueError:
            return jsonify({"error": "Unsupported report format"}), 400
        report_payload = ReportPayload(
            title=payload.get("title", "SYSERP Report"),
            columns=payload["columns"],
            rows=payload.get("rows", []),
        )
        try:
            report_bytes = report_service.generate(report_payload, report_format)
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 400

        mime_map = {
            ReportFormat.CSV: "text/csv",
            ReportFormat.EXCEL: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ReportFormat.PDF: "application/pdf",
        }
        ext_map = {
            ReportFormat.CSV: "csv",
            ReportFormat.EXCEL: "xlsx",
            ReportFormat.PDF: "pdf",
        }
        filename = payload.get("file_name", "report")
        extension = ext_map[report_format]
        return send_file(
            BytesIO(report_bytes),
            mimetype=mime_map[report_format],
            as_attachment=True,
            download_name=f"{filename}.{extension}",
        )

    return bp
