"""Blueprint de Inventarios (Inventory Supply)."""

from __future__ import annotations

from decimal import Decimal

from flask import Blueprint, jsonify, request

from syserp.admin import AdminService
from syserp.isupply import InventorySupplyService
from syserp.web.helpers import get_json_or_400


def create_isupply_blueprint(
    is_service: InventorySupplyService,
    admin_service: AdminService,
) -> Blueprint:
    bp = Blueprint("is", __name__, url_prefix="/api/is")

    @bp.post("/products")
    def create_is_product() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_is_access(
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

    @bp.post("/movements")
    def create_is_movement() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_is_access(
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

    @bp.post("/transfers")
    def create_is_transfer() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_is_access(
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

    @bp.post("/returns")
    def create_is_return() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_is_access(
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

    @bp.post("/production-entry")
    def create_is_production_entry() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_is_access(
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

    @bp.get("/reports/stock")
    def get_is_stock_report() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = _ensure_is_access(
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

    @bp.get("/reports/by-dimension")
    def get_is_dimension_report() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = _ensure_is_access(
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

    @bp.post("/physical-counts")
    def create_is_physical_count() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_is_access(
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

    @bp.get("/physical-counts/history")
    def get_is_physical_count_history() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = _ensure_is_access(
            admin_service=admin_service,
            required_process="is.physical_count.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        rows = is_service.physical_count_history(company_id=company_id, branch_id=branch_id)
        return jsonify(rows), 200

    @bp.post("/dgii/purchases/encf")
    def send_is_purchase_encf() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_is_access(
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

    @bp.post("/dgii/returns/encf")
    def send_is_return_encf() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        auth_error = _ensure_is_access(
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

    @bp.get("/audit")
    def get_is_audit() -> tuple[object, int]:
        company_id = request.args.get("company_id")
        branch_id = request.args.get("branch_id")
        auth_error = _ensure_is_access(
            admin_service=admin_service,
            required_process="is.audit.read",
            company_id=company_id,
            branch_id=branch_id,
        )
        if auth_error is not None:
            return auth_error
        limit = request.args.get("limit", default=100, type=int)
        return jsonify(is_service.list_audit_events(limit=limit)), 200

    return bp


def _ensure_is_access(
    admin_service: AdminService,
    required_process: str,
    company_id: object | None = None,
    branch_id: object | None = None,
    document_type: object | None = None,
) -> tuple[object, int] | None:
    from syserp.web.blueprints.auth import ensure_is_access
    return ensure_is_access(
        admin_service=admin_service,
        required_process=required_process,
        company_id=company_id,
        branch_id=branch_id,
        document_type=document_type,
    )
