"""Blueprint de Cuentas por Pagar."""

from __future__ import annotations

from decimal import Decimal
from io import BytesIO

from flask import Blueprint, jsonify, request, send_file

from syserp.admin import AdminService
from syserp.ap import AccountsPayableService
from syserp.reports import ReportFormat, ReportPayload, ReportService
from syserp.web.helpers import get_json_or_400


def create_ap_blueprint(
    ap_service: AccountsPayableService,
    admin_service: AdminService,
    report_service: ReportService | None = None,
) -> Blueprint:
    bp = Blueprint("ap", __name__, url_prefix="/api/ap")

    @bp.post("/suppliers")
    def create_ap_supplier() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.suppliers.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            supplier = ap_service.create_supplier(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                name=str(payload["name"]),
                accounting_type=str(payload.get("accounting_type", "general")),
                currency=str(payload.get("currency", "DOP")),
                informal=bool(payload.get("informal", False)),
                ncf_prefix=str(payload.get("ncf_prefix", "B11")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(supplier.as_dict()), 201

    @bp.post("/documents")
    def create_ap_document() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.documents.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type=payload.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            document = ap_service.create_document(
                supplier_id=str(payload["supplier_id"]),
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                document_type=str(payload["document_type"]),
                amount=Decimal(str(payload["amount"])),
                currency=str(payload.get("currency", "DOP")),
                encf_code=str(payload.get("encf_code", "")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(document.as_dict()), 201

    @bp.post("/documents/<document_id>/payments")
    def create_ap_payment(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = ap_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.payments.write",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            result = ap_service.apply_payment(
                document_id=document_id,
                amount=Decimal(str(payload["amount"])),
                generate_bank_request=bool(payload.get("generate_bank_request", True)),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(result), 200

    @bp.post("/credits/apply")
    def apply_ap_credit() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.credits.apply",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            result = ap_service.apply_credit(
                source_document_id=str(payload["source_document_id"]),
                target_document_id=str(payload["target_document_id"]),
                amount=Decimal(str(payload["amount"])),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(result), 200

    @bp.post("/documents/<document_id>/adjust-minor-balance")
    def adjust_ap_minor_balance(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = ap_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.adjustments.write",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            document = ap_service.adjust_minor_balance(
                document_id=document_id,
                max_adjustment=Decimal(str(payload.get("max_adjustment", "1.00"))),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(document.as_dict()), 200

    @bp.post("/documents/<document_id>/lock")
    def set_ap_payment_lock(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = ap_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.payments.lock",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            document = ap_service.set_payment_lock(
                document_id=document_id,
                locked=bool(payload.get("locked", True)),
                reason=str(payload.get("reason", "")),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(document.as_dict()), 200

    @bp.post("/documents/<document_id>/reverse")
    def reverse_ap_document(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = ap_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.documents.reverse",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            document = ap_service.reverse_document(
                document_id=document_id,
                reason=str(payload.get("reason", "")),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(document.as_dict()), 200

    @bp.post("/supports")
    def create_ap_support() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.supports.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            support = ap_service.register_support_file(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                document_id=str(payload["document_id"]),
                file_name=str(payload["file_name"]),
                file_kind=str(payload.get("file_kind", "daily_support")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(support.as_dict()), 201

    @bp.post("/dgii/purchases/encf")
    def send_ap_purchase_encf() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = ap_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing = {}
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.dgii.purchase.send",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type") or "invoice",
        )
        if auth_error is not None:
            return auth_error
        try:
            document = ap_service.send_purchase_encf(
                document_id=str(payload["document_id"]),
                encf_code=str(payload["encf_code"]),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(document.as_dict()), 200

    @bp.post("/dgii/approve")
    def approve_ap_encf() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = ap_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing = {}
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.dgii.approval.send",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type") or "invoice",
        )
        if auth_error is not None:
            return auth_error
        try:
            result = ap_service.approve_encf(
                document_id=str(payload["document_id"]),
                approval_code=str(payload["approval_code"]),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(result), 200

    @bp.get("/reports/documents")
    def get_ap_documents_report() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.reports.documents.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        try:
            rows = ap_service.report_documents(
                company_id=company_id,
                branch_id=branch_id,
                currency=str(request.args.get("currency", "DOP")),
                usd_rate=Decimal(str(request.args.get("usd_rate", "58"))),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(rows), 200

    @bp.get("/aging")
    def get_ap_aging() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.aging.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        return jsonify(ap_service.aging_rows(company_id=company_id, branch_id=branch_id)), 200

    @bp.get("/export/documents")
    def export_ap_documents() -> object:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        output_format = request.args.get("format", "excel").strip().lower()
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.export.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        if report_service is None:
            return jsonify({"error": "Report service not available"}), 500
        try:
            report_format = ReportFormat.from_value(output_format)
            rows = ap_service.report_documents(
                company_id=company_id,
                branch_id=branch_id,
                currency=str(request.args.get("currency", "DOP")),
                usd_rate=Decimal(str(request.args.get("usd_rate", "58"))),
            )
            report_bytes = report_service.generate(
                ReportPayload(
                    title="Cuentas por Pagar",
                    columns=[
                        "document_id",
                        "supplier_id",
                        "document_type",
                        "status",
                        "currency",
                        "amount",
                        "balance",
                        "encf_code",
                        "dgii_status",
                        "payment_locked",
                        "created_at",
                    ],
                    rows=rows,
                ),
                report_format,
            )
        except (RuntimeError, ValueError) as exc:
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
            download_name=f"ap_documents.{ext_map[report_format]}",
        )

    @bp.get("/dgii/606")
    def get_ap_606() -> object:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        output_format = request.args.get("format", "excel").strip().lower()
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.dgii.606.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        rows = ap_service.dgii_606_rows(company_id=company_id, branch_id=branch_id)
        if output_format == "txt":
            txt = ap_service.dgii_txt(rows)
            return send_file(
                BytesIO(txt.encode("utf-8")),
                mimetype="text/plain",
                as_attachment=True,
                download_name="dgii_606.txt",
            )
        if report_service is None:
            return jsonify({"error": "Report service not available"}), 500
        try:
            report_format = ReportFormat.from_value(output_format)
            report_bytes = report_service.generate(
                ReportPayload(
                    title="DGII 606",
                    columns=[
                        "encf_code",
                        "supplier_id",
                        "document_type",
                        "amount",
                        "status",
                        "dgii_status",
                        "created_at",
                    ],
                    rows=rows,
                ),
                report_format,
            )
        except (RuntimeError, ValueError) as exc:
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
            download_name=f"dgii_606.{ext_map[report_format]}",
        )

    @bp.get("/documents/<document_id>/withholding-certificate")
    def get_ap_withholding_certificate(document_id: str) -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        try:
            existing = ap_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.withholding.read",
            company_id=existing.get("company_id") or company_id,
            branch_id=existing.get("branch_id") or branch_id,
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            certificate = ap_service.withholding_certificate(
                document_id=document_id,
                retention_rate=Decimal(str(request.args.get("retention_rate", "0.10"))),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(certificate), 200

    @bp.get("/audit")
    def get_ap_audit() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = _ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.audit.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        limit = request.args.get("limit", default=100, type=int)
        return jsonify(ap_service.list_audit_events(limit=limit)), 200

    return bp


def _ensure_ap_access(
    admin_service: AdminService,
    required_process: str,
    company_id: object | None = None,
    branch_id: object | None = None,
    document_type: object | None = None,
) -> tuple[object, int] | None:
    from syserp.web.blueprints.auth import ensure_ap_access
    return ensure_ap_access(
        admin_service=admin_service,
        required_process=required_process,
        company_id=company_id,
        branch_id=branch_id,
        document_type=document_type,
    )
