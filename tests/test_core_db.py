from syserp.core.db import DatabaseConfig, DatabaseProvider, DatabaseType


def test_sqlite_connection_string() -> None:
    provider = DatabaseProvider(
        DatabaseConfig(db_type=DatabaseType.SQLITE, sqlite_path="company.db")
    )
    assert provider.connection_string() == "sqlite:///company.db"
