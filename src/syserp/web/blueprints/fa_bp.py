"""Blueprint de Activos Fijos."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from io import BytesIO

from flask import Blueprint, jsonify, request, send_file

from syserp.admin import AdminService
from syserp.fa import FixedAssetsService
from syserp.reports import ReportFormat, ReportPayload, ReportService
from syserp.web.helpers import get_json_or_400


def create_fa_blueprint(
    fa_service: FixedAssetsService,
    admin_service: AdminService,
    report_service: ReportService | None = None,
) -> Blueprint:
    bp = Blueprint("fa", __name__, url_prefix="/api/fa")

    @bp.post("/assets")
    def create_fa_asset() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_fa_access(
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

    @bp.post("/assets/batch")
    def create_fa_assets_batch() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_fa_access(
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

    @bp.post("/assets/<asset_id>/depreciation")
    def depreciate_fa_asset(asset_id: str) -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = fa_service.asset_by_id(asset_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_fa_access(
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

    @bp.post("/assets/<asset_id>/revaluation")
    def revalue_fa_asset(asset_id: str) -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = fa_service.asset_by_id(asset_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_fa_access(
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

    @bp.post("/assets/<asset_id>/transfer")
    def transfer_fa_asset(asset_id: str) -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            existing = fa_service.asset_by_id(asset_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_fa_access(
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

    @bp.post("/assets/<asset_id>/send-to-inventory")
    def send_fa_asset_to_inventory(asset_id: str) -> tuple[object, int]:
        payload = request.get_json(force=True, silent=True) or {}
        try:
            existing = fa_service.asset_by_id(asset_id)
        except ValueError:
            existing = {}
        auth_error = _ensure_fa_access(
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

    @bp.get("/assets/inventory")
    def get_fa_inventory() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = _ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.inventory.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        rows = fa_service.list_inventory_assets(company_id=company_id, branch_id=branch_id)
        return jsonify(rows), 200

    @bp.get("/assets/<asset_id>/movements")
    def get_fa_asset_movements(asset_id: str) -> tuple[object, int]:
        auth_error = _ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.movements.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        rows = fa_service.list_asset_movements(asset_id=asset_id)
        return jsonify(rows), 200

    @bp.post("/deferred-expenses")
    def create_fa_deferred_expense() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_fa_access(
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

    @bp.get("/export/assets")
    def export_fa_assets() -> object:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = _ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.export.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        if report_service is None:
            return jsonify({"error": "Report service not available"}), 500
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

    @bp.get("/audit")
    def get_fa_audit() -> tuple[object, int]:
        auth_error = _ensure_fa_access(
            admin_service=admin_service,
            required_process="fa.audit.read",
            company_id=request.args.get("company_id"),
            branch_id=request.args.get("branch_id"),
        )
        if auth_error is not None:
            return auth_error
        limit = request.args.get("limit", default=100, type=int)
        return jsonify(fa_service.list_audit_events(limit=limit)), 200

    return bp


def _ensure_fa_access(
    admin_service: AdminService,
    required_process: str,
    company_id: object | None = None,
    branch_id: object | None = None,
    document_type: object | None = None,
) -> tuple[object, int] | None:
    from syserp.web.blueprints.auth import ensure_fa_access
    return ensure_fa_access(
        admin_service=admin_service,
        required_process=required_process,
        company_id=company_id,
        branch_id=branch_id,
        document_type=document_type,
    )
