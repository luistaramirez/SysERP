from syserp.core import ModuleAuditRecord

from .persistence import FaRepository, SQLiteFixedAssetsRepository
from .service import (
    DeferredExpense,
    FixedAsset,
    FixedAssetMovement,
    FixedAssetsService,
)

AuditEvent = ModuleAuditRecord

__all__ = [
    "AuditEvent",
    "DeferredExpense",
    "FaRepository",
    "FixedAsset",
    "FixedAssetMovement",
    "FixedAssetsService",
    "ModuleAuditRecord",
    "SQLiteFixedAssetsRepository",
]

