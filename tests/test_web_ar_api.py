from __future__ import annotations

from pathlib import Path

from syserp.web.app import create_app


def _create_ar_operator(client) -> tuple[str, str]:
    role_response = client.post(
        "/api/admin/roles",
        json={
            "name": "CxC Operador",
            "permissions": [
                "ar.routing.write",
                "ar.documents.write",
                "ar.collection.read",
                "ar.payments.write",
                "ar.credits.write",
                "ar.credits.read",
                "ar.checks.write",
                "ar.checks.apply",
                "ar.checks.bounced",
                "ar.billing.schedule",
                "ar.aging.read",
                "ar.commissions.calculate",
                "ar.master.sync",
                "ar.audit.read",
                "ar.collector_control.read",
                "ar.company.emp-01",
                "ar.branch.suc-01",
                "ar.document_type.invoice",
            ],
        },
    )
    assert role_response.status_code == 201
    role_id = role_response.get_json()["role_id"]
    user_response = client.post(
        "/api/admin/users",
        json={
            "full_name": "Operador CxC",
            "email": "ar@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [role_id],
        },
    )
    assert user_response.status_code == 201
    user_id = user_response.get_json()["user_id"]
    return user_id, role_id


def test_accounts_receivable_end_to_end_flow(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin.db"))
    monkeypatch.setenv("SYSERP_AR_DB_PATH", str(tmp_path / "ar.db"))
    app = create_app()
    client = app.test_client()

    user_id, _ = _create_ar_operator(client)
    headers = {"X-User-Id": user_id}

    route = client.post(
        "/api/ar/customers/route",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "customer_id": "CUST-001",
            "seller_id": "SELL-01",
            "route_group": "NORTE",
            "route_id": "R-01",
            "visit_day": "monday",
            "visit_order": 2,
            "zone": "N1",
            "customer_type": "retail",
        },
    )
    assert route.status_code == 200
    assert route.get_json()["route_id"] == "R-01"

    first_document = client.post(
        "/api/ar/documents",
        headers=headers,
        json={
            "document_type": "invoice",
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "customer_id": "CUST-001",
            "seller_id": "SELL-01",
            "route_id": "R-01",
            "issue_date": "2026-01-01",
            "due_date": "2026-01-31",
            "amount": 100,
            "fiscal_code": "E310000001",
        },
    )
    assert first_document.status_code == 201
    first_data = first_document.get_json()
    assert first_data["sequence_number"] == 1
    first_document_id = first_data["document_id"]

    second_document = client.post(
        "/api/ar/documents",
        headers=headers,
        json={
            "document_type": "invoice",
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "customer_id": "CUST-001",
            "seller_id": "SELL-01",
            "route_id": "R-01",
            "issue_date": "2026-02-01",
            "due_date": "2026-02-05",
            "amount": 50,
            "fiscal_code": "E310000002",
        },
    )
    assert second_document.status_code == 201
    second_data = second_document.get_json()
    assert second_data["sequence_number"] == 2
    second_document_id = second_data["document_id"]

    first_payment = client.post(
        "/api/ar/payments",
        headers=headers,
        json={
            "document_id": first_document_id,
            "amount": 120,
            "payment_method": "cash",
            "collector_id": "COLL-01",
            "bank_deposit": True,
        },
    )
    assert first_payment.status_code == 200
    first_payment_data = first_payment.get_json()
    assert first_payment_data["document"]["status"] == "closed"
    assert first_payment_data["over_payment_credit"] == "20.00"
    assert first_payment_data["receipt"]["bank_deposit_id"] is not None

    credit_balance = client.get("/api/ar/credits/CUST-001?company_id=EMP-01&branch_id=SUC-01", headers=headers)
    assert credit_balance.status_code == 200
    assert credit_balance.get_json()["credit_balance"] == "20.00"

    apply_credit = client.post(
        "/api/ar/credits/apply",
        headers=headers,
        json={
            "customer_id": "CUST-001",
            "document_id": second_document_id,
            "amount": 15,
        },
    )
    assert apply_credit.status_code == 200
    apply_credit_data = apply_credit.get_json()
    assert apply_credit_data["remaining_document_amount"] == "35.00"
    assert apply_credit_data["remaining_customer_credit"] == "5.00"
    assert apply_credit_data["document_status"] == "partial"

    future_check = client.post(
        "/api/ar/checks/future",
        headers=headers,
        json={
            "customer_id": "CUST-001",
            "document_id": second_document_id,
            "amount": 35,
            "check_number": "CHK-001",
            "due_on": "2026-02-10",
        },
    )
    assert future_check.status_code == 201
    check_data = future_check.get_json()
    check_id = check_data["check_id"]

    apply_future = client.post(
        "/api/ar/checks/future/apply",
        headers=headers,
        json={"as_of": "2026-02-10", "company_id": "EMP-01", "branch_id": "SUC-01"},
    )
    assert apply_future.status_code == 200
    apply_future_data = apply_future.get_json()
    assert len(apply_future_data) == 1
    assert apply_future_data[0]["check"]["status"] == "applied"
    assert apply_future_data[0]["document"]["status"] == "closed"

    bounced = client.post(
        "/api/ar/checks/bounced",
        headers=headers,
        json={"check_id": check_id, "reason": "fondos insuficientes"},
    )
    assert bounced.status_code == 200
    assert bounced.get_json()["reason"] == "fondos insuficientes"

    aging = client.get("/api/ar/aging?as_of=2026-03-20&company_id=EMP-01&branch_id=SUC-01", headers=headers)
    assert aging.status_code == 200
    aging_rows = aging.get_json()["rows"]
    assert len(aging_rows) == 1
    assert aging_rows[0]["days_31_60"] == "35.00"

    collection = client.get("/api/ar/documents/collection?company_id=EMP-01&branch_id=SUC-01", headers=headers)
    assert collection.status_code == 200
    collection_data = collection.get_json()
    assert len(collection_data) == 1
    assert collection_data[0]["document_id"] == second_document_id
    assert collection_data[0]["outstanding_amount"] == "35.00"

    collector_control = client.get(
        "/api/ar/collectors/COLL-01/documents?company_id=EMP-01&branch_id=SUC-01",
        headers=headers,
    )
    assert collector_control.status_code == 200
    assert first_document_id in collector_control.get_json()["documents"]

    commissions = client.post(
        "/api/ar/commissions/calculate",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "method": "collected_amount",
            "rate": 0.10,
            "collector_id": "COLL-01",
        },
    )
    assert commissions.status_code == 200
    commissions_data = commissions.get_json()
    assert commissions_data["receipt_count"] == "1"
    assert commissions_data["collected_total"] == "120.00"
    assert commissions_data["commission_amount"] == "12.00"

    synced = client.post(
        "/api/ar/customers/sync",
        headers=headers,
        json={"customer_id": "CUST-001", "company_ids": ["EMP-01", "EMP-02"], "company_id": "EMP-01"},
    )
    assert synced.status_code == 200
    assert synced.get_json()["status"] == "ok"

    audit = client.get("/api/ar/audit?limit=20&company_id=EMP-01&branch_id=SUC-01", headers=headers)
    assert audit.status_code == 200
    assert len(audit.get_json()) > 0


def test_accounts_receivable_security_and_persistence(tmp_path: Path, monkeypatch) -> None:
    admin_db = tmp_path / "admin.db"
    ar_db = tmp_path / "ar.db"
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(admin_db))
    monkeypatch.setenv("SYSERP_AR_DB_PATH", str(ar_db))

    app = create_app()
    client = app.test_client()
    user_id, _ = _create_ar_operator(client)
    headers = {"X-User-Id": user_id}

    no_header = client.post(
        "/api/ar/documents",
        json={
            "document_type": "invoice",
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "customer_id": "CUST-001",
            "issue_date": "2026-02-10",
            "due_date": "2026-02-12",
            "amount": 100,
        },
    )
    assert no_header.status_code == 401

    denied_role = client.post(
        "/api/admin/roles",
        json={"name": "CxC sin sucursal", "permissions": ["ar.documents.write", "ar.company.emp-01"]},
    )
    assert denied_role.status_code == 201
    denied_user = client.post(
        "/api/admin/users",
        json={
            "full_name": "Denegado",
            "email": "denegado@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [denied_role.get_json()["role_id"]],
        },
    )
    denied_headers = {"X-User-Id": denied_user.get_json()["user_id"]}
    denied = client.post(
        "/api/ar/documents",
        headers=denied_headers,
        json={
            "document_type": "invoice",
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "customer_id": "CUST-001",
            "issue_date": "2026-02-10",
            "due_date": "2026-02-12",
            "amount": 100,
        },
    )
    assert denied.status_code == 403
    assert "Missing branch permission" in denied.get_json()["error"]

    created = client.post(
        "/api/ar/documents",
        headers=headers,
        json={
            "document_type": "invoice",
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "customer_id": "CUST-001",
            "issue_date": "2026-02-10",
            "due_date": "2026-02-12",
            "amount": 100,
        },
    )
    assert created.status_code == 201

    app_restarted = create_app()
    client_restarted = app_restarted.test_client()
    persisted = client_restarted.get(
        "/api/ar/documents/collection?company_id=EMP-01&branch_id=SUC-01",
        headers=headers,
    )
    assert persisted.status_code == 200
    rows = persisted.get_json()
    assert len(rows) == 1
    assert rows[0]["amount"] == "100.00"
