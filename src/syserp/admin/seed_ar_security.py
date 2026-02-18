from __future__ import annotations

import argparse

from syserp.admin.persistence import SQLiteAdminRepository


AR_DEFAULT_PERMISSIONS = [
    "fiscal.*",
    "reports.*",
    "sales.*",
    "billing.*",
    "is.*",
    "accounting.inventory.*",
    "hr.payroll.*",
    "fa.*",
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
    "ar.company.*",
    "ar.branch.*",
    "ar.document_type.*",
    "billing.company.*",
    "billing.branch.*",
    "billing.document_type.*",
    "is.company.*",
    "is.branch.*",
    "is.document_type.*",
    "fa.company.*",
    "fa.branch.*",
    "fa.document_type.*",
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Seed default AR role and optional user into admin database."
    )
    parser.add_argument(
        "--db-path",
        default="syserp_admin.db",
        help="SQLite admin DB path.",
    )
    parser.add_argument(
        "--role-name",
        default="CxC Operador",
        help="Role name to create/update.",
    )
    parser.add_argument(
        "--permissions",
        default="",
        help="Comma-separated custom permissions (optional).",
    )
    parser.add_argument(
        "--user-full-name",
        default="",
        help="Optional user full name to create/update.",
    )
    parser.add_argument(
        "--user-email",
        default="",
        help="Optional user email to create/update.",
    )
    args = parser.parse_args(argv)

    repo = SQLiteAdminRepository(db_path=args.db_path)
    repo.init_schema()

    permissions = _parse_permissions(args.permissions) or list(AR_DEFAULT_PERMISSIONS)
    role = _upsert_role(repo, role_name=args.role_name, permissions=permissions)
    print(f"Role seeded: {role.name} ({role.role_id})")
    print(f"Permissions: {len(role.permissions)}")

    full_name = args.user_full_name.strip()
    email = args.user_email.strip().lower()
    if email:
        if not full_name:
            raise ValueError("--user-full-name is required when --user-email is provided")
        user = _upsert_user(repo, role_id=role.role_id, full_name=full_name, email=email)
        print(f"User seeded: {user.full_name} ({user.user_id})")
    else:
        print("User seed skipped (no --user-email provided).")
    return 0


def _parse_permissions(raw: str) -> list[str]:
    return [item.strip().lower() for item in raw.split(",") if item.strip()]


def _upsert_role(repo: SQLiteAdminRepository, role_name: str, permissions: list[str]) -> object:
    normalized_name = role_name.strip()
    if not normalized_name:
        raise ValueError("role_name is required")
    roles = repo.list_roles()
    existing = next((item for item in roles if item.name.lower() == normalized_name.lower()), None)
    if existing is None:
        return repo.create_role(name=normalized_name, permissions=permissions)
    return repo.update_role(role_id=existing.role_id, name=normalized_name, permissions=permissions)


def _upsert_user(
    repo: SQLiteAdminRepository,
    role_id: str,
    full_name: str,
    email: str,
) -> object:
    users = repo.list_users()
    existing = next((item for item in users if item.email.lower() == email.lower()), None)
    if existing is None:
        return repo.create_user(
            full_name=full_name,
            email=email,
            status="active",
            active=True,
            role_ids=[role_id],
        )
    role_ids = sorted(set(existing.role_ids + [role_id]))
    return repo.update_user(
        user_id=existing.user_id,
        full_name=full_name,
        email=email,
        status="active",
        active=True,
        role_ids=role_ids,
    )


if __name__ == "__main__":
    raise SystemExit(main())
