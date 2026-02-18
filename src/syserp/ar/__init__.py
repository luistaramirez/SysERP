from syserp.core import ModuleAuditRecord

from .persistence import ArRepository, SQLiteAccountsReceivableRepository
from .service import (
    AccountsReceivableService,
    BouncedCheck,
    FutureCheck,
    PaymentReceipt,
    ReceivableDocument,
    RouteAssignment,
    ScheduledBilling,
)

# Alias para compatibilidad con código que importaba AuditEvent desde este módulo
AuditEvent = ModuleAuditRecord

__all__ = [
    "AccountsReceivableService",
    "ArRepository",
    "AuditEvent",
    "BouncedCheck",
    "FutureCheck",
    "ModuleAuditRecord",
    "PaymentReceipt",
    "ReceivableDocument",
    "RouteAssignment",
    "ScheduledBilling",
    "SQLiteAccountsReceivableRepository",
]
