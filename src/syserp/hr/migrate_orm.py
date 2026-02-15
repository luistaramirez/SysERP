from __future__ import annotations

import argparse

from syserp.hr.orm_persistence import SQLAlchemyPayrollRepository


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ejecuta migraciones versionadas de nomina con SQLAlchemy ORM."
    )
    parser.add_argument(
        "--db-url",
        required=True,
        help="URL SQLAlchemy. Ej: sqlite+pysqlite:///syserp_payroll.db",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    repo = SQLAlchemyPayrollRepository(db_url=args.db_url)
    repo.init_schema()
    print(f"Migraciones ORM aplicadas correctamente en {args.db_url}")


if __name__ == "__main__":
    main()
