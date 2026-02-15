from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4


@dataclass(slots=True, frozen=True)
class InventoryMovement:
    movement_id: str
    sku: str
    movement_type: str
    quantity: Decimal
    reason: str
    happened_at: str


@dataclass(slots=True, frozen=True)
class InventorySnapshot:
    sku: str
    available_quantity: Decimal

    def as_dict(self) -> dict[str, str]:
        return {
            "sku": self.sku,
            "available_quantity": str(self.available_quantity),
        }


class InventoryService:
    """Inventario basico por SKU con entradas, salidas y ajustes."""

    def __init__(self) -> None:
        self._stock: dict[str, Decimal] = {}
        self._movements: list[InventoryMovement] = []

    def apply_movement(
        self,
        sku: str,
        movement_type: str,
        quantity: Decimal,
        reason: str = "",
    ) -> tuple[InventoryMovement, InventorySnapshot]:
        normalized_sku = sku.strip().upper()
        if not normalized_sku:
            raise ValueError("sku is required")

        normalized_type = movement_type.strip().lower()
        if normalized_type not in {"inbound", "outbound", "adjustment"}:
            raise ValueError("movement_type must be inbound, outbound or adjustment")

        qty = self._quantize(quantity)
        if normalized_type in {"inbound", "outbound"} and qty <= 0:
            raise ValueError("quantity must be greater than zero for inbound/outbound")
        if normalized_type == "adjustment" and qty == 0:
            raise ValueError("quantity cannot be zero for adjustment")

        current = self._stock.get(normalized_sku, Decimal("0.00"))
        if normalized_type == "inbound":
            updated = current + qty
        elif normalized_type == "outbound":
            updated = current - qty
        else:
            updated = current + qty

        updated_q = self._quantize(updated)
        if updated_q < 0:
            raise ValueError("insufficient stock")

        self._stock[normalized_sku] = updated_q
        movement = InventoryMovement(
            movement_id=str(uuid4()),
            sku=normalized_sku,
            movement_type=normalized_type,
            quantity=qty,
            reason=reason.strip(),
            happened_at=datetime.now(UTC).isoformat(),
        )
        self._movements.append(movement)
        return movement, InventorySnapshot(sku=normalized_sku, available_quantity=updated_q)

    def get_snapshot(self, sku: str) -> InventorySnapshot:
        normalized_sku = sku.strip().upper()
        if not normalized_sku:
            raise ValueError("sku is required")
        quantity = self._stock.get(normalized_sku, Decimal("0.00"))
        return InventorySnapshot(sku=normalized_sku, available_quantity=self._quantize(quantity))

    def list_movements(self, sku: str | None = None) -> list[InventoryMovement]:
        if sku is None:
            return list(self._movements)
        normalized_sku = sku.strip().upper()
        return [movement for movement in self._movements if movement.sku == normalized_sku]

    def _quantize(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
