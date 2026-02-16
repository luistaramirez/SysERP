from __future__ import annotations

from pathlib import Path

from syserp.web.app import create_app


def _create_user_with_permissions(client, permissions: list[str], email: str) -> str:
    role = client.post(
        "/api/admin/roles",
        json={
            "name": f"Role-{email}",
            "permissions": permissions,
        },
    )
    assert role.status_code == 201
    role_id = role.get_json()["role_id"]
    user = client.post(
        "/api/admin/users",
        json={
            "full_name": "Module User",
            "email": email,
            "status": "active",
            "active": True,
            "role_ids": [role_id],
        },
    )
    assert user.status_code == 201
    return user.get_json()["user_id"]


def test_module_security_blocks_requests_without_header(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SYSERP_ENFORCE_MODULE_SECURITY", "1")
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin_security.db"))
    app = create_app()
    client = app.test_client()

    response = client.post(
        "/api/accounting/inventory/move",
        json={"sku": "SKU-SEC-1", "movement_type": "inbound", "quantity": 1},
    )
    assert response.status_code == 401
    assert "X-User-Id" in response.get_json()["error"]


def test_module_security_enforces_permissions(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SYSERP_ENFORCE_MODULE_SECURITY", "1")
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin_permissions.db"))
    app = create_app()
    client = app.test_client()

    inventory_user_id = _create_user_with_permissions(
        client=client,
        permissions=["accounting.inventory.*"],
        email="inventory@empresa.com",
    )
    headers = {"X-User-Id": inventory_user_id}

    inventory = client.post(
        "/api/accounting/inventory/move",
        headers=headers,
        json={"sku": "SKU-SEC-2", "movement_type": "inbound", "quantity": 5},
    )
    assert inventory.status_code == 200

    denied_payroll = client.post(
        "/api/hr/payroll/calculate",
        headers=headers,
        json={
            "employee": {
                "employee_id": "EMP-SEC-1",
                "full_name": "Seguridad",
                "position": {
                    "position_id": "POS-SEC-1",
                    "title": "Analista",
                    "department": "RRHH",
                },
                "salary": {"amount": 30000, "currency": "DOP", "periodicity": "monthly"},
            }
        },
    )
    assert denied_payroll.status_code == 403
    assert "hr.payroll.calculate" in denied_payroll.get_json()["error"]
