"""Helpers de autorización para blueprints."""

from __future__ import annotations

from collections.abc import Iterable

from flask import jsonify, request

from syserp.admin import AdminService


# Endpoint (blueprint.view_name o nombre de vista en app) -> permiso requerido
MODULE_ENDPOINT_PERMISSIONS: dict[str, str] = {
    # Blueprint admin
    "admin.list_roles": "admin.roles.read",
    "admin.create_role": "admin.roles.write",
    "admin.update_role": "admin.roles.write",
    "admin.delete_role": "admin.roles.write",
    "admin.list_users": "admin.users.read",
    "admin.create_user": "admin.users.write",
    "admin.update_user": "admin.users.write",
    "admin.set_user_active": "admin.users.write",
    "admin.delete_user": "admin.users.write",
    # Blueprint billing
    "billing.create_price_list": "billing.price_lists.write",
    "billing.set_billing_loyalty": "billing.loyalty.write",
    "billing.create_billing_carrier": "billing.carriers.write",
    "billing.create_billing_document": "billing.documents.write",
    "billing.print_billing_document": "billing.print.write",
    "billing.cancel_billing_document": "billing.cancel.write",
    "billing.send_billing_document_dgii": "billing.dgii.send",
    "billing.cancel_unused_encf_billing": "billing.dgii.unused_cancel",
    "billing.send_billing_document_email": "billing.email.send",
    "billing.get_billing_dispatch_report": "billing.dispatch.read",
    "billing.get_billing_607": "billing.dgii.607.read",
    "billing.get_billing_608": "billing.dgii.608.read",
    "billing.get_billing_audit": "billing.audit.read",
    # Blueprint ap
    "ap.create_ap_supplier": "ap.suppliers.write",
    "ap.create_ap_document": "ap.documents.write",
    "ap.create_ap_payment": "ap.payments.write",
    "ap.apply_ap_credit": "ap.credits.apply",
    "ap.adjust_ap_minor_balance": "ap.adjustments.write",
    "ap.set_ap_payment_lock": "ap.payments.lock",
    "ap.reverse_ap_document": "ap.documents.reverse",
    "ap.create_ap_support": "ap.supports.write",
    "ap.send_ap_purchase_encf": "ap.dgii.purchase.send",
    "ap.approve_ap_encf": "ap.dgii.approval.send",
    "ap.get_ap_documents_report": "ap.reports.documents.read",
    "ap.get_ap_aging": "ap.aging.read",
    "ap.export_ap_documents": "ap.export.read",
    "ap.get_ap_606": "ap.dgii.606.read",
    "ap.get_ap_withholding_certificate": "ap.withholding.read",
    "ap.get_ap_audit": "ap.audit.read",
    # Blueprint isupply
    "is.create_is_product": "is.products.write",
    "is.create_is_movement": "is.movements.write",
    "is.create_is_transfer": "is.transfers.write",
    "is.create_is_return": "is.returns.write",
    "is.create_is_production_entry": "is.production.write",
    "is.get_is_stock_report": "is.reports.stock.read",
    "is.get_is_dimension_report": "is.reports.dimension.read",
    "is.create_is_physical_count": "is.physical_count.write",
    "is.get_is_physical_count_history": "is.physical_count.read",
    "is.send_is_purchase_encf": "is.dgii.purchase.send",
    "is.send_is_return_encf": "is.dgii.return.send",
    "is.get_is_audit": "is.audit.read",
    # Blueprint ar
    "ar.assign_customer_route": "ar.routing.write",
    "ar.create_ar_document": "ar.documents.write",
    "ar.list_documents_for_collection": "ar.collection.read",
    "ar.apply_ar_payment": "ar.payments.write",
    "ar.apply_ar_credit": "ar.credits.write",
    "ar.get_ar_credit": "ar.credits.read",
    "ar.register_ar_future_check": "ar.checks.write",
    "ar.apply_due_ar_future_checks": "ar.checks.apply",
    "ar.register_ar_bounced_check": "ar.checks.bounced",
    "ar.schedule_ar_billing": "ar.billing.schedule",
    "ar.get_ar_aging": "ar.aging.read",
    "ar.calculate_ar_commissions": "ar.commissions.calculate",
    "ar.sync_ar_customer_master": "ar.master.sync",
    "ar.list_ar_audit": "ar.audit.read",
    "ar.list_ar_collector_control": "ar.collector_control.read",
    # Blueprint fa
    "fa.create_fa_asset": "fa.assets.write",
    "fa.create_fa_assets_batch": "fa.assets.batch.write",
    "fa.depreciate_fa_asset": "fa.depreciation.write",
    "fa.revalue_fa_asset": "fa.revaluation.write",
    "fa.transfer_fa_asset": "fa.transfer.write",
    "fa.send_fa_asset_to_inventory": "fa.inventory_output.write",
    "fa.get_fa_inventory": "fa.inventory.read",
    "fa.get_fa_asset_movements": "fa.movements.read",
    "fa.create_fa_deferred_expense": "fa.deferred.write",
    "fa.export_fa_assets": "fa.export.read",
    "fa.get_fa_audit": "fa.audit.read",
    # Blueprints fiscal, reports, invoices, accounting, hr
    "fiscal.compute_fiscal": "fiscal.compute",
    "reports.export_report": "reports.export",
    "invoices.print_invoice": "sales.invoices.print",
    "accounting.apply_inventory_movement": "accounting.inventory.write",
    "accounting.get_inventory_snapshot": "accounting.inventory.read",
    "hr.calculate_payroll": "hr.payroll.calculate",
    "hr.payroll_history": "hr.payroll.history.read",
    "hr.payroll_receipt": "hr.payroll.receipt",
    "hr.download_receipt": "hr.payroll.receipt.read",
    # Rutas aún en app.py (nombres legacy)
    "list_roles": "admin.roles.read",
    "create_role": "admin.roles.write",
    "update_role": "admin.roles.write",
    "delete_role": "admin.roles.write",
    "list_users": "admin.users.read",
    "create_user": "admin.users.write",
    "update_user": "admin.users.write",
    "set_user_active": "admin.users.write",
    "delete_user": "admin.users.write",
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


def ensure_module_access(
    admin_service: AdminService,
    required_permission: str,
    enforce: bool,
    endpoint: str,
    bootstrap_token: str,
) -> tuple[object, int] | None:
    if not enforce:
        return None
    bootstrap_endpoints = ("admin.create_role", "admin.create_user")
    if endpoint in bootstrap_endpoints and admin_service.user_count() == 0:
        provided_bootstrap = request.headers.get("X-Bootstrap-Token", "").strip()
        if bootstrap_token and provided_bootstrap != bootstrap_token:
            return jsonify({"error": "X-Bootstrap-Token header is required for admin bootstrap"}), 401
        return None
    user_id = request.headers.get("X-User-Id", "").strip()
    if not user_id:
        return jsonify({"error": "X-User-Id header is required"}), 401
    permissions = admin_service.permissions_for_user(user_id)
    if not permissions:
        return jsonify({"error": "User has no active permissions"}), 403
    if not _permission_granted(permissions, required_permission):
        return jsonify({"error": f"Missing permission: {required_permission}"}), 403
    return None


def ensure_ar_access(
    admin_service: AdminService,
    required_process: str,
    company_id: object | None = None,
    branch_id: object | None = None,
    document_type: object | None = None,
) -> tuple[object, int] | None:
    user_id = request.headers.get("X-User-Id", "").strip()
    if not user_id:
        return jsonify({"error": "X-User-Id header is required for AR endpoints"}), 401
    permissions = admin_service.permissions_for_user(user_id)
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


def ensure_fa_access(
    admin_service: AdminService,
    required_process: str,
    company_id: object | None = None,
    branch_id: object | None = None,
    document_type: object | None = None,
) -> tuple[object, int] | None:
    user_id = request.headers.get("X-User-Id", "").strip()
    if not user_id:
        return jsonify({"error": "X-User-Id header is required for FA endpoints"}), 401
    permissions = admin_service.permissions_for_user(user_id)
    if not permissions:
        return jsonify({"error": "User has no active permissions"}), 403
    normalized = {item.strip().lower() for item in permissions if item.strip()}
    if not _permission_granted(normalized, required_process):
        return jsonify({"error": f"Missing process permission: {required_process}"}), 403
    company = str(company_id or "").strip().lower()
    branch = str(branch_id or "").strip().lower()
    doc_type = str(document_type or "").strip().lower()
    if company and not _permission_granted(normalized, f"fa.company.{company}"):
        return jsonify({"error": f"Missing company permission: fa.company.{company}"}), 403
    if branch and not _permission_granted(normalized, f"fa.branch.{branch}"):
        return jsonify({"error": f"Missing branch permission: fa.branch.{branch}"}), 403
    if doc_type and not _permission_granted(normalized, f"fa.document_type.{doc_type}"):
        return jsonify({"error": f"Missing document type permission: fa.document_type.{doc_type}"}), 403
    return None


def ensure_billing_access(
    admin_service: AdminService,
    required_process: str,
    company_id: object | None = None,
    branch_id: object | None = None,
    document_type: object | None = None,
) -> tuple[object, int] | None:
    user_id = request.headers.get("X-User-Id", "").strip()
    if not user_id:
        return jsonify({"error": "X-User-Id header is required for Billing endpoints"}), 401
    permissions = admin_service.permissions_for_user(user_id)
    if not permissions:
        return jsonify({"error": "User has no active permissions"}), 403
    normalized = {item.strip().lower() for item in permissions if item.strip()}
    if not _permission_granted(normalized, required_process):
        return jsonify({"error": f"Missing process permission: {required_process}"}), 403
    company = str(company_id or "").strip().lower()
    branch = str(branch_id or "").strip().lower()
    doc_type = str(document_type or "").strip().lower()
    if company and not _permission_granted(normalized, f"billing.company.{company}"):
        return jsonify({"error": f"Missing company permission: billing.company.{company}"}), 403
    if branch and not _permission_granted(normalized, f"billing.branch.{branch}"):
        return jsonify({"error": f"Missing branch permission: billing.branch.{branch}"}), 403
    if doc_type and not _permission_granted(normalized, f"billing.document_type.{doc_type}"):
        return jsonify(
            {"error": f"Missing document type permission: billing.document_type.{doc_type}"}
        ), 403
    return None


def ensure_is_access(
    admin_service: AdminService,
    required_process: str,
    company_id: object | None = None,
    branch_id: object | None = None,
    document_type: object | None = None,
) -> tuple[object, int] | None:
    user_id = request.headers.get("X-User-Id", "").strip()
    if not user_id:
        return jsonify({"error": "X-User-Id header is required for IS endpoints"}), 401
    permissions = admin_service.permissions_for_user(user_id)
    if not permissions:
        return jsonify({"error": "User has no active permissions"}), 403
    normalized = {item.strip().lower() for item in permissions if item.strip()}
    if not _permission_granted(normalized, required_process):
        return jsonify({"error": f"Missing process permission: {required_process}"}), 403
    company = str(company_id or "").strip().lower()
    branch = str(branch_id or "").strip().lower()
    doc_type = str(document_type or "").strip().lower()
    if company and not _permission_granted(normalized, f"is.company.{company}"):
        return jsonify({"error": f"Missing company permission: is.company.{company}"}), 403
    if branch and not _permission_granted(normalized, f"is.branch.{branch}"):
        return jsonify({"error": f"Missing branch permission: is.branch.{branch}"}), 403
    if doc_type and not _permission_granted(normalized, f"is.document_type.{doc_type}"):
        return jsonify({"error": f"Missing document type permission: is.document_type.{doc_type}"}), 403
    return None


def ensure_ap_access(
    admin_service: AdminService,
    required_process: str,
    company_id: object | None = None,
    branch_id: object | None = None,
    document_type: object | None = None,
) -> tuple[object, int] | None:
    user_id = request.headers.get("X-User-Id", "").strip()
    if not user_id:
        return jsonify({"error": "X-User-Id header is required for AP endpoints"}), 401
    permissions = admin_service.permissions_for_user(user_id)
    if not permissions:
        return jsonify({"error": "User has no active permissions"}), 403
    normalized = {item.strip().lower() for item in permissions if item.strip()}
    if not _permission_granted(normalized, required_process):
        return jsonify({"error": f"Missing process permission: {required_process}"}), 403
    company = str(company_id or "").strip().lower()
    branch = str(branch_id or "").strip().lower()
    doc_type = str(document_type or "").strip().lower()
    if company and not _permission_granted(normalized, f"ap.company.{company}"):
        return jsonify({"error": f"Missing company permission: ap.company.{company}"}), 403
    if branch and not _permission_granted(normalized, f"ap.branch.{branch}"):
        return jsonify({"error": f"Missing branch permission: ap.branch.{branch}"}), 403
    if doc_type and not _permission_granted(normalized, f"ap.document_type.{doc_type}"):
        return jsonify({"error": f"Missing document type permission: ap.document_type.{doc_type}"}), 403
    return None
