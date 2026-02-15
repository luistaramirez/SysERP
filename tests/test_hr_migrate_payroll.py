from syserp.hr.migrate_payroll import _migration_file


def test_migration_files_exist_for_all_engines() -> None:
    assert _migration_file("sqlite").exists()
    assert _migration_file("postgresql").exists()
    assert _migration_file("mysql").exists()
