"""Blueprint de contabilidad (inventario)."""

from __future__ import annotations

from decimal import Decimal

from flask import Blueprint, jsonify

from syserp.accounting import InventoryService
from syserp.web.helpers import get_json_or_400


def create_accounting_blueprint(inventory_service: InventoryService) -> Blueprint:
    bp = Blueprint("accounting", __name__, url_prefix="/api/accounting")

    @bp.post("/inventory/move")
    def apply_inventory_movement() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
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

    @bp.get("/inventory/<sku>")
    def get_inventory_snapshot(sku: str) -> tuple[object, int]:
        try:
            snapshot = inventory_service.get_snapshot(sku=sku)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 404
        movements = inventory_service.list_movements(sku=sku)
        return (
            jsonify(
                {
                    **snapshot.as_dict(),
                    "movements": [
                        {
                            "movement_id": m.movement_id,
                            "movement_type": m.movement_type,
                            "quantity": str(m.quantity),
                            "reason": m.reason,
                            "happened_at": m.happened_at,
                        }
                        for m in movements
                    ],
                }
            ),
            200,
        )

    return bp
