from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal, ROUND_HALF_UP
import json
from uuid import uuid4

from syserp.core import ModuleAuditRecord
from syserp.fa.persistence import FaRepository


@dataclass(slots=True, frozen=True)
class FixedAsset:
    asset_id: str
    document_type: str
    sequence_number: int
    company_id: str
    branch_id: str
    asset_code: str
    name: str
    accounting_type: str
    category: str
    department: str
    responsible: str
    depreciation_method: str
    useful_life_months: int
    purchase_amount: Decimal
    residual_value: Decimal
    accumulated_depreciation: Decimal
    net_book_value: Decimal
    status: str
    in_inventory: bool
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "asset_id": self.asset_id,
            "document_type": self.document_type,
            "sequence_number": self.sequence_number,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "asset_code": self.asset_code,
            "name": self.name,
            "accounting_type": self.accounting_type,
            "category": self.category,
            "department": self.department,
            "responsible": self.responsible,
            "depreciation_method": self.depreciation_method,
            "useful_life_months": self.useful_life_months,
            "purchase_amount": str(self.purchase_amount),
            "residual_value": str(self.residual_value),
            "accumulated_depreciation": str(self.accumulated_depreciation),
            "net_book_value": str(self.net_book_value),
            "status": self.status,
            "in_inventory": self.in_inventory,
            "created_at": self.created_at,
        }


@dataclass(slots=True, frozen=True)
class FixedAssetMovement:
    movement_id: str
    asset_id: str
    movement_type: str
    sequence_number: int
    amount: Decimal
    reason: str
    department: str
    responsible: str
    happened_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "movement_id": self.movement_id,
            "asset_id": self.asset_id,
            "movement_type": self.movement_type,
            "sequence_number": self.sequence_number,
            "amount": str(self.amount),
            "reason": self.reason,
            "department": self.department,
            "responsible": self.responsible,
            "happened_at": self.happened_at,
        }


@dataclass(slots=True, frozen=True)
class DeferredExpense:
    deferred_id: str
    company_id: str
    branch_id: str
    document_type: str
    sequence_number: int
    expense_code: str
    description: str
    total_amount: Decimal
    monthly_amortization: Decimal
    start_date: str
    months: int
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "deferred_id": self.deferred_id,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "document_type": self.document_type,
            "sequence_number": self.sequence_number,
            "expense_code": self.expense_code,
            "description": self.description,
            "total_amount": str(self.total_amount),
            "monthly_amortization": str(self.monthly_amortization),
            "start_date": self.start_date,
            "months": self.months,
            "created_at": self.created_at,
        }


class FixedAssetsService:
    """Servicio de activos fijos y diferidos."""

    def __init__(self, repository: FaRepository | None = None) -> None:
        self._repository = repository
        self._assets: dict[str, FixedAsset] = {}
        self._movements: list[FixedAssetMovement] = []
        self._deferred_expenses: dict[str, DeferredExpense] = {}
        self._audit_events: list[ModuleAuditRecord] = []
        self._doc_sequence: dict[tuple[str, str], int] = {}
        self._movement_sequence: dict[str, int] = {}
        if self._repository is not None:
            self._hydrate(self._repository.load_state())

    def create_asset(
        self,
        company_id: str,
        branch_id: str,
        asset_code: str,
        name: str,
        accounting_type: str,
        category: str,
        department: str,
        responsible: str,
        depreciation_method: str,
        useful_life_months: int,
        purchase_amount: Decimal,
        residual_value: Decimal = Decimal("0.00"),
        document_type: str = "asset_entry",
        status: str = "active",
    ) -> FixedAsset:
        company = company_id.strip().upper()
        branch = branch_id.strip().upper()
        if not company or not branch:
            raise ValueError("company_id and branch_id are required")
        code = asset_code.strip().upper()
        if not code:
            raise ValueError("asset_code is required")
        method = depreciation_method.strip().lower()
        if method not in {"category", "straight_line"}:
            raise ValueError("depreciation_method must be category or straight_line")
        life = int(useful_life_months)
        if life <= 0:
            raise ValueError("useful_life_months must be greater than zero")
        purchase_q = self._quantize(purchase_amount)
        residual_q = self._quantize(residual_value)
        if purchase_q <= 0:
            raise ValueError("purchase_amount must be greater than zero")
        if residual_q < 0 or residual_q > purchase_q:
            raise ValueError("residual_value must be between zero and purchase_amount")
        normalized_doc_type = document_type.strip().lower() or "asset_entry"
        sequence_key = (company, normalized_doc_type)
        sequence = self._doc_sequence.get(sequence_key, 0) + 1
        self._doc_sequence[sequence_key] = sequence
        normalized_status = status.strip().lower() or "active"
        if normalized_status not in {"active", "fully_depreciated", "disposed"}:
            raise ValueError("status must be active, fully_depreciated or disposed")
        initial_accumulated = purchase_q - residual_q if normalized_status == "fully_depreciated" else Decimal("0.00")
        asset = FixedAsset(
            asset_id=str(uuid4()),
            document_type=normalized_doc_type,
            sequence_number=sequence,
            company_id=company,
            branch_id=branch,
            asset_code=code,
            name=name.strip(),
            accounting_type=accounting_type.strip().lower() or "general",
            category=category.strip().lower() or "general",
            department=department.strip().upper(),
            responsible=responsible.strip().upper(),
            depreciation_method=method,
            useful_life_months=life,
            purchase_amount=purchase_q,
            residual_value=residual_q,
            accumulated_depreciation=self._quantize(initial_accumulated),
            net_book_value=self._quantize(purchase_q - initial_accumulated),
            status=normalized_status,
            in_inventory=False,
            created_at=self._now(),
        )
        self._assets[asset.asset_id] = asset
        if self._repository is not None:
            self._repository.upsert_asset(asset.as_dict())
        self._push_audit(process="assets", action="asset_created", context=asset.as_dict())
        return asset

    def create_assets_batch(self, items: list[dict[str, object]]) -> list[dict[str, object]]:
        created: list[dict[str, object]] = []
        for item in items:
            asset = self.create_asset(
                company_id=str(item["company_id"]),
                branch_id=str(item["branch_id"]),
                asset_code=str(item["asset_code"]),
                name=str(item["name"]),
                accounting_type=str(item.get("accounting_type", "general")),
                category=str(item.get("category", "general")),
                department=str(item.get("department", "")),
                responsible=str(item.get("responsible", "")),
                depreciation_method=str(item.get("depreciation_method", "category")),
                useful_life_months=int(item["useful_life_months"]),
                purchase_amount=Decimal(str(item["purchase_amount"])),
                residual_value=Decimal(str(item.get("residual_value", "0"))),
                document_type=str(item.get("document_type", "asset_entry")),
                status=str(item.get("status", "active")),
            )
            created.append(asset.as_dict())
        return created

    def register_depreciation(
        self,
        asset_id: str,
        amount: Decimal,
        reason: str = "period_depreciation",
    ) -> tuple[FixedAsset, FixedAssetMovement]:
        asset = self._get_asset(asset_id)
        amount_q = self._quantize(amount)
        if amount_q <= 0:
            raise ValueError("amount must be greater than zero")
        max_accumulated = self._quantize(asset.purchase_amount - asset.residual_value)
        updated_accumulated = self._quantize(asset.accumulated_depreciation + amount_q)
        if updated_accumulated > max_accumulated:
            updated_accumulated = max_accumulated
            amount_q = self._quantize(updated_accumulated - asset.accumulated_depreciation)
        updated = self._replace_asset(
            asset=asset,
            accumulated_depreciation=updated_accumulated,
            net_book_value=self._quantize(asset.purchase_amount - updated_accumulated),
            status="fully_depreciated" if updated_accumulated >= max_accumulated else asset.status,
        )
        movement = self._new_movement(
            asset_id=asset_id,
            movement_type="depreciation",
            amount=amount_q,
            reason=reason,
            department=updated.department,
            responsible=updated.responsible,
        )
        self._push_audit(
            process="depreciation",
            action="asset_depreciated",
            context={"asset": updated.as_dict(), "movement": movement.as_dict()},
        )
        return updated, movement

    def register_revaluation(
        self,
        asset_id: str,
        amount: Decimal,
        reason: str = "revaluation",
    ) -> tuple[FixedAsset, FixedAssetMovement]:
        asset = self._get_asset(asset_id)
        amount_q = self._quantize(amount)
        if amount_q == 0:
            raise ValueError("amount cannot be zero")
        updated_purchase = self._quantize(asset.purchase_amount + amount_q)
        if updated_purchase <= 0:
            raise ValueError("revaluation leaves asset with invalid value")
        updated = self._replace_asset(
            asset=asset,
            purchase_amount=updated_purchase,
            net_book_value=self._quantize(updated_purchase - asset.accumulated_depreciation),
        )
        movement = self._new_movement(
            asset_id=asset_id,
            movement_type="revaluation",
            amount=amount_q,
            reason=reason,
            department=updated.department,
            responsible=updated.responsible,
        )
        self._push_audit(
            process="revaluation",
            action="asset_revalued",
            context={"asset": updated.as_dict(), "movement": movement.as_dict()},
        )
        return updated, movement

    def transfer_asset(
        self,
        asset_id: str,
        department: str,
        responsible: str,
        reason: str = "department_transfer",
    ) -> tuple[FixedAsset, FixedAssetMovement]:
        asset = self._get_asset(asset_id)
        next_department = department.strip().upper()
        next_responsible = responsible.strip().upper()
        if not next_department or not next_responsible:
            raise ValueError("department and responsible are required")
        updated = self._replace_asset(
            asset=asset,
            department=next_department,
            responsible=next_responsible,
        )
        movement = self._new_movement(
            asset_id=asset_id,
            movement_type="transfer",
            amount=Decimal("0.00"),
            reason=reason,
            department=next_department,
            responsible=next_responsible,
        )
        self._push_audit(
            process="transfer",
            action="asset_transferred",
            context={"asset": updated.as_dict(), "movement": movement.as_dict()},
        )
        return updated, movement

    def send_to_inventory(self, asset_id: str, reason: str = "billing_output") -> tuple[FixedAsset, FixedAssetMovement]:
        asset = self._get_asset(asset_id)
        updated = self._replace_asset(asset=asset, in_inventory=True, status="disposed")
        movement = self._new_movement(
            asset_id=asset_id,
            movement_type="to_inventory",
            amount=updated.net_book_value,
            reason=reason,
            department=updated.department,
            responsible=updated.responsible,
        )
        self._push_audit(
            process="inventory_output",
            action="asset_sent_to_inventory",
            context={"asset": updated.as_dict(), "movement": movement.as_dict()},
        )
        return updated, movement

    def register_deferred_expense(
        self,
        company_id: str,
        branch_id: str,
        expense_code: str,
        description: str,
        total_amount: Decimal,
        start_date: date,
        months: int,
        document_type: str = "deferred_entry",
    ) -> DeferredExpense:
        company = company_id.strip().upper()
        branch = branch_id.strip().upper()
        if not company or not branch:
            raise ValueError("company_id and branch_id are required")
        total_q = self._quantize(total_amount)
        if total_q <= 0:
            raise ValueError("total_amount must be greater than zero")
        total_months = int(months)
        if total_months <= 0:
            raise ValueError("months must be greater than zero")
        normalized_doc_type = document_type.strip().lower() or "deferred_entry"
        sequence_key = (company, normalized_doc_type)
        sequence = self._doc_sequence.get(sequence_key, 0) + 1
        self._doc_sequence[sequence_key] = sequence
        deferred = DeferredExpense(
            deferred_id=str(uuid4()),
            company_id=company,
            branch_id=branch,
            document_type=normalized_doc_type,
            sequence_number=sequence,
            expense_code=expense_code.strip().upper(),
            description=description.strip(),
            total_amount=total_q,
            monthly_amortization=self._quantize(total_q / Decimal(str(total_months))),
            start_date=start_date.isoformat(),
            months=total_months,
            created_at=self._now(),
        )
        self._deferred_expenses[deferred.deferred_id] = deferred
        if self._repository is not None:
            self._repository.upsert_deferred_expense(deferred.as_dict())
        self._push_audit(
            process="deferred_expenses",
            action="deferred_expense_registered",
            context=deferred.as_dict(),
        )
        return deferred

    def list_inventory_assets(
        self,
        company_id: str | None = None,
        branch_id: str | None = None,
    ) -> list[dict[str, object]]:
        company = (company_id or "").strip().upper()
        branch = (branch_id or "").strip().upper()
        rows = [asset for asset in self._assets.values()]
        if company:
            rows = [asset for asset in rows if asset.company_id == company]
        if branch:
            rows = [asset for asset in rows if asset.branch_id == branch]
        rows.sort(key=lambda item: item.asset_code)
        return [asset.as_dict() for asset in rows]

    def list_asset_movements(self, asset_id: str) -> list[dict[str, object]]:
        return [movement.as_dict() for movement in self._movements if movement.asset_id == asset_id]

    def export_assets_rows(
        self,
        company_id: str | None = None,
        branch_id: str | None = None,
    ) -> list[dict[str, object]]:
        assets = self.list_inventory_assets(company_id=company_id, branch_id=branch_id)
        rows: list[dict[str, object]] = []
        for asset in assets:
            rows.append(
                {
                    "asset_code": asset["asset_code"],
                    "name": asset["name"],
                    "company_id": asset["company_id"],
                    "branch_id": asset["branch_id"],
                    "category": asset["category"],
                    "department": asset["department"],
                    "responsible": asset["responsible"],
                    "status": asset["status"],
                    "purchase_amount": asset["purchase_amount"],
                    "accumulated_depreciation": asset["accumulated_depreciation"],
                    "net_book_value": asset["net_book_value"],
                    "in_inventory": asset["in_inventory"],
                }
            )
        return rows

    def list_audit_events(self, limit: int = 100) -> list[dict[str, object]]:
        return [event.as_dict() for event in self._audit_events[-limit:]]

    def asset_by_id(self, asset_id: str) -> dict[str, object]:
        return self._get_asset(asset_id).as_dict()

    def _replace_asset(self, asset: FixedAsset, **changes: object) -> FixedAsset:
        updated = FixedAsset(
            asset_id=asset.asset_id,
            document_type=str(changes.get("document_type", asset.document_type)),
            sequence_number=int(changes.get("sequence_number", asset.sequence_number)),
            company_id=str(changes.get("company_id", asset.company_id)),
            branch_id=str(changes.get("branch_id", asset.branch_id)),
            asset_code=str(changes.get("asset_code", asset.asset_code)),
            name=str(changes.get("name", asset.name)),
            accounting_type=str(changes.get("accounting_type", asset.accounting_type)),
            category=str(changes.get("category", asset.category)),
            department=str(changes.get("department", asset.department)),
            responsible=str(changes.get("responsible", asset.responsible)),
            depreciation_method=str(changes.get("depreciation_method", asset.depreciation_method)),
            useful_life_months=int(changes.get("useful_life_months", asset.useful_life_months)),
            purchase_amount=self._quantize(
                Decimal(str(changes.get("purchase_amount", asset.purchase_amount)))
            ),
            residual_value=self._quantize(
                Decimal(str(changes.get("residual_value", asset.residual_value)))
            ),
            accumulated_depreciation=self._quantize(
                Decimal(str(changes.get("accumulated_depreciation", asset.accumulated_depreciation)))
            ),
            net_book_value=self._quantize(
                Decimal(str(changes.get("net_book_value", asset.net_book_value)))
            ),
            status=str(changes.get("status", asset.status)),
            in_inventory=bool(changes.get("in_inventory", asset.in_inventory)),
            created_at=asset.created_at,
        )
        self._assets[asset.asset_id] = updated
        if self._repository is not None:
            self._repository.upsert_asset(updated.as_dict())
        return updated

    def _new_movement(
        self,
        asset_id: str,
        movement_type: str,
        amount: Decimal,
        reason: str,
        department: str,
        responsible: str,
    ) -> FixedAssetMovement:
        sequence = self._movement_sequence.get(asset_id, 0) + 1
        self._movement_sequence[asset_id] = sequence
        movement = FixedAssetMovement(
            movement_id=str(uuid4()),
            asset_id=asset_id,
            movement_type=movement_type.strip().lower(),
            sequence_number=sequence,
            amount=self._quantize(amount),
            reason=reason.strip(),
            department=department.strip().upper(),
            responsible=responsible.strip().upper(),
            happened_at=self._now(),
        )
        self._movements.append(movement)
        if self._repository is not None:
            self._repository.add_movement(movement.as_dict())
        return movement

    def _get_asset(self, asset_id: str) -> FixedAsset:
        asset = self._assets.get(asset_id)
        if asset is None:
            raise ValueError("asset not found")
        return asset

    def _push_audit(self, process: str, action: str, context: dict[str, object]) -> None:
        event = ModuleAuditRecord(
            event_id=str(uuid4()),
            process=process,
            action=action,
            context=context,
            happened_at=self._now(),
        )
        self._audit_events.append(event)
        if self._repository is not None:
            self._repository.add_audit_event(
                {
                    "event_id": event.event_id,
                    "process": event.process,
                    "action": event.action,
                    "context_json": json.dumps(event.context, ensure_ascii=True),
                    "happened_at": event.happened_at,
                }
            )

    def _hydrate(self, snapshot: dict[str, object]) -> None:
        for row in snapshot.get("assets", []):
            asset_row = dict(row)
            asset = FixedAsset(
                asset_id=str(asset_row["asset_id"]),
                document_type=str(asset_row["document_type"]),
                sequence_number=int(asset_row["sequence_number"]),
                company_id=str(asset_row["company_id"]),
                branch_id=str(asset_row["branch_id"]),
                asset_code=str(asset_row["asset_code"]),
                name=str(asset_row["name"]),
                accounting_type=str(asset_row["accounting_type"]),
                category=str(asset_row["category"]),
                department=str(asset_row["department"]),
                responsible=str(asset_row["responsible"]),
                depreciation_method=str(asset_row["depreciation_method"]),
                useful_life_months=int(asset_row["useful_life_months"]),
                purchase_amount=Decimal(str(asset_row["purchase_amount"])),
                residual_value=Decimal(str(asset_row["residual_value"])),
                accumulated_depreciation=Decimal(str(asset_row["accumulated_depreciation"])),
                net_book_value=Decimal(str(asset_row["net_book_value"])),
                status=str(asset_row["status"]),
                in_inventory=bool(asset_row["in_inventory"]),
                created_at=str(asset_row["created_at"]),
            )
            self._assets[asset.asset_id] = asset
            sequence_key = (asset.company_id, asset.document_type)
            self._doc_sequence[sequence_key] = max(
                self._doc_sequence.get(sequence_key, 0),
                asset.sequence_number,
            )

        for row in snapshot.get("movements", []):
            movement_row = dict(row)
            movement = FixedAssetMovement(
                movement_id=str(movement_row["movement_id"]),
                asset_id=str(movement_row["asset_id"]),
                movement_type=str(movement_row["movement_type"]),
                sequence_number=int(movement_row["sequence_number"]),
                amount=Decimal(str(movement_row["amount"])),
                reason=str(movement_row["reason"]),
                department=str(movement_row["department"]),
                responsible=str(movement_row["responsible"]),
                happened_at=str(movement_row["happened_at"]),
            )
            self._movements.append(movement)
            self._movement_sequence[movement.asset_id] = max(
                self._movement_sequence.get(movement.asset_id, 0),
                movement.sequence_number,
            )

        for row in snapshot.get("deferred_expenses", []):
            item_row = dict(row)
            deferred = DeferredExpense(
                deferred_id=str(item_row["deferred_id"]),
                company_id=str(item_row["company_id"]),
                branch_id=str(item_row["branch_id"]),
                document_type=str(item_row["document_type"]),
                sequence_number=int(item_row["sequence_number"]),
                expense_code=str(item_row["expense_code"]),
                description=str(item_row["description"]),
                total_amount=Decimal(str(item_row["total_amount"])),
                monthly_amortization=Decimal(str(item_row["monthly_amortization"])),
                start_date=str(item_row["start_date"]),
                months=int(item_row["months"]),
                created_at=str(item_row["created_at"]),
            )
            self._deferred_expenses[deferred.deferred_id] = deferred
            sequence_key = (deferred.company_id, deferred.document_type)
            self._doc_sequence[sequence_key] = max(
                self._doc_sequence.get(sequence_key, 0),
                deferred.sequence_number,
            )

        for row in snapshot.get("audits", []):
            audit_row = dict(row)
            raw_context = str(audit_row["context_json"])
            try:
                context = json.loads(raw_context)
            except ValueError:
                context = {"raw": raw_context}
            self._audit_events.append(
                ModuleAuditRecord(
                    event_id=str(audit_row["event_id"]),
                    process=str(audit_row["process"]),
                    action=str(audit_row["action"]),
                    context=context,
                    happened_at=str(audit_row["happened_at"]),
                )
            )

    def _quantize(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _now(self) -> str:
        return datetime.now(UTC).isoformat()

