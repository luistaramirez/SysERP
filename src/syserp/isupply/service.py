from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
import json
from uuid import uuid4

from syserp.core import ModuleAuditRecord
from syserp.isupply.persistence import IsupplyRepository


@dataclass(slots=True, frozen=True)
class Product:
    product_id: str
    company_id: str
    branch_id: str
    sku: str
    name: str
    product_type: str
    accounting_type: str
    product_group: str
    line: str
    subline: str
    serial_tracking: bool
    packages: list[dict[str, object]]
    combo_items: list[dict[str, object]]
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "product_id": self.product_id,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "sku": self.sku,
            "name": self.name,
            "product_type": self.product_type,
            "accounting_type": self.accounting_type,
            "product_group": self.product_group,
            "line": self.line,
            "subline": self.subline,
            "serial_tracking": self.serial_tracking,
            "packages": self.packages,
            "combo_items": self.combo_items,
            "created_at": self.created_at,
        }


@dataclass(slots=True, frozen=True)
class StockMovement:
    movement_id: str
    document_type: str
    sequence_number: int
    company_id: str
    branch_id: str
    product_id: str
    warehouse_id: str
    movement_type: str
    quantity: Decimal
    serial_number: str
    reference_document_id: str
    reference_encf: str
    currency: str
    unit_cost: Decimal
    happened_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "movement_id": self.movement_id,
            "document_type": self.document_type,
            "sequence_number": self.sequence_number,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "product_id": self.product_id,
            "warehouse_id": self.warehouse_id,
            "movement_type": self.movement_type,
            "quantity": str(self.quantity),
            "serial_number": self.serial_number,
            "reference_document_id": self.reference_document_id,
            "reference_encf": self.reference_encf,
            "currency": self.currency,
            "unit_cost": str(self.unit_cost),
            "happened_at": self.happened_at,
        }


@dataclass(slots=True, frozen=True)
class PhysicalCountSession:
    session_id: str
    company_id: str
    branch_id: str
    warehouse_id: str
    rows: list[dict[str, object]]
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "session_id": self.session_id,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "warehouse_id": self.warehouse_id,
            "rows": self.rows,
            "created_at": self.created_at,
        }


@dataclass(slots=True, frozen=True)
class EncfTransmission:
    transmission_id: str
    company_id: str
    branch_id: str
    transmission_type: str
    reference_document_id: str
    encf_code: str
    dgii_status: str
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "transmission_id": self.transmission_id,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "transmission_type": self.transmission_type,
            "reference_document_id": self.reference_document_id,
            "encf_code": self.encf_code,
            "dgii_status": self.dgii_status,
            "created_at": self.created_at,
        }


class InventorySupplyService:
    """Servicio de Inventario y Suministro."""

    def __init__(self, repository: IsupplyRepository | None = None) -> None:
        self._repository = repository
        self._products: dict[str, Product] = {}
        self._movements: list[StockMovement] = []
        self._stock: dict[tuple[str, str], Decimal] = {}
        self._physical_counts: list[PhysicalCountSession] = []
        self._transmissions: list[EncfTransmission] = []
        self._audit_events: list[ModuleAuditRecord] = []
        self._doc_sequence: dict[tuple[str, str], int] = {}
        self._used_serials: set[str] = set()
        if self._repository is not None:
            self._hydrate(self._repository.load_state())

    def create_product(
        self,
        company_id: str,
        branch_id: str,
        sku: str,
        name: str,
        product_type: str,
        accounting_type: str,
        product_group: str,
        line: str,
        subline: str,
        serial_tracking: bool = False,
        packages: list[dict[str, object]] | None = None,
        combo_items: list[dict[str, object]] | None = None,
    ) -> Product:
        ptype = product_type.strip().lower()
        if ptype not in {"inventory", "supply", "service"}:
            raise ValueError("product_type must be inventory, supply or service")
        product = Product(
            product_id=str(uuid4()),
            company_id=company_id.strip().upper(),
            branch_id=branch_id.strip().upper(),
            sku=sku.strip().upper(),
            name=name.strip(),
            product_type=ptype,
            accounting_type=accounting_type.strip().lower(),
            product_group=product_group.strip().lower(),
            line=line.strip().lower(),
            subline=subline.strip().lower(),
            serial_tracking=bool(serial_tracking),
            packages=list(packages or []),
            combo_items=list(combo_items or []),
            created_at=self._now(),
        )
        self._products[product.product_id] = product
        if self._repository is not None:
            self._repository.upsert_product(
                {
                    **product.as_dict(),
                    "packages_json": json.dumps(product.packages, ensure_ascii=True),
                    "combo_items_json": json.dumps(product.combo_items, ensure_ascii=True),
                }
            )
        self._push_audit("products", "product_created", product.as_dict())
        return product

    def register_movement(
        self,
        company_id: str,
        branch_id: str,
        product_id: str,
        warehouse_id: str,
        movement_type: str,
        quantity: Decimal,
        document_type: str,
        unit_cost: Decimal,
        currency: str = "DOP",
        serial_number: str = "",
        reference_document_id: str = "",
        reference_encf: str = "",
    ) -> StockMovement:
        product = self._get_product(product_id)
        qty = self._quantize(quantity)
        if qty == 0:
            raise ValueError("quantity cannot be zero")
        mtype = movement_type.strip().lower()
        if mtype not in {
            "inbound",
            "outbound",
            "adjustment",
            "return_sale",
            "transfer_in",
            "transfer_out",
            "production_entry",
        }:
            raise ValueError("unsupported movement_type")

        if product.serial_tracking:
            serial = serial_number.strip().upper()
            if not serial:
                raise ValueError("serial_number is required for serial products")
            if mtype in {"inbound", "transfer_in", "production_entry", "return_sale"}:
                if serial in self._used_serials:
                    raise ValueError("serial_number already registered")
                self._used_serials.add(serial)
            elif mtype in {"outbound", "transfer_out"}:
                if serial not in self._used_serials:
                    raise ValueError("serial_number not found")
                self._used_serials.remove(serial)
        else:
            serial = ""

        key = (product_id, warehouse_id.strip().upper())
        current = self._stock.get(key, Decimal("0.00"))
        if mtype in {"outbound", "transfer_out"}:
            next_value = self._quantize(current - abs(qty))
            movement_qty = -abs(qty)
        elif mtype == "adjustment":
            next_value = self._quantize(current + qty)
            movement_qty = qty
        else:
            next_value = self._quantize(current + abs(qty))
            movement_qty = abs(qty)

        if next_value < 0:
            raise ValueError("insufficient stock")
        self._stock[key] = next_value

        dtype = document_type.strip().lower()
        sequence_key = (company_id.strip().upper(), dtype)
        sequence = self._doc_sequence.get(sequence_key, 0) + 1
        self._doc_sequence[sequence_key] = sequence
        movement = StockMovement(
            movement_id=str(uuid4()),
            document_type=dtype,
            sequence_number=sequence,
            company_id=company_id.strip().upper(),
            branch_id=branch_id.strip().upper(),
            product_id=product_id,
            warehouse_id=warehouse_id.strip().upper(),
            movement_type=mtype,
            quantity=self._quantize(movement_qty),
            serial_number=serial,
            reference_document_id=reference_document_id.strip().upper(),
            reference_encf=reference_encf.strip().upper(),
            currency=currency.strip().upper(),
            unit_cost=self._quantize(unit_cost),
            happened_at=self._now(),
        )
        self._movements.append(movement)
        if self._repository is not None:
            self._repository.add_movement(movement.as_dict())
            self._repository.upsert_stock_snapshot(product_id, movement.warehouse_id, str(next_value))
        self._push_audit(
            "movements",
            "movement_registered",
            {"movement": movement.as_dict(), "current_stock": str(next_value)},
        )
        return movement

    def transfer_between_warehouses(
        self,
        company_id: str,
        branch_id: str,
        product_id: str,
        from_warehouse: str,
        to_warehouse: str,
        quantity: Decimal,
        unit_cost: Decimal,
        serial_number: str = "",
    ) -> dict[str, object]:
        out_movement = self.register_movement(
            company_id=company_id,
            branch_id=branch_id,
            product_id=product_id,
            warehouse_id=from_warehouse,
            movement_type="transfer_out",
            quantity=quantity,
            document_type="transfer_out",
            unit_cost=unit_cost,
            serial_number=serial_number,
        )
        in_movement = self.register_movement(
            company_id=company_id,
            branch_id=branch_id,
            product_id=product_id,
            warehouse_id=to_warehouse,
            movement_type="transfer_in",
            quantity=quantity,
            document_type="transfer_in",
            unit_cost=unit_cost,
            serial_number=serial_number,
        )
        return {"out": out_movement.as_dict(), "in": in_movement.as_dict()}

    def register_sales_return(
        self,
        company_id: str,
        branch_id: str,
        product_id: str,
        warehouse_id: str,
        quantity: Decimal,
        unit_cost: Decimal,
        reference_document_id: str,
        reference_encf: str,
        serial_number: str = "",
    ) -> StockMovement:
        return self.register_movement(
            company_id=company_id,
            branch_id=branch_id,
            product_id=product_id,
            warehouse_id=warehouse_id,
            movement_type="return_sale",
            quantity=quantity,
            document_type="return_sale",
            unit_cost=unit_cost,
            reference_document_id=reference_document_id,
            reference_encf=reference_encf,
            serial_number=serial_number,
        )

    def register_production_entry(
        self,
        company_id: str,
        branch_id: str,
        product_id: str,
        warehouse_id: str,
        quantity: Decimal,
        unit_cost: Decimal,
        serial_number: str = "",
    ) -> StockMovement:
        return self.register_movement(
            company_id=company_id,
            branch_id=branch_id,
            product_id=product_id,
            warehouse_id=warehouse_id,
            movement_type="production_entry",
            quantity=quantity,
            document_type="production_entry",
            unit_cost=unit_cost,
            serial_number=serial_number,
        )

    def stock_report(
        self,
        company_id: str | None = None,
        branch_id: str | None = None,
        currency: str = "DOP",
        usd_rate: Decimal = Decimal("58.00"),
    ) -> list[dict[str, object]]:
        result: list[dict[str, object]] = []
        multiplier = Decimal("1.00")
        normalized_currency = currency.strip().upper()
        if normalized_currency == "USD":
            multiplier = Decimal("1.00") / self._quantize(usd_rate)
        for (product_id, warehouse_id), quantity in sorted(self._stock.items()):
            product = self._products.get(product_id)
            if product is None:
                continue
            if company_id and product.company_id != company_id.strip().upper():
                continue
            if branch_id and product.branch_id != branch_id.strip().upper():
                continue
            unit_cost = self._latest_unit_cost(product_id)
            total_value = self._quantize(quantity * unit_cost * multiplier)
            result.append(
                {
                    "product_id": product_id,
                    "sku": product.sku,
                    "name": product.name,
                    "warehouse_id": warehouse_id,
                    "quantity": str(quantity),
                    "currency": normalized_currency,
                    "total_value": str(total_value),
                }
            )
        return result

    def report_by_dimension(
        self,
        dimension: str,
        company_id: str | None = None,
        branch_id: str | None = None,
    ) -> list[dict[str, object]]:
        normalized = dimension.strip().lower()
        dimension_map = {
            "product": "sku",
            "group": "product_group",
            "line": "line",
            "subline": "subline",
            "accounting_type": "accounting_type",
        }
        attr = dimension_map.get(normalized)
        if attr is None:
            raise ValueError("unsupported dimension")
        grouped: dict[str, Decimal] = {}
        for (product_id, _warehouse), qty in self._stock.items():
            product = self._products.get(product_id)
            if product is None:
                continue
            if company_id and product.company_id != company_id.strip().upper():
                continue
            if branch_id and product.branch_id != branch_id.strip().upper():
                continue
            key = str(getattr(product, attr))
            grouped[key] = self._quantize(grouped.get(key, Decimal("0.00")) + qty)
        return [{"dimension": key, "quantity": str(value)} for key, value in sorted(grouped.items())]

    def register_physical_count(
        self,
        company_id: str,
        branch_id: str,
        warehouse_id: str,
        rows: list[dict[str, object]],
    ) -> PhysicalCountSession:
        if not rows:
            raise ValueError("rows are required")
        sanitized_rows: list[dict[str, object]] = []
        for row in rows:
            product_id = str(row["product_id"])
            counted_qty = self._quantize(Decimal(str(row["counted_qty"])))
            key = (product_id, warehouse_id.strip().upper())
            self._stock[key] = counted_qty
            if self._repository is not None:
                self._repository.upsert_stock_snapshot(product_id, key[1], str(counted_qty))
            sanitized_rows.append({"product_id": product_id, "counted_qty": str(counted_qty)})
        session = PhysicalCountSession(
            session_id=str(uuid4()),
            company_id=company_id.strip().upper(),
            branch_id=branch_id.strip().upper(),
            warehouse_id=warehouse_id.strip().upper(),
            rows=sanitized_rows,
            created_at=self._now(),
        )
        self._physical_counts.append(session)
        if self._repository is not None:
            self._repository.add_physical_count(
                {**session.as_dict(), "rows_json": json.dumps(session.rows, ensure_ascii=True)}
            )
        self._push_audit("physical_count", "physical_count_registered", session.as_dict())
        return session

    def physical_count_history(
        self,
        company_id: str | None = None,
        branch_id: str | None = None,
    ) -> list[dict[str, object]]:
        rows = list(self._physical_counts)
        if company_id:
            rows = [row for row in rows if row.company_id == company_id.strip().upper()]
        if branch_id:
            rows = [row for row in rows if row.branch_id == branch_id.strip().upper()]
        return [row.as_dict() for row in rows]

    def send_purchase_encf(
        self,
        company_id: str,
        branch_id: str,
        reference_document_id: str,
        encf_code: str,
    ) -> EncfTransmission:
        transmission = EncfTransmission(
            transmission_id=str(uuid4()),
            company_id=company_id.strip().upper(),
            branch_id=branch_id.strip().upper(),
            transmission_type="purchase_e41",
            reference_document_id=reference_document_id.strip().upper(),
            encf_code=encf_code.strip().upper(),
            dgii_status="sent",
            created_at=self._now(),
        )
        self._transmissions.append(transmission)
        if self._repository is not None:
            self._repository.add_transmission(transmission.as_dict())
        self._push_audit("dgii", "purchase_encf_sent", transmission.as_dict())
        return transmission

    def send_return_encf(
        self,
        company_id: str,
        branch_id: str,
        reference_document_id: str,
        encf_code: str,
    ) -> EncfTransmission:
        transmission = EncfTransmission(
            transmission_id=str(uuid4()),
            company_id=company_id.strip().upper(),
            branch_id=branch_id.strip().upper(),
            transmission_type="return_e34",
            reference_document_id=reference_document_id.strip().upper(),
            encf_code=encf_code.strip().upper(),
            dgii_status="sent",
            created_at=self._now(),
        )
        self._transmissions.append(transmission)
        if self._repository is not None:
            self._repository.add_transmission(transmission.as_dict())
        self._push_audit("dgii", "return_encf_sent", transmission.as_dict())
        return transmission

    def list_audit_events(self, limit: int = 100) -> list[dict[str, object]]:
        return [event.as_dict() for event in self._audit_events[-limit:]]

    def product_by_id(self, product_id: str) -> dict[str, object]:
        return self._get_product(product_id).as_dict()

    def _latest_unit_cost(self, product_id: str) -> Decimal:
        for movement in reversed(self._movements):
            if movement.product_id == product_id:
                return movement.unit_cost
        return Decimal("0.00")

    def _get_product(self, product_id: str) -> Product:
        product = self._products.get(product_id)
        if product is None:
            raise ValueError("product not found")
        return product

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
        for row in snapshot.get("products", []):
            data = dict(row)
            try:
                packages = json.loads(str(data["packages_json"]))
            except ValueError:
                packages = []
            try:
                combo_items = json.loads(str(data["combo_items_json"]))
            except ValueError:
                combo_items = []
            product = Product(
                product_id=str(data["product_id"]),
                company_id=str(data["company_id"]),
                branch_id=str(data["branch_id"]),
                sku=str(data["sku"]),
                name=str(data["name"]),
                product_type=str(data["product_type"]),
                accounting_type=str(data["accounting_type"]),
                product_group=str(data["product_group"]),
                line=str(data["line"]),
                subline=str(data["subline"]),
                serial_tracking=bool(data["serial_tracking"]),
                packages=packages,
                combo_items=combo_items,
                created_at=str(data["created_at"]),
            )
            self._products[product.product_id] = product

        for row in snapshot.get("movements", []):
            data = dict(row)
            movement = StockMovement(
                movement_id=str(data["movement_id"]),
                document_type=str(data["document_type"]),
                sequence_number=int(data["sequence_number"]),
                company_id=str(data["company_id"]),
                branch_id=str(data["branch_id"]),
                product_id=str(data["product_id"]),
                warehouse_id=str(data["warehouse_id"]),
                movement_type=str(data["movement_type"]),
                quantity=Decimal(str(data["quantity"])),
                serial_number=str(data["serial_number"]),
                reference_document_id=str(data["reference_document_id"]),
                reference_encf=str(data["reference_encf"]),
                currency=str(data["currency"]),
                unit_cost=Decimal(str(data["unit_cost"])),
                happened_at=str(data["happened_at"]),
            )
            self._movements.append(movement)
            if movement.serial_number:
                self._used_serials.add(movement.serial_number)
            key = (movement.company_id, movement.document_type)
            self._doc_sequence[key] = max(self._doc_sequence.get(key, 0), movement.sequence_number)

        for row in snapshot.get("stock", []):
            data = dict(row)
            self._stock[(str(data["product_id"]), str(data["warehouse_id"]))] = Decimal(str(data["quantity"]))

        for row in snapshot.get("counts", []):
            data = dict(row)
            try:
                rows = json.loads(str(data["rows_json"]))
            except ValueError:
                rows = []
            self._physical_counts.append(
                PhysicalCountSession(
                    session_id=str(data["session_id"]),
                    company_id=str(data["company_id"]),
                    branch_id=str(data["branch_id"]),
                    warehouse_id=str(data["warehouse_id"]),
                    rows=rows,
                    created_at=str(data["created_at"]),
                )
            )

        for row in snapshot.get("transmissions", []):
            data = dict(row)
            self._transmissions.append(
                EncfTransmission(
                    transmission_id=str(data["transmission_id"]),
                    company_id=str(data["company_id"]),
                    branch_id=str(data["branch_id"]),
                    transmission_type=str(data["transmission_type"]),
                    reference_document_id=str(data["reference_document_id"]),
                    encf_code=str(data["encf_code"]),
                    dgii_status=str(data["dgii_status"]),
                    created_at=str(data["created_at"]),
                )
            )

        for row in snapshot.get("audits", []):
            data = dict(row)
            raw_context = str(data["context_json"])
            try:
                context = json.loads(raw_context)
            except ValueError:
                context = {"raw": raw_context}
            self._audit_events.append(
                ModuleAuditRecord(
                    event_id=str(data["event_id"]),
                    process=str(data["process"]),
                    action=str(data["action"]),
                    context=context,
                    happened_at=str(data["happened_at"]),
                )
            )

    def _quantize(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _now(self) -> str:
        return datetime.now(UTC).isoformat()

