"""Blueprint de administración: roles y usuarios."""

from __future__ import annotations

from flask import Blueprint, jsonify

from syserp.admin import AdminService
from syserp.web.helpers import get_json_or_400


def _role_as_dict(role: object) -> dict[str, object]:
    return {
        "role_id": getattr(role, "role_id"),
        "name": getattr(role, "name"),
        "permissions": getattr(role, "permissions"),
        "created_at": getattr(role, "created_at"),
    }


def _user_as_dict(user: object) -> dict[str, object]:
    return {
        "user_id": getattr(user, "user_id"),
        "full_name": getattr(user, "full_name"),
        "email": getattr(user, "email"),
        "status": getattr(user, "status"),
        "active": bool(getattr(user, "active")),
        "role_ids": getattr(user, "role_ids"),
        "created_at": getattr(user, "created_at"),
        "updated_at": getattr(user, "updated_at"),
    }


def create_admin_blueprint(admin_service: AdminService) -> Blueprint:
    bp = Blueprint("admin", __name__, url_prefix="/api/admin")

    @bp.get("/roles")
    def list_roles() -> tuple[object, int]:
        roles = admin_service.list_roles()
        return jsonify([_role_as_dict(role) for role in roles]), 200

    @bp.post("/roles")
    def create_role() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            role = admin_service.create_role(
                name=str(payload["name"]),
                permissions=[str(p) for p in payload.get("permissions", [])],
                role_id=str(payload.get("role_id", "")).strip() or None,
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(_role_as_dict(role)), 201

    @bp.put("/roles/<role_id>")
    def update_role(role_id: str) -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            role = admin_service.update_role(
                role_id=role_id,
                name=str(payload["name"]),
                permissions=[str(p) for p in payload.get("permissions", [])],
            )
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 400
        except ValueError as exc:
            status = 404 if str(exc) == "Role not found" else 400
            return jsonify({"error": str(exc)}), status
        return jsonify(_role_as_dict(role)), 200

    @bp.delete("/roles/<role_id>")
    def delete_role(role_id: str) -> tuple[object, int]:
        try:
            admin_service.delete_role(role_id)
        except ValueError as exc:
            status = 404 if str(exc) == "Role not found" else 400
            return jsonify({"error": str(exc)}), status
        return "", 204

    @bp.get("/users")
    def list_users() -> tuple[object, int]:
        users = admin_service.list_users()
        return jsonify([_user_as_dict(user) for user in users]), 200

    @bp.post("/users")
    def create_user() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            user = admin_service.create_user(
                full_name=str(payload["full_name"]),
                email=str(payload["email"]),
                status=str(payload.get("status", "active")),
                active=bool(payload.get("active", True)),
                role_ids=[str(rid) for rid in payload.get("role_ids", [])],
                user_id=str(payload.get("user_id", "")).strip() or None,
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(_user_as_dict(user)), 201

    @bp.put("/users/<user_id>")
    def update_user(user_id: str) -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            user = admin_service.update_user(
                user_id=user_id,
                full_name=str(payload["full_name"]),
                email=str(payload["email"]),
                status=str(payload.get("status", "active")),
                active=bool(payload.get("active", True)),
                role_ids=[str(rid) for rid in payload.get("role_ids", [])],
            )
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 400
        except ValueError as exc:
            status = 404 if str(exc) == "User not found" else 400
            return jsonify({"error": str(exc)}), status
        return jsonify(_user_as_dict(user)), 200

    @bp.post("/users/<user_id>/active")
    def set_user_active(user_id: str) -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        try:
            user = admin_service.set_user_active(
                user_id=user_id,
                active=bool(payload.get("active", True)),
            )
        except ValueError as exc:
            status = 404 if str(exc) == "User not found" else 400
            return jsonify({"error": str(exc)}), status
        return jsonify(_user_as_dict(user)), 200

    @bp.delete("/users/<user_id>")
    def delete_user(user_id: str) -> tuple[object, int]:
        try:
            admin_service.delete_user(user_id)
        except ValueError as exc:
            status = 404 if str(exc) == "User not found" else 400
            return jsonify({"error": str(exc)}), status
        return "", 204

    return bp
