from __future__ import annotations

from pathlib import Path

from syserp.web.app import create_app


def _create_fa_operator(client) -> str:
    role = client.post(
        "/api/admin/roles",
        json={
            "name": "FA Operador",
            "permissions": [
                "fa.assets.write",
                "fa.assets.batch.write",
                "fa.depreciation.write",
                "fa.revaluation.write",
                "fa.transfer.write",
                "fa.inventory_output.write",
                "fa.inventory.read",
                "fa.movements.read",
                "fa.deferred.write",
                "fa.export.read",
                "fa.audit.read",
                "fa.company.emp-01",
                "fa.branch.suc-01",
                "fa.document_type.asset_entry",
                "fa.document_type.deferred_entry",
            ],
        },
    )
    assert role.status_code == 201
    role_id = role.get_json()["role_id"]
    user = client.post(
        "/api/admin/users",
        json={
            "full_name": "Activo Fijo User",
            "email": "fa@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [role_id],
        },
    )
    assert user.status_code == 201
    return user.get_json()["user_id"]


def test_fixed_assets_end_to_end_and_persistence(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin_fa.db"))
    monkeypatch.setenv("SYSERP_FA_DB_PATH", str(tmp_path / "fa.db"))
    app = create_app()
    client = app.test_client()
    user_id = _create_fa_operator(client)
    headers = {"X-User-Id": user_id}

    created = client.post(
        "/api/fa/assets",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "asset_code": "EQ-001",
            "name": "Laptop",
            "accounting_type": "equipment",
            "category": "it",
            "department": "TI",
            "responsible": "USR-01",
            "depreciation_method": "straight_line",
            "useful_life_months": 36,
            "purchase_amount": 1200,
            "residual_value": 100,
            "document_type": "asset_entry",
        },
    )
    assert created.status_code == 201
    asset = created.get_json()
    asset_id = asset["asset_id"]
    assert asset["sequence_number"] == 1

    batch = client.post(
        "/api/fa/assets/batch",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "document_type": "asset_entry",
            "items": [
                {
                    "company_id": "EMP-01",
                    "branch_id": "SUC-01",
                    "asset_code": "EQ-002",
                    "name": "Impresora",
                    "depreciation_method": "category",
                    "useful_life_months": 24,
                    "purchase_amount": 800,
                    "department": "ADM",
                    "responsible": "USR-02",
                }
            ],
        },
    )
    assert batch.status_code == 201
    assert len(batch.get_json()) == 1

    depreciation = client.post(
        f"/api/fa/assets/{asset_id}/depreciation",
        headers=headers,
        json={"amount": 100},
    )
    assert depreciation.status_code == 200
    assert depreciation.get_json()["asset"]["accumulated_depreciation"] == "100.00"

    revaluation = client.post(
        f"/api/fa/assets/{asset_id}/revaluation",
        headers=headers,
        json={"amount": 50, "reason": "mejora hardware"},
    )
    assert revaluation.status_code == 200
    assert revaluation.get_json()["asset"]["purchase_amount"] == "1250.00"

    transfer = client.post(
        f"/api/fa/assets/{asset_id}/transfer",
        headers=headers,
        json={"department": "FIN", "responsible": "USR-03"},
    )
    assert transfer.status_code == 200
    assert transfer.get_json()["asset"]["department"] == "FIN"

    sent = client.post(
        f"/api/fa/assets/{asset_id}/send-to-inventory",
        headers=headers,
        json={"reason": "facturacion"},
    )
    assert sent.status_code == 200
    assert sent.get_json()["asset"]["in_inventory"] is True

    deferred = client.post(
        "/api/fa/deferred-expenses",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "expense_code": "SEG-2026",
            "description": "Seguro anual",
            "total_amount": 1200,
            "start_date": "2026-01-01",
            "months": 12,
            "document_type": "deferred_entry",
        },
    )
    assert deferred.status_code == 201
    assert deferred.get_json()["monthly_amortization"] == "100.00"

    inventory = client.get("/api/fa/assets/inventory?company_id=EMP-01&branch_id=SUC-01", headers=headers)
    assert inventory.status_code == 200
    assert len(inventory.get_json()) == 2

    movements = client.get(
        f"/api/fa/assets/{asset_id}/movements?company_id=EMP-01&branch_id=SUC-01",
        headers=headers,
    )
    assert movements.status_code == 200
    assert len(movements.get_json()) == 4

    exported = client.get("/api/fa/export/assets?company_id=EMP-01&branch_id=SUC-01&format=csv", headers=headers)
    assert exported.status_code == 200
    assert exported.mimetype == "text/csv"

    audit = client.get("/api/fa/audit?company_id=EMP-01&branch_id=SUC-01&limit=20", headers=headers)
    assert audit.status_code == 200
    assert len(audit.get_json()) > 0

    restarted_app = create_app()
    restarted_client = restarted_app.test_client()
    persisted = restarted_client.get(
        "/api/fa/assets/inventory?company_id=EMP-01&branch_id=SUC-01",
        headers=headers,
    )
    assert persisted.status_code == 200
    assert len(persisted.get_json()) == 2


def test_fixed_assets_security_validations(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin_fa_sec.db"))
    monkeypatch.setenv("SYSERP_FA_DB_PATH", str(tmp_path / "fa_sec.db"))
    app = create_app()
    client = app.test_client()
    user_id = _create_fa_operator(client)

    no_header = client.post(
        "/api/fa/assets",
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "asset_code": "EQ-900",
            "name": "Test",
            "depreciation_method": "category",
            "useful_life_months": 12,
            "purchase_amount": 100,
        },
    )
    assert no_header.status_code == 401

    denied_role = client.post(
        "/api/admin/roles",
        json={"name": "FA Denied", "permissions": ["fa.assets.write", "fa.company.emp-01"]},
    )
    denied_user = client.post(
        "/api/admin/users",
        json={
            "full_name": "Denied",
            "email": "denied-fa@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [denied_role.get_json()["role_id"]],
        },
    )
    denied_headers = {"X-User-Id": denied_user.get_json()["user_id"]}
    denied = client.post(
        "/api/fa/assets",
        headers=denied_headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "asset_code": "EQ-901",
            "name": "Denied",
            "depreciation_method": "category",
            "useful_life_months": 12,
            "purchase_amount": 100,
        },
    )
    assert denied.status_code == 403
    assert "Missing branch permission" in denied.get_json()["error"]

    headers = {"X-User-Id": user_id}
    invalid = client.post(
        "/api/fa/assets",
        headers=headers,
        json={
            "company_id": "EMP-01",
            "branch_id": "SUC-01",
            "asset_code": "EQ-902",
            "name": "Invalid",
            "depreciation_method": "invalid",
            "useful_life_months": 12,
            "purchase_amount": 100,
        },
    )
    assert invalid.status_code == 400
    assert "depreciation_method" in invalid.get_json()["error"]
