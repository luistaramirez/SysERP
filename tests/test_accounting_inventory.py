from decimal import Decimal

import pytest

from syserp.accounting import InventoryService


def test_inventory_inbound_and_outbound_updates_stock() -> None:
    service = InventoryService()
    service.apply_movement(sku="SKU-1", movement_type="inbound", quantity=Decimal("10"))
    _, snapshot = service.apply_movement(
        sku="SKU-1",
        movement_type="outbound",
        quantity=Decimal("3"),
        reason="Venta",
    )
    assert snapshot.sku == "SKU-1"
    assert snapshot.available_quantity == Decimal("7.00")


def test_inventory_outbound_rejects_insufficient_stock() -> None:
    service = InventoryService()
    with pytest.raises(ValueError, match="insufficient stock"):
        service.apply_movement(sku="SKU-2", movement_type="outbound", quantity=Decimal("1"))


def test_inventory_adjustment_allows_positive_and_negative() -> None:
    service = InventoryService()
    service.apply_movement(sku="SKU-3", movement_type="inbound", quantity=Decimal("4"))
    service.apply_movement(sku="SKU-3", movement_type="adjustment", quantity=Decimal("-1.5"))
    snapshot = service.get_snapshot("SKU-3")
    assert snapshot.available_quantity == Decimal("2.50")
