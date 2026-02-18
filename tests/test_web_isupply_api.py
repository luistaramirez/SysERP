from __future__ import annotations

from pathlib import Path

from syserp.web.app import create_app


def _create_is_operator(client) -> str:
    role = client.post(
        "/api/admin/roles",
        json={
            "name": "IS Operador",
            "permissions": [
                "is.products.write",
                "is.movements.write",
                "is.transfers.write",
                "is.returns.write",
                "is.production.write",
                "is.reports.stock.read",
                "is.reports.dimension.read",
                "is.physical_count.write",
                "is.physical_count.read",
                "is.dgii.purchase.send",
                "is.dgii.return.send",
                "is.audit.read",
                "is.company.emp-01",
                "is.branch.suc-01",
                "is.document_type.inbound",
                "is.document_type.outbound",
                "is.document_type.transfer",
                "is.document_type.return_sale",
                "is.document_type.production_entry",
                "is.document_type.physical_count",
                "is.document_type.purchase_e41",
                "is.document_type.return_e34",
            ],
        },
    )
    assert role.status_code == 201
    role_id = role.get_json()["role_id"]
    user = client.post(
        "/api/admin/users",
        json={
            "full_name": "IS User",
            "email": "is@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [role_id],
        },
    )
    assert user.status_code == 201
    return user.get_json()["user_id"]


def test_isupply_end_to_end_and_persistence(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin_is.db"))
    monkeypatch.setenv("SYSERP_IS_DB_PATH", str(tmp_path / "is.db"))
    app = create_app()
    client = app.test_client()
    headers = {"X-User-Id": _create_is_operator(client)}

    product = client.post(
        "/api/is/products",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "sku": "P-001",
            "name": "Producto Serie",
            "product_type": "inventory",
            "accounting_type": "raw_material",
            "product_group": "grupo-a",
            "line": "linea-a",
            "subline": "sub-a",
            "serial_tracking": True,
            "packages": [{"name": "caja", "units": 12}],
            "combo_items": [{"sku": "C-1", "qty": 1}],
            "document_type": "inbound",
        },
    )
    assert product.status_code == 201
    product_id = product.get_json()["product_id"]

    inbound = client.post(
        "/api/is/movements",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "product_id": product_id,
            "warehouse_id": "WH-01",
            "movement_type": "inbound",
            "quantity": 1,
            "document_type": "inbound",
            "unit_cost": 120,
            "currency": "DOP",
            "serial_number": "SER-001",
        },
    )
    assert inbound.status_code == 201

    transfer = client.post(
        "/api/is/transfers",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "product_id": product_id,
            "from_warehouse": "WH-01",
            "to_warehouse": "WH-02",
            "quantity": 1,
            "unit_cost": 120,
            "serial_number": "SER-001",
        },
    )
    assert transfer.status_code == 200

    outbound = client.post(
        "/api/is/movements",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "product_id": product_id,
            "warehouse_id": "WH-02",
            "movement_type": "outbound",
            "quantity": 1,
            "document_type": "outbound",
            "unit_cost": 120,
            "currency": "DOP",
            "serial_number": "SER-001",
        },
    )
    assert outbound.status_code == 201

    # Return same serial to WH-01 with fiscal reference
    returned = client.post(
        "/api/is/returns",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "product_id": product_id,
            "warehouse_id": "WH-01",
            "quantity": 1,
            "unit_cost": 120,
            "reference_document_id": "INV-001",
            "reference_encf": "E340000001",
            "serial_number": "SER-001",
        },
    )
    assert returned.status_code == 200

    production = client.post(
        "/api/is/production-entry",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "product_id": product_id,
            "warehouse_id": "WH-01",
            "quantity": 1,
            "unit_cost": 120,
            "serial_number": "SER-002",
        },
    )
    assert production.status_code == 200

    stock_dop = client.get(
        "/api/is/reports/stock?company_id=EMP-01&branch_id=SUC-01&currency=DOP",
        headers=headers,
    )
    assert stock_dop.status_code == 200
    assert len(stock_dop.get_json()) >= 1

    stock_usd = client.get(
        "/api/is/reports/stock?company_id=EMP-01&branch_id=SUC-01&currency=USD&usd_rate=60",
        headers=headers,
    )
    assert stock_usd.status_code == 200

    grouped = client.get(
        "/api/is/reports/by-dimension?company_id=EMP-01&branch_id=SUC-01&dimension=group",
        headers=headers,
    )
    assert grouped.status_code == 200
    assert len(grouped.get_json()) == 1

    physical = client.post(
        "/api/is/physical-counts",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "warehouse_id": "WH-01",
            "rows": [{"product_id": product_id, "counted_qty": 5}],
        },
    )
    assert physical.status_code == 201

    history = client.get(
        "/api/is/physical-counts/history?company_id=EMP-01&branch_id=SUC-01",
        headers=headers,
    )
    assert history.status_code == 200
    assert len(history.get_json()) == 1

    e41 = client.post(
        "/api/is/dgii/purchases/encf",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "reference_document_id": "PO-001",
            "encf_code": "E410000001",
        },
    )
    assert e41.status_code == 200

    e34 = client.post(
        "/api/is/dgii/returns/encf",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "reference_document_id": "RET-001",
            "encf_code": "E340000001",
        },
    )
    assert e34.status_code == 200

    audit = client.get("/api/is/audit?company_id=EMP-01&branch_id=SUC-01&limit=50", headers=headers)
    assert audit.status_code == 200
    assert len(audit.get_json()) > 0

    restarted = create_app().test_client()
    persisted = restarted.get(
        "/api/is/reports/stock?company_id=EMP-01&branch_id=SUC-01&currency=DOP",
        headers=headers,
    )
    assert persisted.status_code == 200
    assert len(persisted.get_json()) >= 1


def test_isupply_security_and_validation(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin_is_sec.db"))
    monkeypatch.setenv("SYSERP_IS_DB_PATH", str(tmp_path / "is_sec.db"))
    app = create_app()
    client = app.test_client()
    user_id = _create_is_operator(client)

    no_header = client.post(
        "/api/is/products",
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "sku": "P-001",
            "name": "X",
            "product_type": "inventory",
            "document_type": "inbound",
        },
    )
    assert no_header.status_code == 401

    denied_role = client.post(
        "/api/admin/roles",
        json={"name": "IS Denied", "permissions": ["is.products.write", "is.company.emp-01"]},
    )
    denied_user = client.post(
        "/api/admin/users",
        json={
            "full_name": "Denied",
            "email": "is-denied@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [denied_role.get_json()["role_id"]],
        },
    )
    denied = client.post(
        "/api/is/products",
        headers={"X-User-Id": denied_user.get_json()["user_id"]},
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "sku": "P-001",
            "name": "X",
            "product_type": "inventory",
            "document_type": "inbound",
        },
    )
    assert denied.status_code == 403
    assert "Missing branch permission" in denied.get_json()["error"]

    invalid = client.post(
        "/api/is/products",
        headers={"X-User-Id": user_id},
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "sku": "P-001",
            "name": "X",
            "product_type": "invalid",
            "document_type": "inbound",
        },
    )
    assert invalid.status_code == 400
