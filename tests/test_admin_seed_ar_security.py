from pathlib import Path

from syserp.admin.persistence import SQLiteAdminRepository
from syserp.admin.seed_ar_security import main


def test_seed_ar_role_and_user(tmp_path: Path) -> None:
    db_path = tmp_path / "admin_seed.db"
    exit_code = main(
        [
            "--db-path",
            str(db_path),
            "--role-name",
            "CxC Operador",
            "--user-full-name",
            "Ana Cobros",
            "--user-email",
            "ana.cobros@empresa.com",
        ]
    )
    assert exit_code == 0

    repo = SQLiteAdminRepository(db_path=str(db_path))
    roles = repo.list_roles()
    users = repo.list_users()
    assert len(roles) == 1
    assert roles[0].name == "CxC Operador"
    assert "ar.documents.write" in roles[0].permissions
    assert len(users) == 1
    assert users[0].email == "ana.cobros@empresa.com"
    assert users[0].role_ids == [roles[0].role_id]


def test_seed_ar_role_is_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "admin_seed_idempotent.db"
    first = main(["--db-path", str(db_path)])
    second = main(["--db-path", str(db_path)])
    assert first == 0
    assert second == 0
    repo = SQLiteAdminRepository(db_path=str(db_path))
    roles = repo.list_roles()
    assert len(roles) == 1
