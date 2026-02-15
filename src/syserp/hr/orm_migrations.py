from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from syserp.hr.orm_models import Base, SchemaMigration


LATEST_SCHEMA_VERSION = 1


def migrate(engine: Engine) -> None:
    """Apply versioned schema migrations for all supported SQLAlchemy databases."""
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        current_version = _current_version(session)
        while current_version < LATEST_SCHEMA_VERSION:
            next_version = current_version + 1
            _apply_migration(next_version, session)
            current_version = next_version
        session.commit()


def _current_version(session: Session) -> int:
    row = session.execute(select(SchemaMigration).order_by(SchemaMigration.version.desc())).scalars().first()
    if row is None:
        return 0
    return int(row.version)


def _apply_migration(version: int, session: Session) -> None:
    if version != 1:
        raise ValueError(f"Unsupported schema version: {version}")
    session.add(SchemaMigration(version=1, applied_at=datetime.now(UTC)))
