"""Blueprint de facturacion."""

from __future__ import annotations

from decimal import Decimal
from io import BytesIO

from flask import Blueprint, jsonify, request, send_file

from syserp.admin import AdminService
from syserp.billing import BillingService
from syserp.reports import ReportFormat, ReportPayload, ReportService
from syserp.web.helpers import get_json_or_400


def create_billing_blueprint(
    billing_service: BillingService,
    admin_service: AdminService,
    report_service: ReportService | None = None,
) -> Blueprint:
    bp = Blueprint("billing", __name__, url_prefix="/api/billing")

    @bp.post("/price-lists")
    def create_price_list() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.price_lists.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            price_list = billing_service.create_price_list(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                name=str(payload["name"]),
                currency=str(payload["currency"]),
                items=[dict(item) for item in payload.get("items", [])],
                active=bool(payload.get("active", True)),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(price_list.as_dict()), 201

    @bp.post("/customers/loyalty")
    def set_billing_loyalty() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.loyalty.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            result = billing_service.set_loyalty_points(
                customer_id=str(payload["customer_id"]),
                points=Decimal(str(payload["points"])),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(result), 200

    @bp.post("/carriers")
    def create_billing_carrier() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.carriers.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            carrier = billing_service.create_carrier(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                name=str(payload["name"]),
                vehicle_plate=str(payload["vehicle_plate"]),
                vehicle_type=str(payload["vehicle_type"]),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(carrier.as_dict()), 201

    @bp.post("/documents")
    def create_billing_document() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.documents.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type=payload.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            document = billing_service.create_document(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                document_type=str(payload["document_type"]),
                customer_id=str(payload["customer_id"]),
                seller_id=str(payload.get("seller_id", "")),
                currency=str(payload.get("currency", "DOP")),
                exchange_rate=Decimal(str(payload.get("exchange_rate", "1"))),
                lines=[dict(item) for item in payload.get("lines", [])],
                installment_count=int(payload.get("installment_count", 1)),
                ncf_type=str(payload.get("ncf_type", "ncf")),
                route_group=str(payload.get("route_group", "")),
                route_id=str(payload.get("route_id", "")),
                zone=str(payload.get("zone", "")),
                customer_type=str(payload.get("customer_type", "")),
                encf_code=str(payload.get("encf_code", "")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(document.as_dict()), 201

    @bp.post("/documents/<document_id>/print")
    def print_billing_document(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = billing_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.print.write",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            document = billing_service.mark_printed(
                document_id=document_id,
                reprint=bool(payload.get("reprint", False)),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(document.as_dict()), 200

    @bp.post("/documents/<document_id>/cancel")
    def cancel_billing_document(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = billing_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.cancel.write",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            document = billing_service.cancel_document(
                document_id=document_id,
                reason=str(payload.get("reason", "annulled")),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(document.as_dict()), 200

    @bp.post("/documents/<document_id>/send-dgii")
    def send_billing_document_dgii(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = billing_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.dgii.send",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            document = billing_service.send_document_to_dgii(document_id=document_id)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(document.as_dict()), 200

    @bp.post("/dgii/encf/unused/cancel")
    def cancel_unused_encf_billing() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.dgii.unused_cancel",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            result = billing_service.cancel_unused_encf(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                encf_codes=[str(code) for code in payload.get("encf_codes", [])],
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(result), 200

    @bp.post("/documents/<document_id>/send-email")
    def send_billing_document_email(document_id: str) -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = billing_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.email.send",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            document = billing_service.send_pdf_email(
                document_id=document_id,
                recipient_email=str(payload["recipient_email"]),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(document.as_dict()), 200

    @bp.get("/dispatch/report")
    def get_billing_dispatch_report() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.dispatch.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        rows = billing_service.dispatch_report(company_id=company_id, branch_id=branch_id)
        return jsonify(rows), 200

    @bp.get("/dgii/607")
    def get_billing_607() -> object:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        output_format = request.args.get("format", "excel").strip().lower()
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.dgii.607.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        rows = billing_service.dgii_607_rows(company_id=company_id, branch_id=branch_id)
        if output_format == "txt":
            txt = billing_service.dgii_txt(rows)
            return send_file(
                BytesIO(txt.encode("utf-8")),
                mimetype="text/plain",
                as_attachment=True,
                download_name="dgii_607.txt",
            )
        if report_service is None:
            return jsonify({"error": "Report service not available"}), 500
        try:
            report_format = ReportFormat.from_value(output_format)
            report_bytes = report_service.generate(
                ReportPayload(
                    title="DGII 607",
                    columns=["encf_code", "customer_id", "ncf_type", "total", "status", "created_at"],
                    rows=rows,
                ),
                report_format,
            )
        except (ValueError, RuntimeError) as exc:
            return jsonify({"error": str(exc)}), 400
        mime_map = {
            ReportFormat.CSV: "text/csv",
            ReportFormat.EXCEL: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ReportFormat.PDF: "application/pdf",
        }
        ext_map = {ReportFormat.CSV: "csv", ReportFormat.EXCEL: "xlsx", ReportFormat.PDF: "pdf"}
        return send_file(
            BytesIO(report_bytes),
            mimetype=mime_map[report_format],
            as_attachment=True,
            download_name=f"dgii_607.{ext_map[report_format]}",
        )

    @bp.get("/dgii/608")
    def get_billing_608() -> object:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        output_format = request.args.get("format", "excel").strip().lower()
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.dgii.608.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        rows = billing_service.dgii_608_rows(company_id=company_id, branch_id=branch_id)
        if output_format == "txt":
            txt = billing_service.dgii_txt(rows)
            return send_file(
                BytesIO(txt.encode("utf-8")),
                mimetype="text/plain",
                as_attachment=True,
                download_name="dgii_608.txt",
            )
        if report_service is None:
            return jsonify({"error": "Report service not available"}), 500
        try:
            report_format = ReportFormat.from_value(output_format)
            report_bytes = report_service.generate(
                ReportPayload(
                    title="DGII 608",
                    columns=["encf_code", "document_id", "status", "reason", "created_at"],
                    rows=rows,
                ),
                report_format,
            )
        except (ValueError, RuntimeError) as exc:
            return jsonify({"error": str(exc)}), 400
        mime_map = {
            ReportFormat.CSV: "text/csv",
            ReportFormat.EXCEL: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ReportFormat.PDF: "application/pdf",
        }
        ext_map = {ReportFormat.CSV: "csv", ReportFormat.EXCEL: "xlsx", ReportFormat.PDF: "pdf"}
        return send_file(
            BytesIO(report_bytes),
            mimetype=mime_map[report_format],
            as_attachment=True,
            download_name=f"dgii_608.{ext_map[report_format]}",
        )

    @bp.get("/audit")
    def get_billing_audit() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = _ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.audit.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        limit = request.args.get("limit", default=100, type=int)
        return jsonify(billing_service.list_audit_events(limit=limit)), 200

    return bp


def _ensure_billing_access(
    admin_service: AdminService,
    required_process: str,
    company_id: object | None = None,
    branch_id: object | None = None,
    document_type: object | None = None,
) -> tuple[object, int] | None:
    from syserp.web.blueprints.auth import ensure_billing_access
    return ensure_billing_access(
        admin_service=admin_service,
        required_process=required_process,
        company_id=company_id,
        branch_id=branch_id,
        document_type=document_type,
    )
