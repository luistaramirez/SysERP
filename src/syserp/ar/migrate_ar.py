from __future__ import annotations

import argparse
from pathlib import Path

from syserp.ar.persistence import SQLiteAccountsReceivableRepository


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Initialize accounts receivable schema by database engine."
    )
    parser.add_argument(
        "--db",
        choices=["sqlite", "postgresql", "mysql"],
        default="sqlite",
        help="Database engine for accounts receivable schema.",
    )
    parser.add_argument(
        "--sqlite-path",
        default="syserp_ar.db",
        help="SQLite database file path when --db=sqlite.",
    )
    args = parser.parse_args(argv)

    if args.db == "sqlite":
        repo = SQLiteAccountsReceivableRepository(db_path=args.sqlite_path)
        repo.init_schema()
        print(f"SQLite accounts receivable schema initialized at: {args.sqlite_path}")
        return 0

    sql_file = _migration_file(args.db)
    print(f"-- SQL migration for {args.db}")
    print(sql_file.read_text(encoding="utf-8"))
    return 0


def _migration_file(db: str) -> Path:
    root = Path(__file__).resolve().parents[3]
    return root / "db" / "migrations" / f"ar_{db}.sql"


if __name__ == "__main__":
    raise SystemExit(main())
