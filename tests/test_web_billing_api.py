from __future__ import annotations

from pathlib import Path

from syserp.web.app import create_app


def _create_billing_operator(client) -> str:
    role = client.post(
        "/api/admin/roles",
        json={
            "name": "Billing Operador",
            "permissions": [
                "billing.price_lists.write",
                "billing.loyalty.write",
                "billing.carriers.write",
                "billing.documents.write",
                "billing.print.write",
                "billing.cancel.write",
                "billing.dgii.send",
                "billing.dgii.unused_cancel",
                "billing.email.send",
                "billing.dispatch.read",
                "billing.dgii.607.read",
                "billing.dgii.608.read",
                "billing.audit.read",
                "billing.company.emp-01",
                "billing.branch.suc-01",
                "billing.document_type.invoice",
                "billing.document_type.pos_invoice",
            ],
        },
    )
    assert role.status_code == 201
    role_id = role.get_json()["role_id"]
    user = client.post(
        "/api/admin/users",
        json={
            "full_name": "Billing User",
            "email": "billing@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [role_id],
        },
    )
    assert user.status_code == 201
    return user.get_json()["user_id"]


def test_billing_end_to_end_and_persistence(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin_billing.db"))
    monkeypatch.setenv("SYSERP_BILLING_DB_PATH", str(tmp_path / "billing.db"))
    app = create_app()
    client = app.test_client()
    headers = {"X-User-Id": _create_billing_operator(client)}

    price_list = client.post(
        "/api/billing/price-lists",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "name": "Lista General",
            "currency": "DOP",
            "items": [{"sku": "A1", "price": 100}],
        },
    )
    assert price_list.status_code == 201

    loyalty = client.post(
        "/api/billing/customers/loyalty",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "customer_id": "CUST-001",
            "points": 25,
        },
    )
    assert loyalty.status_code == 200
    assert loyalty.get_json()["points"] == "25.00"

    carrier = client.post(
        "/api/billing/carriers",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "name": "Transporte Sur",
            "vehicle_plate": "A123456",
            "vehicle_type": "camion",
        },
    )
    assert carrier.status_code == 201

    first_doc = client.post(
        "/api/billing/documents",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "document_type": "invoice",
            "customer_id": "CUST-001",
            "seller_id": "SELL-01",
            "currency": "USD",
            "exchange_rate": 58.5,
            "lines": [
                {"sku": "A1", "description": "Servicio", "quantity": 2, "unit_price": 100},
                {"sku": "A2", "description": "Soporte", "quantity": 1, "unit_price": 50},
            ],
            "installment_count": 3,
            "ncf_type": "encf",
            "route_group": "NORTE",
            "route_id": "R-01",
            "zone": "N1",
            "customer_type": "retail",
            "encf_code": "E310000010",
        },
    )
    assert first_doc.status_code == 201
    first_data = first_doc.get_json()
    assert first_data["sequence_number"] == 1
    assert first_data["total"] == "14625.00"
    assert first_data["installment_amount"] == "4875.00"
    first_id = first_data["document_id"]

    second_doc = client.post(
        "/api/billing/documents",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "document_type": "invoice",
            "customer_id": "CUST-002",
            "seller_id": "SELL-02",
            "currency": "DOP",
            "exchange_rate": 1,
            "lines": [{"sku": "B1", "description": "Producto", "quantity": 1, "unit_price": 500}],
            "encf_code": "E310000011",
        },
    )
    assert second_doc.status_code == 201

    printed = client.post(f"/api/billing/documents/{first_id}/print", headers=headers, json={})
    assert printed.status_code == 200
    assert printed.get_json()["print_count"] == 1

    reprint = client.post(
        f"/api/billing/documents/{first_id}/print",
        headers=headers,
        json={"reprint": True},
    )
    assert reprint.status_code == 200
    assert reprint.get_json()["print_count"] == 2

    sent_dgii = client.post(f"/api/billing/documents/{first_id}/send-dgii", headers=headers, json={})
    assert sent_dgii.status_code == 200
    assert sent_dgii.get_json()["dgii_status"] == "sent"

    emailed = client.post(
        f"/api/billing/documents/{first_id}/send-email",
        headers=headers,
        json={"recipient_email": "cliente@empresa.com"},
    )
    assert emailed.status_code == 200
    assert emailed.get_json()["email_sent"] is True

    dispatch = client.get("/api/billing/dispatch/report?company_id=EMP-01&branch_id=SUC-01", headers=headers)
    assert dispatch.status_code == 200
    assert len(dispatch.get_json()) == 2

    export_607 = client.get(
        "/api/billing/dgii/607?company_id=EMP-01&branch_id=SUC-01&format=txt",
        headers=headers,
    )
    assert export_607.status_code == 200
    assert export_607.mimetype == "text/plain"

    cancelled = client.post(f"/api/billing/documents/{first_id}/cancel", headers=headers, json={})
    assert cancelled.status_code == 200
    assert cancelled.get_json()["status"] == "cancelled"

    export_608 = client.get(
        "/api/billing/dgii/608?company_id=EMP-01&branch_id=SUC-01&format=txt",
        headers=headers,
    )
    assert export_608.status_code == 200
    assert export_608.mimetype == "text/plain"

    unused = client.post(
        "/api/billing/dgii/encf/unused/cancel",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "encf_codes": ["E310000050", "E310000051"],
        },
    )
    assert unused.status_code == 200
    assert len(unused.get_json()["cancelled_encf_codes"]) == 2

    audit = client.get("/api/billing/audit?company_id=EMP-01&branch_id=SUC-01&limit=50", headers=headers)
    assert audit.status_code == 200
    assert len(audit.get_json()) > 0

    app_restarted = create_app()
    client_restarted = app_restarted.test_client()
    dispatch_persisted = client_restarted.get(
        "/api/billing/dispatch/report?company_id=EMP-01&branch_id=SUC-01",
        headers=headers,
    )
    assert dispatch_persisted.status_code == 200
    assert len(dispatch_persisted.get_json()) == 2


def test_billing_security_validations(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin_billing_sec.db"))
    monkeypatch.setenv("SYSERP_BILLING_DB_PATH", str(tmp_path / "billing_sec.db"))
    app = create_app()
    client = app.test_client()
    operator = _create_billing_operator(client)

    no_header = client.post(
        "/api/billing/documents",
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "document_type": "invoice",
            "customer_id": "CUST-001",
            "seller_id": "SELL-01",
            "currency": "DOP",
            "exchange_rate": 1,
            "lines": [{"sku": "A1", "quantity": 1, "unit_price": 100}],
        },
    )
    assert no_header.status_code == 401

    denied_role = client.post(
        "/api/admin/roles",
        json={"name": "Billing Denied", "permissions": ["billing.documents.write", "billing.company.emp-01"]},
    )
    denied_user = client.post(
        "/api/admin/users",
        json={
            "full_name": "Denied",
            "email": "billing-denied@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [denied_role.get_json()["role_id"]],
        },
    )
    denied = client.post(
        "/api/billing/documents",
        headers={"X-User-Id": denied_user.get_json()["user_id"]},
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "document_type": "invoice",
            "customer_id": "CUST-001",
            "seller_id": "SELL-01",
            "currency": "DOP",
            "exchange_rate": 1,
            "lines": [{"sku": "A1", "quantity": 1, "unit_price": 100}],
        },
    )
    assert denied.status_code == 403
    assert "Missing branch permission" in denied.get_json()["error"]

    invalid = client.post(
        "/api/billing/documents",
        headers={"X-User-Id": operator},
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "document_type": "unknown",
            "customer_id": "CUST-001",
            "seller_id": "SELL-01",
            "currency": "DOP",
            "exchange_rate": 1,
            "lines": [{"sku": "A1", "quantity": 1, "unit_price": 100}],
        },
    )
    assert invalid.status_code == 403
    assert "Missing document type permission" in invalid.get_json()["error"]
