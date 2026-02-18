from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
import json
from uuid import uuid4

from syserp.core import ModuleAuditRecord
from syserp.billing.persistence import BillingRepository


@dataclass(slots=True, frozen=True)
class BillingDocument:
    document_id: str
    document_type: str
    sequence_number: int
    company_id: str
    branch_id: str
    customer_id: str
    seller_id: str
    route_group: str
    route_id: str
    zone: str
    customer_type: str
    currency: str
    exchange_rate: Decimal
    subtotal: Decimal
    total: Decimal
    installment_count: int
    installment_amount: Decimal
    status: str
    ncf_type: str
    encf_code: str
    dgii_status: str
    print_count: int
    email_sent: bool
    lines: list[dict[str, object]]
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "document_id": self.document_id,
            "document_type": self.document_type,
            "sequence_number": self.sequence_number,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "customer_id": self.customer_id,
            "seller_id": self.seller_id,
            "route_group": self.route_group,
            "route_id": self.route_id,
            "zone": self.zone,
            "customer_type": self.customer_type,
            "currency": self.currency,
            "exchange_rate": str(self.exchange_rate),
            "subtotal": str(self.subtotal),
            "total": str(self.total),
            "installment_count": self.installment_count,
            "installment_amount": str(self.installment_amount),
            "status": self.status,
            "ncf_type": self.ncf_type,
            "encf_code": self.encf_code,
            "dgii_status": self.dgii_status,
            "print_count": self.print_count,
            "email_sent": self.email_sent,
            "lines": self.lines,
            "created_at": self.created_at,
        }


@dataclass(slots=True, frozen=True)
class PriceList:
    list_id: str
    company_id: str
    branch_id: str
    name: str
    currency: str
    active: bool
    items: list[dict[str, object]]
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "list_id": self.list_id,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "name": self.name,
            "currency": self.currency,
            "active": self.active,
            "items": self.items,
            "created_at": self.created_at,
        }


@dataclass(slots=True, frozen=True)
class Carrier:
    carrier_id: str
    company_id: str
    branch_id: str
    name: str
    vehicle_plate: str
    vehicle_type: str
    active: bool
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "carrier_id": self.carrier_id,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "name": self.name,
            "vehicle_plate": self.vehicle_plate,
            "vehicle_type": self.vehicle_type,
            "active": self.active,
            "created_at": self.created_at,
        }


class BillingService:
    """Servicio principal de facturacion."""

    def __init__(self, repository: BillingRepository | None = None) -> None:
        self._repository = repository
        self._documents: dict[str, BillingDocument] = {}
        self._price_lists: dict[str, PriceList] = {}
        self._carriers: dict[str, Carrier] = {}
        self._loyalty_points: dict[str, Decimal] = {}
        self._audit_events: list[ModuleAuditRecord] = []
        self._doc_sequence: dict[tuple[str, str], int] = {}
        if self._repository is not None:
            self._hydrate(self._repository.load_state())

    def create_price_list(
        self,
        company_id: str,
        branch_id: str,
        name: str,
        currency: str,
        items: list[dict[str, object]],
        active: bool = True,
    ) -> PriceList:
        price_list = PriceList(
            list_id=str(uuid4()),
            company_id=company_id.strip().upper(),
            branch_id=branch_id.strip().upper(),
            name=name.strip(),
            currency=currency.strip().upper(),
            active=active,
            items=items,
            created_at=self._now(),
        )
        self._price_lists[price_list.list_id] = price_list
        if self._repository is not None:
            self._repository.upsert_price_list(
                {
                    **price_list.as_dict(),
                    "items_json": json.dumps(price_list.items, ensure_ascii=True),
                }
            )
        self._push_audit("price_lists", "price_list_created", price_list.as_dict())
        return price_list

    def create_carrier(
        self,
        company_id: str,
        branch_id: str,
        name: str,
        vehicle_plate: str,
        vehicle_type: str,
    ) -> Carrier:
        carrier = Carrier(
            carrier_id=str(uuid4()),
            company_id=company_id.strip().upper(),
            branch_id=branch_id.strip().upper(),
            name=name.strip(),
            vehicle_plate=vehicle_plate.strip().upper(),
            vehicle_type=vehicle_type.strip().lower(),
            active=True,
            created_at=self._now(),
        )
        self._carriers[carrier.carrier_id] = carrier
        if self._repository is not None:
            self._repository.upsert_carrier(carrier.as_dict())
        self._push_audit("carriers", "carrier_created", carrier.as_dict())
        return carrier

    def set_loyalty_points(self, customer_id: str, points: Decimal) -> dict[str, str]:
        value = self._quantize(points)
        if value < 0:
            raise ValueError("points must be greater than or equal to zero")
        customer = customer_id.strip().upper()
        self._loyalty_points[customer] = value
        if self._repository is not None:
            self._repository.upsert_loyalty(customer, str(value))
        result = {"customer_id": customer, "points": str(value)}
        self._push_audit("loyalty", "points_updated", result)
        return result

    def create_document(
        self,
        company_id: str,
        branch_id: str,
        document_type: str,
        customer_id: str,
        seller_id: str,
        currency: str,
        exchange_rate: Decimal,
        lines: list[dict[str, object]],
        installment_count: int = 1,
        ncf_type: str = "ncf",
        route_group: str = "",
        route_id: str = "",
        zone: str = "",
        customer_type: str = "",
        encf_code: str = "",
    ) -> BillingDocument:
        company = company_id.strip().upper()
        branch = branch_id.strip().upper()
        dtype = document_type.strip().lower()
        if dtype not in {"quotation", "pre_invoice", "invoice", "delivery_note", "pos_invoice", "service_invoice"}:
            raise ValueError("unsupported document_type")
        if not lines:
            raise ValueError("lines are required")
        sequence_key = (company, dtype)
        sequence = self._doc_sequence.get(sequence_key, 0) + 1
        self._doc_sequence[sequence_key] = sequence

        subtotal = Decimal("0.00")
        for line in lines:
            qty = Decimal(str(line.get("quantity", "0")))
            price = Decimal(str(line.get("unit_price", "0")))
            subtotal += qty * price
        subtotal_q = self._quantize(subtotal)
        rate_q = self._quantize(exchange_rate)
        total_q = self._quantize(subtotal_q * rate_q)
        count = int(installment_count) if int(installment_count) > 0 else 1
        installment_amount = self._quantize(total_q / Decimal(str(count)))

        document = BillingDocument(
            document_id=str(uuid4()),
            document_type=dtype,
            sequence_number=sequence,
            company_id=company,
            branch_id=branch,
            customer_id=customer_id.strip().upper(),
            seller_id=seller_id.strip().upper(),
            route_group=route_group.strip().upper(),
            route_id=route_id.strip().upper(),
            zone=zone.strip().upper(),
            customer_type=customer_type.strip().lower(),
            currency=currency.strip().upper(),
            exchange_rate=rate_q,
            subtotal=subtotal_q,
            total=total_q,
            installment_count=count,
            installment_amount=installment_amount,
            status="active",
            ncf_type=ncf_type.strip().lower(),
            encf_code=encf_code.strip().upper(),
            dgii_status="pending",
            print_count=0,
            email_sent=False,
            lines=lines,
            created_at=self._now(),
        )
        self._documents[document.document_id] = document
        if self._repository is not None:
            self._repository.upsert_document(
                {
                    **document.as_dict(),
                    "lines_json": json.dumps(document.lines, ensure_ascii=True),
                }
            )
        self._push_audit(
            "documents",
            "document_created",
            {
                **document.as_dict(),
                "inventory_interface": True,
                "accounts_receivable_interface": True,
                "accounting_interface": True,
            },
        )
        return document

    def mark_printed(self, document_id: str, reprint: bool = False) -> BillingDocument:
        document = self._get_document(document_id)
        updated = self._replace_document(
            document,
            print_count=document.print_count + 1,
        )
        self._push_audit(
            "printing",
            "document_reprinted" if reprint else "document_printed",
            updated.as_dict(),
        )
        return updated

    def cancel_document(self, document_id: str, reason: str = "annulled") -> BillingDocument:
        document = self._get_document(document_id)
        updated = self._replace_document(document, status="cancelled", dgii_status="cancelled")
        self._push_audit("documents", "document_cancelled", {"reason": reason, **updated.as_dict()})
        return updated

    def send_document_to_dgii(self, document_id: str) -> BillingDocument:
        document = self._get_document(document_id)
        updated = self._replace_document(document, dgii_status="sent")
        self._push_audit("dgii", "encf_sent", updated.as_dict())
        return updated

    def cancel_unused_encf(self, company_id: str, branch_id: str, encf_codes: list[str]) -> dict[str, object]:
        codes = [code.strip().upper() for code in encf_codes if code.strip()]
        result = {
            "company_id": company_id.strip().upper(),
            "branch_id": branch_id.strip().upper(),
            "cancelled_encf_codes": codes,
            "status": "sent",
        }
        self._push_audit("dgii", "unused_encf_cancelled", result)
        return result

    def send_pdf_email(self, document_id: str, recipient_email: str) -> BillingDocument:
        document = self._get_document(document_id)
        updated = self._replace_document(document, email_sent=True)
        self._push_audit(
            "email",
            "pdf_sent",
            {"document_id": document_id, "recipient_email": recipient_email.strip().lower()},
        )
        return updated

    def dispatch_report(self, company_id: str | None = None, branch_id: str | None = None) -> list[dict[str, object]]:
        rows = self._filter_documents(company_id, branch_id)
        return [
            {
                "document_id": document.document_id,
                "customer_id": document.customer_id,
                "route_group": document.route_group,
                "route_id": document.route_id,
                "zone": document.zone,
                "total": str(document.total),
                "status": document.status,
            }
            for document in rows
        ]

    def dgii_607_rows(self, company_id: str | None = None, branch_id: str | None = None) -> list[dict[str, object]]:
        rows = self._filter_documents(company_id, branch_id)
        return [
            {
                "encf_code": doc.encf_code,
                "customer_id": doc.customer_id,
                "ncf_type": doc.ncf_type,
                "total": str(doc.total),
                "status": doc.status,
                "created_at": doc.created_at,
            }
            for doc in rows
            if doc.status == "active"
        ]

    def dgii_608_rows(self, company_id: str | None = None, branch_id: str | None = None) -> list[dict[str, object]]:
        rows = self._filter_documents(company_id, branch_id)
        return [
            {
                "encf_code": doc.encf_code,
                "document_id": doc.document_id,
                "status": doc.status,
                "reason": "cancelled",
                "created_at": doc.created_at,
            }
            for doc in rows
            if doc.status == "cancelled"
        ]

    def dgii_txt(self, rows: list[dict[str, object]]) -> str:
        if not rows:
            return ""
        headers = list(rows[0].keys())
        lines = ["|".join(headers)]
        for row in rows:
            lines.append("|".join(str(row.get(header, "")) for header in headers))
        return "\n".join(lines)

    def list_audit_events(self, limit: int = 100) -> list[dict[str, object]]:
        return [event.as_dict() for event in self._audit_events[-limit:]]

    def document_by_id(self, document_id: str) -> dict[str, object]:
        return self._get_document(document_id).as_dict()

    def _filter_documents(
        self,
        company_id: str | None,
        branch_id: str | None,
    ) -> list[BillingDocument]:
        company = (company_id or "").strip().upper()
        branch = (branch_id or "").strip().upper()
        rows = list(self._documents.values())
        if company:
            rows = [row for row in rows if row.company_id == company]
        if branch:
            rows = [row for row in rows if row.branch_id == branch]
        rows.sort(key=lambda item: item.created_at)
        return rows

    def _replace_document(self, document: BillingDocument, **changes: object) -> BillingDocument:
        updated = BillingDocument(
            document_id=document.document_id,
            document_type=document.document_type,
            sequence_number=document.sequence_number,
            company_id=document.company_id,
            branch_id=document.branch_id,
            customer_id=document.customer_id,
            seller_id=document.seller_id,
            route_group=document.route_group,
            route_id=document.route_id,
            zone=document.zone,
            customer_type=document.customer_type,
            currency=document.currency,
            exchange_rate=document.exchange_rate,
            subtotal=document.subtotal,
            total=document.total,
            installment_count=document.installment_count,
            installment_amount=document.installment_amount,
            status=str(changes.get("status", document.status)),
            ncf_type=document.ncf_type,
            encf_code=document.encf_code,
            dgii_status=str(changes.get("dgii_status", document.dgii_status)),
            print_count=int(changes.get("print_count", document.print_count)),
            email_sent=bool(changes.get("email_sent", document.email_sent)),
            lines=document.lines,
            created_at=document.created_at,
        )
        self._documents[updated.document_id] = updated
        if self._repository is not None:
            self._repository.upsert_document(
                {
                    **updated.as_dict(),
                    "lines_json": json.dumps(updated.lines, ensure_ascii=True),
                }
            )
        return updated

    def _get_document(self, document_id: str) -> BillingDocument:
        row = self._documents.get(document_id)
        if row is None:
            raise ValueError("document not found")
        return row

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
        for row in snapshot.get("documents", []):
            data = dict(row)
            lines_raw = str(data.get("lines_json", "[]"))
            try:
                lines = json.loads(lines_raw)
            except ValueError:
                lines = []
            doc = BillingDocument(
                document_id=str(data["document_id"]),
                document_type=str(data["document_type"]),
                sequence_number=int(data["sequence_number"]),
                company_id=str(data["company_id"]),
                branch_id=str(data["branch_id"]),
                customer_id=str(data["customer_id"]),
                seller_id=str(data["seller_id"]),
                route_group=str(data["route_group"]),
                route_id=str(data["route_id"]),
                zone=str(data["zone"]),
                customer_type=str(data["customer_type"]),
                currency=str(data["currency"]),
                exchange_rate=Decimal(str(data["exchange_rate"])),
                subtotal=Decimal(str(data["subtotal"])),
                total=Decimal(str(data["total"])),
                installment_count=int(data["installment_count"]),
                installment_amount=Decimal(str(data["installment_amount"])),
                status=str(data["status"]),
                ncf_type=str(data["ncf_type"]),
                encf_code=str(data["encf_code"]),
                dgii_status=str(data["dgii_status"]),
                print_count=int(data["print_count"]),
                email_sent=bool(data["email_sent"]),
                lines=lines,
                created_at=str(data["created_at"]),
            )
            self._documents[doc.document_id] = doc
            key = (doc.company_id, doc.document_type)
            self._doc_sequence[key] = max(self._doc_sequence.get(key, 0), doc.sequence_number)

        for row in snapshot.get("price_lists", []):
            data = dict(row)
            items_raw = str(data.get("items_json", "[]"))
            try:
                items = json.loads(items_raw)
            except ValueError:
                items = []
            price_list = PriceList(
                list_id=str(data["list_id"]),
                company_id=str(data["company_id"]),
                branch_id=str(data["branch_id"]),
                name=str(data["name"]),
                currency=str(data["currency"]),
                active=bool(data["active"]),
                items=items,
                created_at=str(data["created_at"]),
            )
            self._price_lists[price_list.list_id] = price_list

        for row in snapshot.get("carriers", []):
            data = dict(row)
            carrier = Carrier(
                carrier_id=str(data["carrier_id"]),
                company_id=str(data["company_id"]),
                branch_id=str(data["branch_id"]),
                name=str(data["name"]),
                vehicle_plate=str(data["vehicle_plate"]),
                vehicle_type=str(data["vehicle_type"]),
                active=bool(data["active"]),
                created_at=str(data["created_at"]),
            )
            self._carriers[carrier.carrier_id] = carrier

        for row in snapshot.get("loyalty", []):
            data = dict(row)
            self._loyalty_points[str(data["customer_id"])] = Decimal(str(data["points"]))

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

