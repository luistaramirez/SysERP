from __future__ import annotations

from pathlib import Path

from syserp.web.app import create_app


def test_admin_roles_crud(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "api_admin_roles.db"
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(db_path))
    app = create_app()
    client = app.test_client()

    created = client.post(
        "/api/admin/roles",
        json={"name": "Administrador", "permissions": ["users.read", "users.write"]},
    )
    assert created.status_code == 201
    role = created.get_json()
    assert role["name"] == "Administrador"
    role_id = role["role_id"]

    listed = client.get("/api/admin/roles")
    assert listed.status_code == 200
    rows = listed.get_json()
    assert len(rows) == 1
    assert rows[0]["role_id"] == role_id

    updated = client.put(
        f"/api/admin/roles/{role_id}",
        json={"name": "Admin Global", "permissions": ["users.read", "roles.write"]},
    )
    assert updated.status_code == 200
    updated_payload = updated.get_json()
    assert updated_payload["name"] == "Admin Global"

    deleted = client.delete(f"/api/admin/roles/{role_id}")
    assert deleted.status_code == 204
    listed_again = client.get("/api/admin/roles")
    assert listed_again.status_code == 200
    assert listed_again.get_json() == []


def test_admin_users_crud_and_toggle_active(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "api_admin_users.db"
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(db_path))
    app = create_app()
    client = app.test_client()

    role_response = client.post(
        "/api/admin/roles",
        json={"name": "RRHH", "permissions": ["employees.read", "employees.write"]},
    )
    assert role_response.status_code == 201
    role_id = role_response.get_json()["role_id"]

    created = client.post(
        "/api/admin/users",
        json={
            "full_name": "Ana Perez",
            "email": "ana@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [role_id],
        },
    )
    assert created.status_code == 201
    user = created.get_json()
    user_id = user["user_id"]
    assert user["role_ids"] == [role_id]

    listed = client.get("/api/admin/users")
    assert listed.status_code == 200
    rows = listed.get_json()
    assert len(rows) == 1
    assert rows[0]["email"] == "ana@empresa.com"

    toggled = client.post(f"/api/admin/users/{user_id}/active", json={"active": False})
    assert toggled.status_code == 200
    assert toggled.get_json()["active"] is False

    updated = client.put(
        f"/api/admin/users/{user_id}",
        json={
            "full_name": "Ana R Perez",
            "email": "anar@empresa.com",
            "status": "inactive",
            "active": False,
            "role_ids": [role_id],
        },
    )
    assert updated.status_code == 200
    assert updated.get_json()["email"] == "anar@empresa.com"

    deleted = client.delete(f"/api/admin/users/{user_id}")
    assert deleted.status_code == 204
    listed_again = client.get("/api/admin/users")
    assert listed_again.status_code == 200
    assert listed_again.get_json() == []


def test_admin_delete_role_removes_assignments(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "api_admin_assignments.db"
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(db_path))
    app = create_app()
    client = app.test_client()

    role_response = client.post(
        "/api/admin/roles",
        json={"name": "Contabilidad", "permissions": ["reports.read"]},
    )
    role_id = role_response.get_json()["role_id"]
    created_user = client.post(
        "/api/admin/users",
        json={
            "full_name": "Carlos Diaz",
            "email": "carlos@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [role_id],
        },
    )
    assert created_user.status_code == 201
    user_id = created_user.get_json()["user_id"]

    deleted_role = client.delete(f"/api/admin/roles/{role_id}")
    assert deleted_role.status_code == 204

    users = client.get("/api/admin/users")
    assert users.status_code == 200
    payload = users.get_json()
    assert len(payload) == 1
    assert payload[0]["user_id"] == user_id
    assert payload[0]["role_ids"] == []
