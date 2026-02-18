from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass(slots=True, frozen=True)
class ModuleAuditRecord:
    """Registro de auditoría persistido por módulo (ar, billing, fa, ap, isupply)."""

    event_id: str
    process: str
    action: str
    context: dict[str, object]
    happened_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "event_id": self.event_id,
            "process": self.process,
            "action": self.action,
            "context": self.context,
            "happened_at": self.happened_at,
        }


@dataclass(slots=True)
class AuditEvent:
    actor: str
    action: str
    entity: str
    entity_id: str
    details: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))


class AuditLogger:
    """Bitacora de trazabilidad legal (base in-memory, extensible a DB/SIEM)."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    def log(self, event: AuditEvent) -> None:
        self._events.append(event)

    def all(self) -> list[AuditEvent]:
        return list(self._events)
