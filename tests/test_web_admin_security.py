from __future__ import annotations

from pathlib import Path

from syserp.web.app import create_app


def test_admin_bootstrap_requires_token_when_configured(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SYSERP_ENFORCE_MODULE_SECURITY", "1")
    monkeypatch.setenv("SYSERP_ADMIN_BOOTSTRAP_TOKEN", "boot-123")
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin_bootstrap.db"))
    app = create_app()
    client = app.test_client()

    denied_role = client.post(
        "/api/admin/roles",
        json={"name": "Administrador", "permissions": ["admin.*"]},
    )
    assert denied_role.status_code == 401
    assert "X-Bootstrap-Token" in denied_role.get_json()["error"]

    bootstrap_headers = {"X-Bootstrap-Token": "boot-123"}
    created_role = client.post(
        "/api/admin/roles",
        headers=bootstrap_headers,
        json={"name": "Administrador", "permissions": ["admin.*"]},
    )
    assert created_role.status_code == 201
    role_id = created_role.get_json()["role_id"]

    created_user = client.post(
        "/api/admin/users",
        headers=bootstrap_headers,
        json={
            "full_name": "Admin Root",
            "email": "root@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [role_id],
        },
    )
    assert created_user.status_code == 201

    post_bootstrap_role = client.post(
        "/api/admin/roles",
        headers=bootstrap_headers,
        json={"name": "Otro", "permissions": ["admin.roles.read"]},
    )
    assert post_bootstrap_role.status_code == 401
    assert "X-User-Id" in post_bootstrap_role.get_json()["error"]


def test_admin_permissions_are_enforced_by_role(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SYSERP_ENFORCE_MODULE_SECURITY", "1")
    monkeypatch.setenv("SYSERP_ADMIN_BOOTSTRAP_TOKEN", "boot-123")
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin_permissions.db"))
    app = create_app()
    client = app.test_client()

    bootstrap_headers = {"X-Bootstrap-Token": "boot-123"}
    role = client.post(
        "/api/admin/roles",
        headers=bootstrap_headers,
        json={"name": "Solo Roles", "permissions": ["admin.roles.read"]},
    )
    assert role.status_code == 201
    role_id = role.get_json()["role_id"]

    user = client.post(
        "/api/admin/users",
        headers=bootstrap_headers,
        json={
            "full_name": "Operador Roles",
            "email": "roles@empresa.com",
            "status": "active",
            "active": True,
            "role_ids": [role_id],
        },
    )
    assert user.status_code == 201
    user_id = user.get_json()["user_id"]
    headers = {"X-User-Id": user_id}

    list_roles = client.get("/api/admin/roles", headers=headers)
    assert list_roles.status_code == 200

    list_users = client.get("/api/admin/users", headers=headers)
    assert list_users.status_code == 403
    assert "admin.users.read" in list_users.get_json()["error"]
