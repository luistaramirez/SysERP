from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import sqlite3
import uuid


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class RoleRecord:
    role_id: str
    name: str
    permissions: list[str]
    created_at: str


@dataclass(frozen=True)
class UserRecord:
    user_id: str
    full_name: str
    email: str
    status: str
    active: bool
    role_ids: list[str]
    created_at: str
    updated_at: str


class SQLiteAdminRepository:
    def __init__(self, db_path: str = "syserp_admin.db") -> None:
        self._db_path = db_path

    def init_schema(self) -> None:
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS roles (
                    role_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    permissions_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL,
                    active INTEGER NOT NULL,
                    role_ids_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def list_roles(self) -> list[RoleRecord]:
        with sqlite3.connect(self._db_path) as conn:
            rows = conn.execute(
                "SELECT role_id, name, permissions_json, created_at FROM roles ORDER BY name ASC"
            ).fetchall()
        return [
            RoleRecord(
                role_id=row[0],
                name=row[1],
                permissions=json.loads(row[2]),
                created_at=row[3],
            )
            for row in rows
        ]

    def create_role(self, name: str, permissions: list[str], role_id: str | None = None) -> RoleRecord:
        normalized_name = name.strip()
        if not normalized_name:
            raise ValueError("Role name is required")
        normalized_permissions = [str(permission).strip() for permission in permissions if str(permission).strip()]
        if not normalized_permissions:
            raise ValueError("At least one permission is required")
        now = _utc_now_iso()
        new_role_id = role_id or str(uuid.uuid4())
        with sqlite3.connect(self._db_path) as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO roles (role_id, name, permissions_json, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (new_role_id, normalized_name, json.dumps(normalized_permissions), now),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                raise ValueError("Role already exists") from exc
        return RoleRecord(new_role_id, normalized_name, normalized_permissions, now)

    def update_role(self, role_id: str, name: str, permissions: list[str]) -> RoleRecord:
        normalized_name = name.strip()
        if not normalized_name:
            raise ValueError("Role name is required")
        normalized_permissions = [str(permission).strip() for permission in permissions if str(permission).strip()]
        if not normalized_permissions:
            raise ValueError("At least one permission is required")
        with sqlite3.connect(self._db_path) as conn:
            existing = conn.execute(
                "SELECT role_id, created_at FROM roles WHERE role_id = ?",
                (role_id,),
            ).fetchone()
            if existing is None:
                raise ValueError("Role not found")
            try:
                conn.execute(
                    """
                    UPDATE roles
                    SET name = ?, permissions_json = ?
                    WHERE role_id = ?
                    """,
                    (normalized_name, json.dumps(normalized_permissions), role_id),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                raise ValueError("Role already exists") from exc
            return RoleRecord(
                role_id=role_id,
                name=normalized_name,
                permissions=normalized_permissions,
                created_at=existing[1],
            )

    def delete_role(self, role_id: str) -> None:
        with sqlite3.connect(self._db_path) as conn:
            deleted = conn.execute(
                "DELETE FROM roles WHERE role_id = ?",
                (role_id,),
            ).rowcount
            if deleted == 0:
                raise ValueError("Role not found")

            user_rows = conn.execute("SELECT user_id, role_ids_json FROM users").fetchall()
            now = _utc_now_iso()
            for row in user_rows:
                user_id = row[0]
                role_ids = json.loads(row[1])
                if role_id not in role_ids:
                    continue
                updated_roles = [existing_role_id for existing_role_id in role_ids if existing_role_id != role_id]
                conn.execute(
                    "UPDATE users SET role_ids_json = ?, updated_at = ? WHERE user_id = ?",
                    (json.dumps(updated_roles), now, user_id),
                )
            conn.commit()

    def list_users(self) -> list[UserRecord]:
        with sqlite3.connect(self._db_path) as conn:
            rows = conn.execute(
                """
                SELECT user_id, full_name, email, status, active, role_ids_json, created_at, updated_at
                FROM users
                ORDER BY full_name ASC
                """
            ).fetchall()
        return [
            UserRecord(
                user_id=row[0],
                full_name=row[1],
                email=row[2],
                status=row[3],
                active=bool(row[4]),
                role_ids=json.loads(row[5]),
                created_at=row[6],
                updated_at=row[7],
            )
            for row in rows
        ]

    def user_count(self) -> int:
        with sqlite3.connect(self._db_path) as conn:
            row = conn.execute("SELECT COUNT(*) FROM users").fetchone()
        return int(row[0]) if row else 0

    def get_user(self, user_id: str) -> UserRecord | None:
        with sqlite3.connect(self._db_path) as conn:
            row = conn.execute(
                """
                SELECT user_id, full_name, email, status, active, role_ids_json, created_at, updated_at
                FROM users
                WHERE user_id = ?
                """,
                (user_id,),
            ).fetchone()
        if row is None:
            return None
        return UserRecord(
            user_id=row[0],
            full_name=row[1],
            email=row[2],
            status=row[3],
            active=bool(row[4]),
            role_ids=json.loads(row[5]),
            created_at=row[6],
            updated_at=row[7],
        )

    def permissions_for_user(self, user_id: str) -> set[str]:
        user = self.get_user(user_id)
        if user is None or not user.active:
            return set()
        if user.status != "active":
            return set()
        with sqlite3.connect(self._db_path) as conn:
            permissions: set[str] = set()
            for role_id in user.role_ids:
                row = conn.execute(
                    "SELECT permissions_json FROM roles WHERE role_id = ?",
                    (role_id,),
                ).fetchone()
                if row is None:
                    continue
                role_permissions = [str(item).strip().lower() for item in json.loads(row[0])]
                permissions.update(value for value in role_permissions if value)
        return permissions

    def create_user(
        self,
        full_name: str,
        email: str,
        status: str,
        active: bool,
        role_ids: list[str],
        user_id: str | None = None,
    ) -> UserRecord:
        normalized_name = full_name.strip()
        normalized_email = email.strip().lower()
        if not normalized_name:
            raise ValueError("User full_name is required")
        if not normalized_email:
            raise ValueError("User email is required")
        normalized_status = status.strip().lower() or "active"
        if normalized_status not in {"active", "inactive", "blocked"}:
            raise ValueError("Invalid user status")
        normalized_role_ids = [str(role_id).strip() for role_id in role_ids if str(role_id).strip()]

        now = _utc_now_iso()
        new_user_id = user_id or str(uuid.uuid4())
        with sqlite3.connect(self._db_path) as conn:
            self._ensure_roles_exist(conn, normalized_role_ids)
            try:
                conn.execute(
                    """
                    INSERT INTO users (
                        user_id, full_name, email, status, active, role_ids_json, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_user_id,
                        normalized_name,
                        normalized_email,
                        normalized_status,
                        int(active),
                        json.dumps(normalized_role_ids),
                        now,
                        now,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                raise ValueError("User already exists") from exc
        return UserRecord(
            user_id=new_user_id,
            full_name=normalized_name,
            email=normalized_email,
            status=normalized_status,
            active=active,
            role_ids=normalized_role_ids,
            created_at=now,
            updated_at=now,
        )

    def update_user(
        self,
        user_id: str,
        full_name: str,
        email: str,
        status: str,
        active: bool,
        role_ids: list[str],
    ) -> UserRecord:
        normalized_name = full_name.strip()
        normalized_email = email.strip().lower()
        if not normalized_name:
            raise ValueError("User full_name is required")
        if not normalized_email:
            raise ValueError("User email is required")
        normalized_status = status.strip().lower() or "active"
        if normalized_status not in {"active", "inactive", "blocked"}:
            raise ValueError("Invalid user status")
        normalized_role_ids = [str(role_id).strip() for role_id in role_ids if str(role_id).strip()]

        with sqlite3.connect(self._db_path) as conn:
            existing = conn.execute(
                "SELECT created_at FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if existing is None:
                raise ValueError("User not found")

            self._ensure_roles_exist(conn, normalized_role_ids)
            now = _utc_now_iso()
            try:
                conn.execute(
                    """
                    UPDATE users
                    SET full_name = ?, email = ?, status = ?, active = ?, role_ids_json = ?, updated_at = ?
                    WHERE user_id = ?
                    """,
                    (
                        normalized_name,
                        normalized_email,
                        normalized_status,
                        int(active),
                        json.dumps(normalized_role_ids),
                        now,
                        user_id,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                raise ValueError("User already exists") from exc

            return UserRecord(
                user_id=user_id,
                full_name=normalized_name,
                email=normalized_email,
                status=normalized_status,
                active=active,
                role_ids=normalized_role_ids,
                created_at=existing[0],
                updated_at=now,
            )

    def set_user_active(self, user_id: str, active: bool) -> UserRecord:
        with sqlite3.connect(self._db_path) as conn:
            row = conn.execute(
                """
                SELECT full_name, email, status, role_ids_json, created_at
                FROM users
                WHERE user_id = ?
                """,
                (user_id,),
            ).fetchone()
            if row is None:
                raise ValueError("User not found")

            now = _utc_now_iso()
            conn.execute(
                "UPDATE users SET active = ?, updated_at = ? WHERE user_id = ?",
                (int(active), now, user_id),
            )
            conn.commit()
            return UserRecord(
                user_id=user_id,
                full_name=row[0],
                email=row[1],
                status=row[2],
                active=active,
                role_ids=json.loads(row[3]),
                created_at=row[4],
                updated_at=now,
            )

    def delete_user(self, user_id: str) -> None:
        with sqlite3.connect(self._db_path) as conn:
            deleted = conn.execute(
                "DELETE FROM users WHERE user_id = ?",
                (user_id,),
            ).rowcount
            conn.commit()
            if deleted == 0:
                raise ValueError("User not found")

    def _ensure_roles_exist(self, conn: sqlite3.Connection, role_ids: list[str]) -> None:
        if not role_ids:
            return
        placeholders = ",".join("?" for _ in role_ids)
        rows = conn.execute(
            f"SELECT role_id FROM roles WHERE role_id IN ({placeholders})",
            role_ids,
        ).fetchall()
        existing = {row[0] for row in rows}
        missing = [role_id for role_id in role_ids if role_id not in existing]
        if missing:
            raise ValueError(f"Unknown roles: {', '.join(missing)}")
