from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal
from io import BytesIO
import json
from flask import Flask, jsonify, request, send_file

from syserp.config import get_config
from syserp.web.blueprints import (
    MODULE_ENDPOINT_PERMISSIONS,
    create_admin_blueprint,
    ensure_ap_access,
    ensure_ar_access,
    ensure_billing_access,
    ensure_fa_access,
    ensure_is_access,
    ensure_module_access,
)
from syserp.web.blueprints.accounting_bp import create_accounting_blueprint
from syserp.web.blueprints.fiscal_bp import create_fiscal_blueprint
from syserp.web.blueprints.hr_bp import create_hr_blueprint
from syserp.web.blueprints.invoices_bp import create_invoices_blueprint
from syserp.web.blueprints.reports_bp import create_reports_blueprint
from syserp.web.helpers import get_json_or_400, log_request_error

from syserp.accounting import InventoryService
from syserp.admin import AdminService, SQLiteAdminRepository
from syserp.ap import AccountsPayableService, SQLiteAccountsPayableRepository
from syserp.ar import AccountsReceivableService, SQLiteAccountsReceivableRepository
from syserp.billing import BillingService, SQLiteBillingRepository
from syserp.fiscal.engine import CountryTaxSelector
from syserp.fiscal.implementations import DominicanRepublicTaxEngine, MexicoTaxEngine
from syserp.fa import FixedAssetsService, SQLiteFixedAssetsRepository
from syserp.hr import SQLitePayrollRepository, PayrollService
from syserp.isupply import InventorySupplyService, SQLiteInventorySupplyRepository
from syserp.reports import ReportFormat, ReportPayload, ReportService
from syserp.sales import InvoicePrintService


def create_app() -> Flask:
    app = Flask(__name__)
    selector = CountryTaxSelector([DominicanRepublicTaxEngine(), MexicoTaxEngine()])
    report_service = ReportService()
    invoice_print_service = InvoicePrintService()
    payroll_service = PayrollService()
    inventory_service = InventoryService()
    config = get_config()
    is_repo = _build_is_repository(config)
    if not config.skip_init_schema:
        is_repo.init_schema()
    is_service = InventorySupplyService(repository=is_repo)
    billing_repo = _build_billing_repository(config)
    if not config.skip_init_schema:
        billing_repo.init_schema()
    billing_service = BillingService(repository=billing_repo)
    ap_repo = _build_ap_repository(config)
    if not config.skip_init_schema:
        ap_repo.init_schema()
    ap_service = AccountsPayableService(repository=ap_repo)
    ar_repo = _build_ar_repository(config)
    if not config.skip_init_schema:
        ar_repo.init_schema()
    ar_service = AccountsReceivableService(repository=ar_repo)
    fa_repo = _build_fa_repository(config)
    if not config.skip_init_schema:
        fa_repo.init_schema()
    fa_service = FixedAssetsService(repository=fa_repo)
    payroll_repo = _build_payroll_repository(config)
    if not config.skip_init_schema:
        payroll_repo.init_schema()
    admin_repo = _build_admin_repository(config)
    admin_service = AdminService(admin_repo)
    admin_service.init_schema()
    enforce_module_security = config.enforce_module_security
    bootstrap_token = config.admin_bootstrap_token
    cors_origin = config.cors_origin or "*"

    app.register_blueprint(create_admin_blueprint(admin_service))
    app.register_blueprint(create_fiscal_blueprint(selector))
    app.register_blueprint(create_reports_blueprint(report_service))
    app.register_blueprint(create_invoices_blueprint(invoice_print_service))
    app.register_blueprint(create_accounting_blueprint(inventory_service))
    app.register_blueprint(create_hr_blueprint(payroll_service, payroll_repo, report_service))

    @app.after_request
    def add_cors_headers(response: object) -> object:
        if cors_origin:
            response.headers["Access-Control-Allow-Origin"] = cors_origin
        response.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = (
            "Content-Type,Authorization,X-User-Id,X-Company-Id,X-Branch-Id,X-Bootstrap-Token"
        )
        status = getattr(response, "status_code", None)
        if status is not None and status >= 400:
            log_request_error(status)
        return response

    @app.before_request
    def enforce_module_permissions() -> tuple[object, int] | None:
        if request.path.startswith("/api/ar/"):
            return None
        endpoint = request.endpoint or ""
        if endpoint in {"", "index", "health", "api_options", "static"}:
            return None
        required_permission = MODULE_ENDPOINT_PERMISSIONS.get(endpoint)
        if required_permission is None:
            return None
        return ensure_module_access(
            admin_service=admin_service,
            required_permission=required_permission,
            enforce=enforce_module_security,
            endpoint=endpoint,
            bootstrap_token=bootstrap_token,
        )

    @app.get("/")
    def index() -> tuple[dict[str, object], int]:
        return {
            "service": "syserp-web",
            "status": "ok",
            "docs": {
                "health": "/health",
                "fiscal_compute": "/api/fiscal/compute",
                "reports_export": "/api/reports/export",
                "invoices_print": "/api/invoices/print",
                "inventory_movement": "/api/accounting/inventory/move",
                "inventory_snapshot": "/api/accounting/inventory/<sku>",
                "ar_route_assignment": "/api/ar/customers/route",
                "ar_documents": "/api/ar/documents",
                "ar_payments": "/api/ar/payments",
                "ar_apply_credit": "/api/ar/credits/apply",
                "ar_future_checks": "/api/ar/checks/future",
                "ar_aging": "/api/ar/aging",
                "ar_commissions": "/api/ar/commissions/calculate",
                "billing_documents": "/api/billing/documents",
                "billing_price_lists": "/api/billing/price-lists",
                "billing_dispatch": "/api/billing/dispatch/report",
                "ap_suppliers": "/api/ap/suppliers",
                "ap_documents": "/api/ap/documents",
                "ap_reports": "/api/ap/reports/documents",
                "is_products": "/api/is/products",
                "is_movements": "/api/is/movements",
                "is_stock_report": "/api/is/reports/stock",
                "fa_assets": "/api/fa/assets",
                "fa_assets_batch": "/api/fa/assets/batch",
                "fa_inventory": "/api/fa/assets/inventory",
                "fa_deferred_expenses": "/api/fa/deferred-expenses",
                "payroll_calculate": "/api/hr/payroll/calculate",
                "payroll_receipt": "/api/hr/payroll/receipt",
                "admin_roles": "/api/admin/roles",
                "admin_users": "/api/admin/users",
            },
        }, 200

    @app.route("/api/<path:_path>", methods=["OPTIONS"])
    def api_options(_path: str) -> tuple[str, int]:
        return "", 204

    @app.get("/health")
    def health() -> tuple[dict[str, str], int]:
        return {"status": "ok", "service": "syserp-web"}, 200

    @app.post("/api/billing/price-lists")
    def create_billing_price_list() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_billing_access(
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

    @app.post("/api/billing/customers/loyalty")
    def set_billing_loyalty() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_billing_access(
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

    @app.post("/api/billing/carriers")
    def create_billing_carrier() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_billing_access(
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

    @app.post("/api/billing/documents")
    def create_billing_document() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_billing_access(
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

    @app.post("/api/billing/documents/<document_id>/print")
    def print_billing_document(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = billing_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = ensure_billing_access(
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

    @app.post("/api/billing/documents/<document_id>/cancel")
    def cancel_billing_document(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = billing_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = ensure_billing_access(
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

    @app.post("/api/billing/documents/<document_id>/send-dgii")
    def send_billing_document_dgii(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = billing_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = ensure_billing_access(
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

    @app.post("/api/billing/dgii/encf/unused/cancel")
    def cancel_unused_encf_billing() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_billing_access(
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

    @app.post("/api/billing/documents/<document_id>/send-email")
    def send_billing_document_email(document_id: str) -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = billing_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = ensure_billing_access(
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

    @app.get("/api/billing/dispatch/report")
    def get_billing_dispatch_report() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.dispatch.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        rows = billing_service.dispatch_report(company_id=company_id, branch_id=branch_id)
        return jsonify(rows), 200

    @app.get("/api/billing/dgii/607")
    def get_billing_607() -> object:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        output_format = request.args.get("format", "excel").strip().lower()
        auth_error = ensure_billing_access(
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

    @app.get("/api/billing/dgii/608")
    def get_billing_608() -> object:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        output_format = request.args.get("format", "excel").strip().lower()
        auth_error = ensure_billing_access(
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

    @app.get("/api/billing/audit")
    def get_billing_audit() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = ensure_billing_access(
            admin_service=admin_service,
            required_process="billing.audit.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        limit = request.args.get("limit", default=100, type=int)
        return jsonify(billing_service.list_audit_events(limit=limit)), 200

    @app.post("/api/ap/suppliers")
    def create_ap_supplier() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_ap_access(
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

    @app.post("/api/ap/documents")
    def create_ap_document() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_ap_access(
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

    @app.post("/api/ap/documents/<document_id>/payments")
    def create_ap_payment(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = ap_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = ensure_ap_access(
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

    @app.post("/api/ap/credits/apply")
    def apply_ap_credit() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_ap_access(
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

    @app.post("/api/ap/documents/<document_id>/adjust-minor-balance")
    def adjust_ap_minor_balance(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = ap_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = ensure_ap_access(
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

    @app.post("/api/ap/documents/<document_id>/lock")
    def set_ap_payment_lock(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = ap_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = ensure_ap_access(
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

    @app.post("/api/ap/documents/<document_id>/reverse")
    def reverse_ap_document(document_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = ap_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = ensure_ap_access(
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

    @app.post("/api/ap/supports")
    def create_ap_support() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_ap_access(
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

    @app.post("/api/ap/dgii/purchases/encf")
    def send_ap_purchase_encf() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = ap_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing = {}
        auth_error = ensure_ap_access(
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

    @app.post("/api/ap/dgii/approve")
    def approve_ap_encf() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = ap_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing = {}
        auth_error = ensure_ap_access(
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

    @app.get("/api/ap/reports/documents")
    def get_ap_documents_report() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = ensure_ap_access(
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

    @app.get("/api/ap/aging")
    def get_ap_aging() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.aging.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        return jsonify(ap_service.aging_rows(company_id=company_id, branch_id=branch_id)), 200

    @app.get("/api/ap/export/documents")
    def export_ap_documents() -> object:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        output_format = request.args.get("format", "excel").strip().lower()
        auth_error = ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.export.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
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

    @app.get("/api/ap/dgii/606")
    def get_ap_606() -> object:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        output_format = request.args.get("format", "excel").strip().lower()
        auth_error = ensure_ap_access(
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

    @app.get("/api/ap/documents/<document_id>/withholding-certificate")
    def get_ap_withholding_certificate(document_id: str) -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        try:
            existing = ap_service.document_by_id(document_id)
        except ValueError:
            existing = {}
        auth_error = ensure_ap_access(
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

    @app.get("/api/ap/audit")
    def get_ap_audit() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = ensure_ap_access(
            admin_service=admin_service,
            required_process="ap.audit.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        limit = request.args.get("limit", default=100, type=int)
        return jsonify(ap_service.list_audit_events(limit=limit)), 200

    @app.post("/api/is/products")
    def create_is_product() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.products.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type=payload.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            product = is_service.create_product(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                sku=str(payload["sku"]),
                name=str(payload["name"]),
                product_type=str(payload["product_type"]),
                accounting_type=str(payload.get("accounting_type", "general")),
                product_group=str(payload.get("product_group", "general")),
                line=str(payload.get("line", "general")),
                subline=str(payload.get("subline", "general")),
                serial_tracking=bool(payload.get("serial_tracking", False)),
                packages=[dict(item) for item in payload.get("packages", [])],
                combo_items=[dict(item) for item in payload.get("combo_items", [])],
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(product.as_dict()), 201

    @app.post("/api/is/movements")
    def create_is_movement() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.movements.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type=payload.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            movement = is_service.register_movement(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                product_id=str(payload["product_id"]),
                warehouse_id=str(payload["warehouse_id"]),
                movement_type=str(payload["movement_type"]),
                quantity=Decimal(str(payload["quantity"])),
                document_type=str(payload["document_type"]),
                unit_cost=Decimal(str(payload.get("unit_cost", "0"))),
                currency=str(payload.get("currency", "DOP")),
                serial_number=str(payload.get("serial_number", "")),
                reference_document_id=str(payload.get("reference_document_id", "")),
                reference_encf=str(payload.get("reference_encf", "")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(movement.as_dict()), 201

    @app.post("/api/is/transfers")
    def create_is_transfer() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.transfers.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type="transfer",
        )
        if auth_error is not None:
            return auth_error
        try:
            result = is_service.transfer_between_warehouses(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                product_id=str(payload["product_id"]),
                from_warehouse=str(payload["from_warehouse"]),
                to_warehouse=str(payload["to_warehouse"]),
                quantity=Decimal(str(payload["quantity"])),
                unit_cost=Decimal(str(payload.get("unit_cost", "0"))),
                serial_number=str(payload.get("serial_number", "")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(result), 200

    @app.post("/api/is/returns")
    def create_is_return() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.returns.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type="return_sale",
        )
        if auth_error is not None:
            return auth_error
        try:
            movement = is_service.register_sales_return(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                product_id=str(payload["product_id"]),
                warehouse_id=str(payload["warehouse_id"]),
                quantity=Decimal(str(payload["quantity"])),
                unit_cost=Decimal(str(payload.get("unit_cost", "0"))),
                reference_document_id=str(payload["reference_document_id"]),
                reference_encf=str(payload.get("reference_encf", "")),
                serial_number=str(payload.get("serial_number", "")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(movement.as_dict()), 200

    @app.post("/api/is/production-entry")
    def create_is_production_entry() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.production.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type="production_entry",
        )
        if auth_error is not None:
            return auth_error
        try:
            movement = is_service.register_production_entry(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                product_id=str(payload["product_id"]),
                warehouse_id=str(payload["warehouse_id"]),
                quantity=Decimal(str(payload["quantity"])),
                unit_cost=Decimal(str(payload.get("unit_cost", "0"))),
                serial_number=str(payload.get("serial_number", "")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(movement.as_dict()), 200

    @app.get("/api/is/reports/stock")
    def get_is_stock_report() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.reports.stock.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        currency = request.args.get("currency", "DOP")
        usd_rate = request.args.get("usd_rate", "58.0")
        rows = is_service.stock_report(
            company_id=company_id,
            branch_id=branch_id,
            currency=currency,
            usd_rate=Decimal(str(usd_rate)),
        )
        return jsonify(rows), 200

    @app.get("/api/is/reports/by-dimension")
    def get_is_dimension_report() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.reports.dimension.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        dimension = request.args.get("dimension", "product")
        try:
            rows = is_service.report_by_dimension(
                dimension=dimension,
                company_id=company_id,
                branch_id=branch_id,
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(rows), 200

    @app.post("/api/is/physical-counts")
    def create_is_physical_count() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.physical_count.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type="physical_count",
        )
        if auth_error is not None:
            return auth_error
        try:
            session = is_service.register_physical_count(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                warehouse_id=str(payload["warehouse_id"]),
                rows=[dict(item) for item in payload.get("rows", [])],
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(session.as_dict()), 201

    @app.get("/api/is/physical-counts/history")
    def get_is_physical_count_history() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.physical_count.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        rows = is_service.physical_count_history(company_id=company_id, branch_id=branch_id)
        return jsonify(rows), 200

    @app.post("/api/is/dgii/purchases/encf")
    def send_is_purchase_encf() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.dgii.purchase.send",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type="purchase_e41",
        )
        if auth_error is not None:
            return auth_error
        try:
            transmission = is_service.send_purchase_encf(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                reference_document_id=str(payload["reference_document_id"]),
                encf_code=str(payload["encf_code"]),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(transmission.as_dict()), 200

    @app.post("/api/is/dgii/returns/encf")
    def send_is_return_encf() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.dgii.return.send",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type="return_e34",
        )
        if auth_error is not None:
            return auth_error
        try:
            transmission = is_service.send_return_encf(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                reference_document_id=str(payload["reference_document_id"]),
                encf_code=str(payload["encf_code"]),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(transmission.as_dict()), 200

    @app.get("/api/is/audit")
    def get_is_audit() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = ensure_is_access(
            admin_service=admin_service,
            required_process="is.audit.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        limit = request.args.get("limit", default=100, type=int)
        return jsonify(is_service.list_audit_events(limit=limit)), 200

    @app.get("/api/accounting/inventory/<sku>")
    def get_inventory_snapshot(sku: str) -> tuple[object, int]:
        try:
            snapshot = inventory_service.get_snapshot(sku)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        movements = inventory_service.list_movements(sku=sku)
        return (
            jsonify(
                {
                    **snapshot.as_dict(),
                    "movements": [
                        {
                            "movement_id": movement.movement_id,
                            "movement_type": movement.movement_type,
                            "quantity": str(movement.quantity),
                            "reason": movement.reason,
                            "happened_at": movement.happened_at,
                        }
                        for movement in movements
                    ],
                }
            ),
            200,
        )

    @app.post("/api/ar/customers/route")
    def assign_customer_route() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.routing.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            assignment = ar_service.assign_route(
                customer_id=str(payload["customer_id"]),
                seller_id=str(payload["seller_id"]),
                route_group=str(payload.get("route_group", "GENERAL")),
                route_id=str(payload["route_id"]),
                visit_day=str(payload["visit_day"]),
                visit_order=int(payload["visit_order"]),
                zone=str(payload.get("zone", "")),
                customer_type=str(payload.get("customer_type", "general")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(assignment.as_dict()), 200

    @app.post("/api/ar/documents")
    def create_ar_document() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.documents.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type=payload.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            document = ar_service.create_document(
                document_type=str(payload["document_type"]),
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                customer_id=str(payload["customer_id"]),
                issue_date=date.fromisoformat(str(payload["issue_date"])),
                due_date=date.fromisoformat(str(payload["due_date"])),
                amount=Decimal(str(payload["amount"])),
                seller_id=str(payload.get("seller_id", "")),
                route_id=str(payload.get("route_id", "")),
                customer_type=str(payload.get("customer_type", "general")),
                zone=str(payload.get("zone", "")),
                fiscal_code=str(payload.get("fiscal_code", "")),
                notes=str(payload.get("notes", "")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(document.as_dict()), 201

    @app.get("/api/ar/documents/collection")
    def list_documents_for_collection() -> tuple[object, int]:
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.collection.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        return jsonify(ar_service.get_collection_documents()), 200

    @app.post("/api/ar/payments")
    def apply_ar_payment() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing_document = ar_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing_document = {}
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.payments.write",
            company_id=existing_document.get("company_id") or payload.get("company_id"),
            branch_id=existing_document.get("branch_id") or payload.get("branch_id"),
            document_type=existing_document.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            receipt, document, over_payment = ar_service.apply_payment(
                document_id=str(payload["document_id"]),
                amount=Decimal(str(payload["amount"])),
                payment_method=str(payload.get("payment_method", "cash")),
                collector_id=str(payload.get("collector_id", "")),
                bank_deposit=bool(payload.get("bank_deposit", False)),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return (
            jsonify(
                {
                    "receipt": receipt.as_dict(),
                    "document": document.as_dict(),
                    "over_payment_credit": str(over_payment),
                }
            ),
            200,
        )

    @app.post("/api/ar/credits/apply")
    def apply_ar_credit() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing_document = ar_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing_document = {}
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.credits.write",
            company_id=existing_document.get("company_id"),
            branch_id=existing_document.get("branch_id"),
            document_type=existing_document.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            result = ar_service.apply_customer_credit(
                customer_id=str(payload["customer_id"]),
                document_id=str(payload["document_id"]),
                amount=Decimal(str(payload["amount"])),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(result), 200

    @app.get("/api/ar/credits/<customer_id>")
    def get_ar_credit(customer_id: str) -> tuple[object, int]:
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.credits.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        return (
            jsonify(
                {
                    "customer_id": customer_id.strip().upper(),
                    "credit_balance": ar_service.customer_credit_balance(customer_id),
                }
            ),
            200,
        )

    @app.post("/api/ar/checks/future")
    def register_ar_future_check() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing_document = ar_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing_document = {}
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.checks.write",
            company_id=existing_document.get("company_id"),
            branch_id=existing_document.get("branch_id"),
            document_type=existing_document.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            check = ar_service.register_future_check(
                customer_id=str(payload["customer_id"]),
                document_id=str(payload["document_id"]),
                amount=Decimal(str(payload["amount"])),
                check_number=str(payload["check_number"]),
                due_on=date.fromisoformat(str(payload["due_on"])),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(check.as_dict()), 201

    @app.post("/api/ar/checks/future/apply")
    def apply_due_ar_future_checks() -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.checks.apply",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        as_of_raw = str(payload.get("as_of", date.today().isoformat()))
        try:
            checks = ar_service.apply_due_future_checks(as_of=date.fromisoformat(as_of_raw))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(checks), 200

    @app.post("/api/ar/checks/bounced")
    def register_ar_bounced_check() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.checks.bounced",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            bounced = ar_service.register_bounced_check(
                check_id=str(payload["check_id"]),
                reason=str(payload.get("reason", "returned")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(bounced.as_dict()), 200

    @app.post("/api/ar/billing/schedule")
    def schedule_ar_billing() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.billing.schedule",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            schedule = ar_service.schedule_billing(
                customer_id=str(payload["customer_id"]),
                period=str(payload["period"]),
                amount=Decimal(str(payload["amount"])),
                next_run_on=date.fromisoformat(str(payload["next_run_on"])),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(schedule.as_dict()), 201

    @app.get("/api/ar/aging")
    def get_ar_aging() -> tuple[object, int]:
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.aging.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        as_of_raw = request.args.get("as_of", date.today().isoformat())
        try:
            as_of = date.fromisoformat(str(as_of_raw))
        except ValueError:
            return jsonify({"error": "as_of must be ISO date"}), 400
        rows = ar_service.aging_analysis(as_of=as_of)
        return jsonify({"as_of": as_of.isoformat(), "rows": rows}), 200

    @app.post("/api/ar/commissions/calculate")
    def calculate_ar_commissions() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.commissions.calculate",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            result = ar_service.calculate_commissions(
                method=str(payload["method"]),
                rate=Decimal(str(payload.get("rate", "0"))),
                seller_id=str(payload.get("seller_id", "")).strip() or None,
                collector_id=str(payload.get("collector_id", "")).strip() or None,
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(result), 200

    @app.post("/api/ar/customers/sync")
    def sync_ar_customer_master() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.master.sync",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        try:
            result = ar_service.sync_customer_master(
                customer_id=str(payload["customer_id"]),
                company_ids=[str(item) for item in payload.get("company_ids", [])],
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(result), 200

    @app.get("/api/ar/audit")
    def list_ar_audit() -> tuple[object, int]:
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.audit.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        limit = request.args.get("limit", default=100, type=int)
        return jsonify(ar_service.list_audit_events(limit=limit)), 200

    @app.get("/api/ar/collectors/<collector_id>/documents")
    def list_ar_collector_control(collector_id: str) -> tuple[object, int]:
        auth_error = ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.collector_control.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        docs = ar_service.list_collector_document_control(collector_id=collector_id)
        return jsonify({"collector_id": collector_id.strip().upper(), "documents": docs}), 200

    @app.post("/api/fa/assets")
    def create_fa_asset() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.assets.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type=payload.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            asset = fa_service.create_asset(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                asset_code=str(payload["asset_code"]),
                name=str(payload["name"]),
                accounting_type=str(payload.get("accounting_type", "general")),
                category=str(payload.get("category", "general")),
                department=str(payload.get("department", "")),
                responsible=str(payload.get("responsible", "")),
                depreciation_method=str(payload.get("depreciation_method", "category")),
                useful_life_months=int(payload["useful_life_months"]),
                purchase_amount=Decimal(str(payload["purchase_amount"])),
                residual_value=Decimal(str(payload.get("residual_value", "0"))),
                document_type=str(payload.get("document_type", "asset_entry")),
                status=str(payload.get("status", "active")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(asset.as_dict()), 201

    @app.post("/api/fa/assets/batch")
    def create_fa_assets_batch() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.assets.batch.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type=payload.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            items = payload["items"]
            if not isinstance(items, list) or not items:
                raise ValueError("items must be a non-empty list")
            created = fa_service.create_assets_batch([dict(item) for item in items])
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(created), 201

    @app.post("/api/fa/assets/<asset_id>/depreciation")
    def depreciate_fa_asset(asset_id: str) -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = fa_service.asset_by_id(asset_id)
        except ValueError:
            existing = {}
        auth_error = ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.depreciation.write",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            asset, movement = fa_service.register_depreciation(
                asset_id=asset_id,
                amount=Decimal(str(payload["amount"])),
                reason=str(payload.get("reason", "period_depreciation")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify({"asset": asset.as_dict(), "movement": movement.as_dict()}), 200

    @app.post("/api/fa/assets/<asset_id>/revaluation")
    def revalue_fa_asset(asset_id: str) -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = fa_service.asset_by_id(asset_id)
        except ValueError:
            existing = {}
        auth_error = ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.revaluation.write",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            asset, movement = fa_service.register_revaluation(
                asset_id=asset_id,
                amount=Decimal(str(payload["amount"])),
                reason=str(payload.get("reason", "revaluation")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify({"asset": asset.as_dict(), "movement": movement.as_dict()}), 200

    @app.post("/api/fa/assets/<asset_id>/transfer")
    def transfer_fa_asset(asset_id: str) -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = fa_service.asset_by_id(asset_id)
        except ValueError:
            existing = {}
        auth_error = ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.transfer.write",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            asset, movement = fa_service.transfer_asset(
                asset_id=asset_id,
                department=str(payload["department"]),
                responsible=str(payload["responsible"]),
                reason=str(payload.get("reason", "department_transfer")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify({"asset": asset.as_dict(), "movement": movement.as_dict()}), 200

    @app.post("/api/fa/assets/<asset_id>/send-to-inventory")
    def send_fa_asset_to_inventory(asset_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = fa_service.asset_by_id(asset_id)
        except ValueError:
            existing = {}
        auth_error = ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.inventory_output.write",
            company_id=existing.get("company_id") or payload.get("company_id"),
            branch_id=existing.get("branch_id") or payload.get("branch_id"),
            document_type=existing.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            asset, movement = fa_service.send_to_inventory(
                asset_id=asset_id,
                reason=str(payload.get("reason", "billing_output")),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify({"asset": asset.as_dict(), "movement": movement.as_dict()}), 200

    @app.get("/api/fa/assets/inventory")
    def get_fa_inventory() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.inventory.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        rows = fa_service.list_inventory_assets(company_id=company_id, branch_id=branch_id)
        return jsonify(rows), 200

    @app.get("/api/fa/assets/<asset_id>/movements")
    def get_fa_asset_movements(asset_id: str) -> tuple[object, int]:
        auth_error = ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.movements.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        rows = fa_service.list_asset_movements(asset_id=asset_id)
        return jsonify(rows), 200

    @app.post("/api/fa/deferred-expenses")
    def create_fa_deferred_expense() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.deferred.write",
            company_id=payload.get("company_id"),
            branch_id=payload.get("branch_id"),
            document_type=payload.get("document_type"),
        )
        if auth_error is not None:
            return auth_error
        try:
            item = fa_service.register_deferred_expense(
                company_id=str(payload["company_id"]),
                branch_id=str(payload["branch_id"]),
                expense_code=str(payload["expense_code"]),
                description=str(payload["description"]),
                total_amount=Decimal(str(payload["total_amount"])),
                start_date=date.fromisoformat(str(payload["start_date"])),
                months=int(payload["months"]),
                document_type=str(payload.get("document_type", "deferred_entry")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(item.as_dict()), 201

    @app.get("/api/fa/export/assets")
    def export_fa_assets() -> object:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.export.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        fmt = request.args.get("format", "excel")
        try:
            report_format = ReportFormat.from_value(fmt)
        except ValueError:
            return jsonify({"error": "Unsupported export format"}), 400
        rows = fa_service.export_assets_rows(company_id=company_id, branch_id=branch_id)
        payload = ReportPayload(
            title="Activos Fijos",
            columns=[
                "asset_code",
                "name",
                "company_id",
                "branch_id",
                "category",
                "department",
                "responsible",
                "status",
                "purchase_amount",
                "accumulated_depreciation",
                "net_book_value",
                "in_inventory",
            ],
            rows=rows,
        )
        try:
            report_bytes = report_service.generate(payload, report_format)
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
        return send_file(
            BytesIO(report_bytes),
            mimetype=mime_map[report_format],
            as_attachment=True,
            download_name=f"fixed_assets.{ext_map[report_format]}",
        )

    @app.get("/api/fa/audit")
    def get_fa_audit() -> tuple[object, int]:
        auth_error = ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.audit.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        limit = request.args.get("limit", default=100, type=int)
        return jsonify(fa_service.list_audit_events(limit=limit)), 200

    return app


def _build_payroll_repository(config: object) -> object:
    db_url = getattr(config, "db_url", "") or ""
    if db_url:
        try:
            from syserp.hr.orm_persistence import SQLAlchemyPayrollRepository
        except ModuleNotFoundError as exc:
            raise RuntimeError("Install ORM dependencies with: pip install -e \".[orm]\"") from exc
        return SQLAlchemyPayrollRepository(db_url=db_url)
    return SQLitePayrollRepository(db_path=getattr(config, "payroll_db_path", "syserp_payroll.db"))


def _build_admin_repository(config: object) -> object:
    return SQLiteAdminRepository(db_path=getattr(config, "admin_db_path", "syserp_admin.db"))


def _build_ar_repository(config: object) -> SQLiteAccountsReceivableRepository:
    return SQLiteAccountsReceivableRepository(db_path=getattr(config, "ar_db_path", "syserp_ar.db"))


def _build_billing_repository(config: object) -> SQLiteBillingRepository:
    return SQLiteBillingRepository(db_path=getattr(config, "billing_db_path", "syserp_billing.db"))


def _build_ap_repository(config: object) -> SQLiteAccountsPayableRepository:
    return SQLiteAccountsPayableRepository(db_path=getattr(config, "ap_db_path", "syserp_ap.db"))


def _build_is_repository(config: object) -> SQLiteInventorySupplyRepository:
    return SQLiteInventorySupplyRepository(db_path=getattr(config, "is_db_path", "syserp_is.db"))


def _build_fa_repository(config: object) -> SQLiteFixedAssetsRepository:
    return SQLiteFixedAssetsRepository(db_path=getattr(config, "fa_db_path", "syserp_fa.db"))


if __name__ == "__main__":
    create_app().run(debug=True)
