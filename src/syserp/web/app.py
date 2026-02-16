from __future__ import annotations

from datetime import date
from decimal import Decimal
from io import BytesIO
import json
import os
from collections.abc import Iterable

from flask import Flask, jsonify, request, send_file

from syserp.accounting import InventoryService
from syserp.admin import SQLiteAdminRepository
from syserp.ar import AccountsReceivableService, SQLiteAccountsReceivableRepository
from syserp.fiscal.engine import CountryTaxSelector, FiscalInvoicePayload
from syserp.fiscal.implementations import DominicanRepublicTaxEngine, MexicoTaxEngine
from syserp.hr import (
    DisciplinaryAction,
    Employee,
    PayrollFixedBonus,
    JobPosition,
    PayrollFixedDeduction,
    PayrollRateRule,
    SQLitePayrollRepository,
    PayrollService,
    Salary,
)
from syserp.reports import ReportFormat, ReportPayload, ReportService
from syserp.sales import (
    FiscalMetadata,
    Invoice,
    InvoiceLine,
    InvoicePrintService,
    Money,
    PartyTaxProfile,
)

MODULE_ENDPOINT_PERMISSIONS: dict[str, str] = {
    "compute_fiscal": "fiscal.compute",
    "export_report": "reports.export",
    "print_invoice": "sales.invoices.print",
    "apply_inventory_movement": "accounting.inventory.write",
    "get_inventory_snapshot": "accounting.inventory.read",
    "calculate_payroll": "hr.payroll.calculate",
    "payroll_history": "hr.payroll.history.read",
    "payroll_receipt": "hr.payroll.receipt",
    "download_receipt": "hr.payroll.receipt.read",
}


def create_app() -> Flask:
    app = Flask(__name__)
    selector = CountryTaxSelector([DominicanRepublicTaxEngine(), MexicoTaxEngine()])
    report_service = ReportService()
    invoice_print_service = InvoicePrintService()
    payroll_service = PayrollService()
    inventory_service = InventoryService()
    ar_repo = _build_ar_repository()
    ar_repo.init_schema()
    ar_service = AccountsReceivableService(repository=ar_repo)
    payroll_repo = _build_payroll_repository()
    payroll_repo.init_schema()
    admin_repo = _build_admin_repository()
    admin_repo.init_schema()
    enforce_module_security = _is_truthy(os.getenv("SYSERP_ENFORCE_MODULE_SECURITY", "0"))
    cors_origin = os.getenv("SYSERP_CORS_ORIGIN", "*")

    @app.after_request
    def add_cors_headers(response: object) -> object:
        response.headers["Access-Control-Allow-Origin"] = cors_origin
        response.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = (
            "Content-Type,Authorization,X-User-Id,X-Company-Id,X-Branch-Id"
        )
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
        return _ensure_module_access(
            admin_repo=admin_repo,
            required_permission=required_permission,
            enforce=enforce_module_security,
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

    @app.post("/api/fiscal/compute")
    def compute_fiscal() -> tuple[object, int]:
        payload = request.get_json(force=True)
        fiscal_payload = FiscalInvoicePayload(
            invoice_id=payload["invoice_id"],
            country_code=payload["country_code"],
            subtotal=Decimal(str(payload["subtotal"])),
        )
        engine = selector.select(fiscal_payload.country_code)
        result = engine.compute(fiscal_payload)
        return (
            jsonify(
                {
                    "tax_amount": str(result.tax_amount),
                    "fiscal_document_type": result.fiscal_document_type,
                    "provider": result.provider,
                }
            ),
            200,
        )

    @app.post("/api/reports/export")
    def export_report() -> object:
        payload = request.get_json(force=True)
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

    @app.post("/api/invoices/print")
    def print_invoice() -> object:
        payload = request.get_json(force=True)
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

    @app.post("/api/accounting/inventory/move")
    def apply_inventory_movement() -> tuple[object, int]:
        payload = request.get_json(force=True)
        try:
            movement, snapshot = inventory_service.apply_movement(
                sku=str(payload["sku"]),
                movement_type=str(payload["movement_type"]),
                quantity=Decimal(str(payload["quantity"])),
                reason=str(payload.get("reason", "")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return (
            jsonify(
                {
                    "movement": {
                        "movement_id": movement.movement_id,
                        "sku": movement.sku,
                        "movement_type": movement.movement_type,
                        "quantity": str(movement.quantity),
                        "reason": movement.reason,
                        "happened_at": movement.happened_at,
                    },
                    "snapshot": snapshot.as_dict(),
                }
            ),
            200,
        )

    @app.get("/api/admin/roles")
    def list_roles() -> tuple[object, int]:
        roles = admin_repo.list_roles()
        return jsonify([_role_as_dict(role) for role in roles]), 200

    @app.post("/api/admin/roles")
    def create_role() -> tuple[object, int]:
        payload = request.get_json(force=True)
        try:
            role = admin_repo.create_role(
                name=str(payload["name"]),
                permissions=[str(permission) for permission in payload.get("permissions", [])],
                role_id=str(payload.get("role_id", "")).strip() or None,
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(_role_as_dict(role)), 201

    @app.put("/api/admin/roles/<role_id>")
    def update_role(role_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True)
        try:
            role = admin_repo.update_role(
                role_id=role_id,
                name=str(payload["name"]),
                permissions=[str(permission) for permission in payload.get("permissions", [])],
            )
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 400
        except ValueError as exc:
            status = 404 if str(exc) == "Role not found" else 400
            return jsonify({"error": str(exc)}), status
        return jsonify(_role_as_dict(role)), 200

    @app.delete("/api/admin/roles/<role_id>")
    def delete_role(role_id: str) -> tuple[object, int]:
        try:
            admin_repo.delete_role(role_id)
        except ValueError as exc:
            status = 404 if str(exc) == "Role not found" else 400
            return jsonify({"error": str(exc)}), status
        return "", 204

    @app.get("/api/admin/users")
    def list_users() -> tuple[object, int]:
        users = admin_repo.list_users()
        return jsonify([_user_as_dict(user) for user in users]), 200

    @app.post("/api/admin/users")
    def create_user() -> tuple[object, int]:
        payload = request.get_json(force=True)
        try:
            user = admin_repo.create_user(
                full_name=str(payload["full_name"]),
                email=str(payload["email"]),
                status=str(payload.get("status", "active")),
                active=bool(payload.get("active", True)),
                role_ids=[str(role_id) for role_id in payload.get("role_ids", [])],
                user_id=str(payload.get("user_id", "")).strip() or None,
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(_user_as_dict(user)), 201

    @app.put("/api/admin/users/<user_id>")
    def update_user(user_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True)
        try:
            user = admin_repo.update_user(
                user_id=user_id,
                full_name=str(payload["full_name"]),
                email=str(payload["email"]),
                status=str(payload.get("status", "active")),
                active=bool(payload.get("active", True)),
                role_ids=[str(role_id) for role_id in payload.get("role_ids", [])],
            )
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 400
        except ValueError as exc:
            status = 404 if str(exc) == "User not found" else 400
            return jsonify({"error": str(exc)}), status
        return jsonify(_user_as_dict(user)), 200

    @app.post("/api/admin/users/<user_id>/active")
    def set_user_active(user_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True)
        try:
            user = admin_repo.set_user_active(
                user_id=user_id,
                active=bool(payload.get("active", True)),
            )
        except ValueError as exc:
            status = 404 if str(exc) == "User not found" else 400
            return jsonify({"error": str(exc)}), status
        return jsonify(_user_as_dict(user)), 200

    @app.delete("/api/admin/users/<user_id>")
    def delete_user(user_id: str) -> tuple[object, int]:
        try:
            admin_repo.delete_user(user_id)
        except ValueError as exc:
            status = 404 if str(exc) == "User not found" else 400
            return jsonify({"error": str(exc)}), status
        return "", 204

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
        payload = request.get_json(force=True)
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        payload = request.get_json(force=True)
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
            required_process="ar.collection.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        return jsonify(ar_service.get_collection_documents()), 200

    @app.post("/api/ar/payments")
    def apply_ar_payment() -> tuple[object, int]:
        payload = request.get_json(force=True)
        try:
            existing_document = ar_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing_document = {}
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        payload = request.get_json(force=True)
        try:
            existing_document = ar_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing_document = {}
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        payload = request.get_json(force=True)
        try:
            existing_document = ar_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing_document = {}
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        payload = request.get_json(force=True)
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        payload = request.get_json(force=True)
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        payload = request.get_json(force=True)
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        payload = request.get_json(force=True)
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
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
        auth_error = _ensure_ar_access(
            admin_repo=admin_repo,
            required_process="ar.collector_control.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        docs = ar_service.list_collector_document_control(collector_id=collector_id)
        return jsonify({"collector_id": collector_id.strip().upper(), "documents": docs}), 200

    @app.post("/api/hr/payroll/calculate")
    def calculate_payroll() -> tuple[object, int]:
        payload = request.get_json(force=True)
        try:
            employee = _employee_from_payload(payload["employee"])
            result = payroll_service.calculate_period_pay(
                employee=employee,
                worked_hours=_optional_decimal(payload, "worked_hours"),
                tax_rules=_rate_rules(payload.get("tax_rules", [])),
                withholding_rules=_rate_rules(payload.get("withholding_rules", [])),
                bonuses=_bonuses(payload.get("bonuses", [])),
                fixed_deductions=_fixed_deductions(payload.get("fixed_deductions", [])),
                disciplinary_actions=_disciplinary_actions(payload.get("disciplinary_actions", [])),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        response_payload = result.as_dict()
        if bool(payload.get("persist", False)):
            run_record = payroll_repo.save_payroll_run(employee, result, metadata=payload)
            response_payload["run_id"] = run_record.run_id
            response_payload["created_at"] = run_record.created_at
        return jsonify(response_payload), 200

    @app.get("/api/hr/payroll/history/<employee_id>")
    def payroll_history(employee_id: str) -> tuple[object, int]:
        limit = request.args.get("limit", default=50, type=int)
        runs = payroll_repo.list_runs(employee_id=employee_id, limit=limit)
        return jsonify([_run_record_as_dict(run) for run in runs]), 200

    @app.post("/api/hr/payroll/receipt")
    def payroll_receipt() -> object:
        payload = request.get_json(force=True)
        output_format = payload.get("format", "pdf").strip().lower()
        try:
            employee = _employee_from_payload(payload["employee"])
            result = payroll_service.calculate_period_pay(
                employee=employee,
                worked_hours=_optional_decimal(payload, "worked_hours"),
                tax_rules=_rate_rules(payload.get("tax_rules", [])),
                withholding_rules=_rate_rules(payload.get("withholding_rules", [])),
                bonuses=_bonuses(payload.get("bonuses", [])),
                fixed_deductions=_fixed_deductions(payload.get("fixed_deductions", [])),
                disciplinary_actions=_disciplinary_actions(payload.get("disciplinary_actions", [])),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

        base_file_name = payload.get("file_name", f"payroll_{employee.employee_id}")
        if output_format == "txt":
            output_bytes = payroll_service.payslip_text(employee, result).encode("utf-8")
            response = send_file(
                BytesIO(output_bytes),
                mimetype="text/plain",
                as_attachment=True,
                download_name=f"{base_file_name}.txt",
            )
            if bool(payload.get("persist", False)):
                run_id = str(payload.get("run_id", "")).strip()
                if not run_id:
                    run_record = payroll_repo.save_payroll_run(employee, result, metadata=payload)
                    run_id = run_record.run_id
                receipt_record = payroll_repo.save_signed_receipt(
                    run_id=run_id,
                    file_name=base_file_name,
                    output_format="txt",
                    mime_type="text/plain",
                    content=output_bytes,
                )
                response.headers["X-Receipt-Id"] = receipt_record.receipt_id
                response.headers["X-Receipt-SHA256"] = receipt_record.sha256
                response.headers["X-Receipt-Signature"] = receipt_record.signature
                response.headers["X-Payroll-Run-Id"] = run_id
            return response

        try:
            report_format = ReportFormat.from_value(output_format)
        except ValueError:
            return jsonify({"error": "Unsupported receipt format"}), 400

        report_payload = ReportPayload(
            title=f"Recibo de pago {employee.employee_id}",
            columns=["concepto", "valor"],
            rows=payroll_service.payslip_rows(employee, result),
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
        output_bytes = report_bytes
        mime_type = mime_map[report_format]
        extension = ext_map[report_format]
        response = send_file(
            BytesIO(output_bytes),
            mimetype=mime_type,
            as_attachment=True,
            download_name=f"{base_file_name}.{extension}",
        )
        if bool(payload.get("persist", False)):
            run_id = str(payload.get("run_id", "")).strip()
            if not run_id:
                run_record = payroll_repo.save_payroll_run(employee, result, metadata=payload)
                run_id = run_record.run_id
            receipt_record = payroll_repo.save_signed_receipt(
                run_id=run_id,
                file_name=base_file_name,
                output_format=output_format,
                mime_type=mime_type,
                content=output_bytes,
            )
            response.headers["X-Receipt-Id"] = receipt_record.receipt_id
            response.headers["X-Receipt-SHA256"] = receipt_record.sha256
            response.headers["X-Receipt-Signature"] = receipt_record.signature
            response.headers["X-Payroll-Run-Id"] = run_id
        return response

    @app.get("/api/hr/payroll/receipts/<receipt_id>")
    def download_receipt(receipt_id: str) -> object:
        lookup = payroll_repo.get_receipt(receipt_id)
        if lookup is None:
            return jsonify({"error": "Receipt not found"}), 404
        record, content = lookup
        response = send_file(
            BytesIO(content),
            mimetype=record.mime_type,
            as_attachment=True,
            download_name=f"{record.file_name}.{record.output_format}",
        )
        response.headers["X-Receipt-Id"] = record.receipt_id
        response.headers["X-Receipt-SHA256"] = record.sha256
        response.headers["X-Receipt-Signature"] = record.signature
        response.headers["X-Payroll-Run-Id"] = record.run_id
        return response

    return app


def _employee_from_payload(data: dict[str, object]) -> Employee:
    position_data = data["position"]
    salary_data = data["salary"]
    position = JobPosition(
        position_id=str(position_data["position_id"]),
        title=str(position_data["title"]),
        department=str(position_data["department"]),
    )
    salary = Salary(
        amount=Decimal(str(salary_data["amount"])),
        currency=str(salary_data["currency"]),
        periodicity=str(salary_data.get("periodicity", "monthly")),
    )
    return Employee(
        employee_id=str(data["employee_id"]),
        full_name=str(data["full_name"]),
        position=position,
        salary=salary,
        active=bool(data.get("active", True)),
    )


def _rate_rules(items: list[dict[str, object]]) -> list[PayrollRateRule]:
    return [
        PayrollRateRule(name=str(item["name"]), rate=Decimal(str(item["rate"])))
        for item in items
    ]


def _fixed_deductions(items: list[dict[str, object]]) -> list[PayrollFixedDeduction]:
    return [
        PayrollFixedDeduction(name=str(item["name"]), amount=Decimal(str(item["amount"])))
        for item in items
    ]


def _bonuses(items: list[dict[str, object]]) -> list[PayrollFixedBonus]:
    return [
        PayrollFixedBonus(name=str(item["name"]), amount=Decimal(str(item["amount"])))
        for item in items
    ]


def _disciplinary_actions(items: list[dict[str, object]]) -> list[DisciplinaryAction]:
    actions: list[DisciplinaryAction] = []
    for item in items:
        action_date_raw = item.get("action_date")
        action_date = date.fromisoformat(str(action_date_raw)) if action_date_raw else None
        actions.append(
            DisciplinaryAction(
                action_id=str(item["action_id"]),
                reason=str(item["reason"]),
                penalty_type=str(item.get("penalty_type", "fixed")),
                penalty_value=Decimal(str(item.get("penalty_value", "0"))),
                action_date=action_date,
                active=bool(item.get("active", True)),
            )
        )
    return actions


def _optional_decimal(payload: dict[str, object], key: str) -> Decimal | None:
    value = payload.get(key)
    if value is None:
        return None
    return Decimal(str(value))


def _run_record_as_dict(run: object) -> dict[str, object]:
    metadata = {}
    raw = getattr(run, "metadata_json", "{}")
    try:
        metadata = json.loads(raw)
    except ValueError:
        metadata = {"raw": raw}
    return {
        "run_id": getattr(run, "run_id"),
        "employee_id": getattr(run, "employee_id"),
        "period_type": getattr(run, "period_type"),
        "gross_pay": str(getattr(run, "gross_pay")),
        "net_pay": str(getattr(run, "net_pay")),
        "currency": getattr(run, "currency"),
        "created_at": getattr(run, "created_at"),
        "metadata": metadata,
    }


def _role_as_dict(role: object) -> dict[str, object]:
    return {
        "role_id": getattr(role, "role_id"),
        "name": getattr(role, "name"),
        "permissions": getattr(role, "permissions"),
        "created_at": getattr(role, "created_at"),
    }


def _user_as_dict(user: object) -> dict[str, object]:
    return {
        "user_id": getattr(user, "user_id"),
        "full_name": getattr(user, "full_name"),
        "email": getattr(user, "email"),
        "status": getattr(user, "status"),
        "active": bool(getattr(user, "active")),
        "role_ids": getattr(user, "role_ids"),
        "created_at": getattr(user, "created_at"),
        "updated_at": getattr(user, "updated_at"),
    }


def _build_payroll_repository() -> object:
    db_url = os.getenv("SYSERP_DB_URL", "").strip()
    if db_url:
        try:
            from syserp.hr.orm_persistence import SQLAlchemyPayrollRepository
        except ModuleNotFoundError as exc:
            raise RuntimeError("Install ORM dependencies with: pip install -e \".[orm]\"") from exc
        return SQLAlchemyPayrollRepository(db_url=db_url)
    return SQLitePayrollRepository(
        db_path=os.getenv("SYSERP_PAYROLL_DB_PATH", "syserp_payroll.db")
    )


def _build_admin_repository() -> object:
    return SQLiteAdminRepository(
        db_path=os.getenv("SYSERP_ADMIN_DB_PATH", "syserp_admin.db")
    )


def _build_ar_repository() -> SQLiteAccountsReceivableRepository:
    return SQLiteAccountsReceivableRepository(
        db_path=os.getenv("SYSERP_AR_DB_PATH", "syserp_ar.db")
    )


def _is_truthy(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _ensure_module_access(
    admin_repo: SQLiteAdminRepository,
    required_permission: str,
    enforce: bool,
) -> tuple[object, int] | None:
    if not enforce:
        return None
    user_id = request.headers.get("X-User-Id", "").strip()
    if not user_id:
        return jsonify({"error": "X-User-Id header is required"}), 401
    permissions = admin_repo.permissions_for_user(user_id)
    if not permissions:
        return jsonify({"error": "User has no active permissions"}), 403
    if not _permission_granted(permissions, required_permission):
        return jsonify({"error": f"Missing permission: {required_permission}"}), 403
    return None


def _ensure_ar_access(
    admin_repo: SQLiteAdminRepository,
    required_process: str,
    company_id: object | None = None,
    branch_id: object | None = None,
    document_type: object | None = None,
) -> tuple[object, int] | None:
    user_id = request.headers.get("X-User-Id", "").strip()
    if not user_id:
        return jsonify({"error": "X-User-Id header is required for AR endpoints"}), 401

    permissions = admin_repo.permissions_for_user(user_id)
    if not permissions:
        return jsonify({"error": "User has no active permissions"}), 403

    normalized = {item.strip().lower() for item in permissions if item.strip()}

    if not _permission_granted(normalized, required_process):
        return jsonify({"error": f"Missing process permission: {required_process}"}), 403

    company = str(company_id or "").strip().lower()
    branch = str(branch_id or "").strip().lower()
    doc_type = str(document_type or "").strip().lower()

    if company and not _permission_granted(normalized, f"ar.company.{company}"):
        return jsonify({"error": f"Missing company permission: ar.company.{company}"}), 403
    if branch and not _permission_granted(normalized, f"ar.branch.{branch}"):
        return jsonify({"error": f"Missing branch permission: ar.branch.{branch}"}), 403
    if doc_type and not _permission_granted(normalized, f"ar.document_type.{doc_type}"):
        return jsonify({"error": f"Missing document type permission: ar.document_type.{doc_type}"}), 403

    return None


def _permission_granted(granted_permissions: Iterable[str], required: str) -> bool:
    granted = set(granted_permissions)
    if "*" in granted:
        return True
    required_key = required.strip().lower()
    if required_key in granted:
        return True
    prefixes: list[str] = []
    chunks = required_key.split(".")
    for index in range(1, len(chunks)):
        prefixes.append(".".join(chunks[:index]) + ".*")
    return any(prefix in granted for prefix in prefixes)


if __name__ == "__main__":
    create_app().run(debug=True)
