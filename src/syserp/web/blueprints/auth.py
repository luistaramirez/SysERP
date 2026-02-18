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
