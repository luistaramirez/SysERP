"""Servicio de administración: roles, usuarios y permisos."""

from __future__ import annotations

from syserp.admin.persistence import RoleRecord, SQLiteAdminRepository, UserRecord


class AdminService:
    """Capa de servicio sobre el repositorio de administración."""

    def __init__(self, repository: SQLiteAdminRepository) -> None:
        self._repo = repository

    def init_schema(self) -> None:
        self._repo.init_schema()

    def list_roles(self) -> list[RoleRecord]:
        return self._repo.list_roles()

    def create_role(self, name: str, permissions: list[str], role_id: str | None = None) -> RoleRecord:
        return self._repo.create_role(name, permissions, role_id)

    def update_role(self, role_id: str, name: str, permissions: list[str]) -> RoleRecord:
        return self._repo.update_role(role_id, name, permissions)

    def delete_role(self, role_id: str) -> None:
        self._repo.delete_role(role_id)

    def list_users(self) -> list[UserRecord]:
        return self._repo.list_users()

    def user_count(self) -> int:
        return self._repo.user_count()

    def get_user(self, user_id: str) -> UserRecord | None:
        return self._repo.get_user(user_id)

    def permissions_for_user(self, user_id: str) -> set[str]:
        return self._repo.permissions_for_user(user_id)

    def create_user(
        self,
        full_name: str,
        email: str,
        status: str,
        active: bool,
        role_ids: list[str],
        user_id: str | None = None,
    ) -> UserRecord:
        return self._repo.create_user(full_name, email, status, active, role_ids, user_id)

    def update_user(
        self,
        user_id: str,
        full_name: str,
        email: str,
        status: str,
        active: bool,
        role_ids: list[str],
    ) -> UserRecord:
        return self._repo.update_user(user_id, full_name, email, status, active, role_ids)

    def set_user_active(self, user_id: str, active: bool) -> UserRecord:
        return self._repo.set_user_active(user_id, active)

    def delete_user(self, user_id: str) -> None:
        self._repo.delete_user(user_id)
