from pathlib import Path

from syserp.ar.migrate_ar import _migration_file, main


def test_ar_migration_files_exist_for_all_engines() -> None:
    assert _migration_file("sqlite").exists()
    assert _migration_file("postgresql").exists()
    assert _migration_file("mysql").exists()


def test_migrate_ar_sqlite_creates_db_file(tmp_path: Path) -> None:
    db_path = tmp_path / "ar_schema.db"
    exit_code = main(["--db", "sqlite", "--sqlite-path", str(db_path)])
    assert exit_code == 0
    assert db_path.exists()
