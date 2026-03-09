from __future__ import annotations

import logging
from flask import Flask, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from syserp.config import get_config
from syserp.web.blueprints import (
    MODULE_ENDPOINT_PERMISSIONS,
    create_admin_blueprint,
    ensure_module_access,
)
from syserp.web.blueprints.accounting_bp import create_accounting_blueprint
from syserp.web.blueprints.ap_bp import create_ap_blueprint
from syserp.web.blueprints.ar_bp import create_ar_blueprint
from syserp.web.blueprints.billing_bp import create_billing_blueprint
from syserp.web.blueprints.fiscal_bp import create_fiscal_blueprint
from syserp.web.blueprints.fa_bp import create_fa_blueprint
from syserp.web.blueprints.hr_bp import create_hr_blueprint
from syserp.web.blueprints.invoices_bp import create_invoices_blueprint
from syserp.web.blueprints.isupply_bp import create_isupply_blueprint
from syserp.web.blueprints.reports_bp import create_reports_blueprint
from syserp.web.helpers import log_request_error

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
from syserp.reports import ReportService
from syserp.sales import InvoicePrintService


def create_app() -> Flask:
    app = Flask(__name__)
    config = get_config()

    limiter = Limiter(
        key_func=get_remote_address,
        storage_uri=config.rate_limit_storage_url,
        default_limits=[config.rate_limit_default],
        enabled=config.rate_limit_enabled,
    )
    limiter.init_app(app)

    selector = CountryTaxSelector([DominicanRepublicTaxEngine(), MexicoTaxEngine()])
    report_service = ReportService()
    invoice_print_service = InvoicePrintService()
    payroll_service = PayrollService()
    inventory_service = InventoryService()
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
    app.register_blueprint(create_billing_blueprint(billing_service, admin_service, report_service))
    app.register_blueprint(create_ap_blueprint(ap_service, admin_service, report_service))
    app.register_blueprint(create_isupply_blueprint(is_service, admin_service))
    app.register_blueprint(create_ar_blueprint(ar_service, admin_service))
    app.register_blueprint(create_fa_blueprint(fa_service, admin_service, report_service))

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
