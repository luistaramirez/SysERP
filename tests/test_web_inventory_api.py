from syserp.web.app import create_app


def test_inventory_move_and_snapshot_endpoint() -> None:
    app = create_app()
    client = app.test_client()

    inbound = client.post(
        "/api/accounting/inventory/move",
        json={
            "sku": "SKU-API-1",
            "movement_type": "inbound",
            "quantity": 8,
            "reason": "Compra",
        },
    )
    assert inbound.status_code == 200
    inbound_data = inbound.get_json()
    assert inbound_data["snapshot"]["available_quantity"] == "8.00"

    outbound = client.post(
        "/api/accounting/inventory/move",
        json={
            "sku": "SKU-API-1",
            "movement_type": "outbound",
            "quantity": 3,
            "reason": "Venta",
        },
    )
    assert outbound.status_code == 200
    outbound_data = outbound.get_json()
    assert outbound_data["snapshot"]["available_quantity"] == "5.00"

    snapshot = client.get("/api/accounting/inventory/SKU-API-1")
    assert snapshot.status_code == 200
    snapshot_data = snapshot.get_json()
    assert snapshot_data["available_quantity"] == "5.00"
    assert len(snapshot_data["movements"]) == 2


def test_inventory_outbound_without_stock_returns_400() -> None:
    app = create_app()
    client = app.test_client()
    response = client.post(
        "/api/accounting/inventory/move",
        json={
            "sku": "SKU-API-2",
            "movement_type": "outbound",
            "quantity": 1,
        },
    )
    assert response.status_code == 400
    assert "insufficient stock" in response.get_json()["error"]
