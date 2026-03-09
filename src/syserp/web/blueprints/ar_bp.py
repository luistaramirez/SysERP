"""Blueprint de Cuentas por Cobrar."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from flask import Blueprint, jsonify, request

from syserp.admin import AdminService
from syserp.ar import AccountsReceivableService
from syserp.web.helpers import get_json_or_400


def create_ar_blueprint(
    ar_service: AccountsReceivableService,
    admin_service: AdminService,
) -> Blueprint:
    bp = Blueprint("ar", __name__, url_prefix="/api/ar")

    @bp.post("/customers/route")
    def assign_customer_route() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_ar_access(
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

    @bp.post("/documents")
    def create_ar_document() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_ar_access(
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

    @bp.get("/documents/collection")
    def list_documents_for_collection() -> tuple[object, int]:
        auth_error = _ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.collection.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        return jsonify(ar_service.get_collection_documents()), 200

    @bp.post("/payments")
    def apply_ar_payment() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing_document = ar_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing_document = {}
        auth_error = _ensure_ar_access(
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

    @bp.post("/credits/apply")
    def apply_ar_credit() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing_document = ar_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing_document = {}
        auth_error = _ensure_ar_access(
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

    @bp.get("/credits/<customer_id>")
    def get_ar_credit(customer_id: str) -> tuple[object, int]:
        auth_error = _ensure_ar_access(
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

    @bp.post("/checks/future")
    def register_ar_future_check() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing_document = ar_service.document_by_id(str(payload["document_id"]))
        except (KeyError, ValueError):
            existing_document = {}
        auth_error = _ensure_ar_access(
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

    @bp.post("/checks/future/apply")
    def apply_due_ar_future_checks() -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        auth_error = _ensure_ar_access(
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

    @bp.post("/checks/bounced")
    def register_ar_bounced_check() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_ar_access(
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

    @bp.post("/billing/schedule")
    def schedule_ar_billing() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_ar_access(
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

    @bp.get("/aging")
    def get_ar_aging() -> tuple[object, int]:
        auth_error = _ensure_ar_access(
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

    @bp.post("/commissions/calculate")
    def calculate_ar_commissions() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_ar_access(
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

    @bp.post("/customers/sync")
    def sync_ar_customer_master() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_ar_access(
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

    @bp.get("/audit")
    def list_ar_audit() -> tuple[object, int]:
        auth_error = _ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.audit.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        limit = request.args.get("limit", default=100, type=int)
        return jsonify(ar_service.list_audit_events(limit=limit)), 200

    @bp.get("/collectors/<collector_id>/documents")
    def list_ar_collector_control(collector_id: str) -> tuple[object, int]:
        auth_error = _ensure_ar_access(
            admin_service=admin_service,
            required_process="ar.collector_control.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        docs = ar_service.list_collector_document_control(collector_id=collector_id)
        return jsonify({"collector_id": collector_id.strip().upper(), "documents": docs}), 200

    return bp


def _ensure_ar_access(
    admin_service: AdminService,
    required_process: str,
    company_id: object | None = None,
    branch_id: object | None = None,
    document_type: object | None = None,
) -> tuple[object, int] | None:
    from syserp.web.blueprints.auth import ensure_ar_access
    return ensure_ar_access(
        admin_service=admin_service,
        required_process=required_process,
        company_id=company_id,
        branch_id=branch_id,
        document_type=document_type,
    )
