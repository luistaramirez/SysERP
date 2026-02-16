from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal, ROUND_HALF_UP
import json
from uuid import uuid4

from syserp.ar.persistence import SQLiteAccountsReceivableRepository


@dataclass(slots=True, frozen=True)
class RouteAssignment:
    customer_id: str
    seller_id: str
    route_group: str
    route_id: str
    visit_day: str
    visit_order: int
    zone: str
    customer_type: str
    updated_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "customer_id": self.customer_id,
            "seller_id": self.seller_id,
            "route_group": self.route_group,
            "route_id": self.route_id,
            "visit_day": self.visit_day,
            "visit_order": self.visit_order,
            "zone": self.zone,
            "customer_type": self.customer_type,
            "updated_at": self.updated_at,
        }


@dataclass(slots=True, frozen=True)
class ReceivableDocument:
    document_id: str
    document_type: str
    sequence_number: int
    company_id: str
    branch_id: str
    customer_id: str
    seller_id: str
    route_id: str
    customer_type: str
    zone: str
    issue_date: str
    due_date: str
    amount: Decimal
    outstanding_amount: Decimal
    status: str
    fiscal_code: str
    notes: str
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
            "route_id": self.route_id,
            "customer_type": self.customer_type,
            "zone": self.zone,
            "issue_date": self.issue_date,
            "due_date": self.due_date,
            "amount": str(self.amount),
            "outstanding_amount": str(self.outstanding_amount),
            "status": self.status,
            "fiscal_code": self.fiscal_code,
            "notes": self.notes,
            "created_at": self.created_at,
        }


@dataclass(slots=True, frozen=True)
class PaymentReceipt:
    receipt_id: str
    customer_id: str
    company_id: str
    branch_id: str
    document_id: str
    amount: Decimal
    payment_method: str
    bank_deposit_id: str | None
    collector_id: str
    happened_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "receipt_id": self.receipt_id,
            "customer_id": self.customer_id,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "document_id": self.document_id,
            "amount": str(self.amount),
            "payment_method": self.payment_method,
            "bank_deposit_id": self.bank_deposit_id,
            "collector_id": self.collector_id,
            "happened_at": self.happened_at,
        }


@dataclass(slots=True, frozen=True)
class FutureCheck:
    check_id: str
    customer_id: str
    document_id: str
    amount: Decimal
    check_number: str
    due_on: str
    status: str
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "check_id": self.check_id,
            "customer_id": self.customer_id,
            "document_id": self.document_id,
            "amount": str(self.amount),
            "check_number": self.check_number,
            "due_on": self.due_on,
            "status": self.status,
            "created_at": self.created_at,
        }


@dataclass(slots=True, frozen=True)
class BouncedCheck:
    check_id: str
    document_id: str
    customer_id: str
    amount: Decimal
    reason: str
    happened_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "check_id": self.check_id,
            "document_id": self.document_id,
            "customer_id": self.customer_id,
            "amount": str(self.amount),
            "reason": self.reason,
            "happened_at": self.happened_at,
        }


@dataclass(slots=True, frozen=True)
class ScheduledBilling:
    schedule_id: str
    customer_id: str
    period: str
    amount: Decimal
    next_run_on: str
    active: bool
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "schedule_id": self.schedule_id,
            "customer_id": self.customer_id,
            "period": self.period,
            "amount": str(self.amount),
            "next_run_on": self.next_run_on,
            "active": self.active,
            "created_at": self.created_at,
        }


@dataclass(slots=True, frozen=True)
class AuditEvent:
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


class AccountsReceivableService:
    """Servicio base de cuentas por cobrar orientado a API."""

    def __init__(self, repository: SQLiteAccountsReceivableRepository | None = None) -> None:
        self._repository = repository
        self._documents: dict[str, ReceivableDocument] = {}
        self._route_assignments: dict[str, RouteAssignment] = {}
        self._future_checks: dict[str, FutureCheck] = {}
        self._scheduled_billing: dict[str, ScheduledBilling] = {}
        self._audit_events: list[AuditEvent] = []
        self._receipts: list[PaymentReceipt] = []
        self._bounced_checks: list[BouncedCheck] = []
        self._customer_credit: dict[str, Decimal] = {}
        self._doc_sequence: dict[tuple[str, str], int] = {}
        self._collector_documents: dict[str, set[str]] = {}
        if self._repository is not None:
            snapshot = self._repository.load_state()
            self._hydrate(snapshot)

    def assign_route(
        self,
        customer_id: str,
        seller_id: str,
        route_group: str,
        route_id: str,
        visit_day: str,
        visit_order: int,
        zone: str,
        customer_type: str,
    ) -> RouteAssignment:
        normalized_customer = customer_id.strip().upper()
        if not normalized_customer:
            raise ValueError("customer_id is required")
        if visit_order <= 0:
            raise ValueError("visit_order must be greater than zero")
        assignment = RouteAssignment(
            customer_id=normalized_customer,
            seller_id=seller_id.strip().upper(),
            route_group=route_group.strip().upper(),
            route_id=route_id.strip().upper(),
            visit_day=visit_day.strip().lower(),
            visit_order=visit_order,
            zone=zone.strip().upper(),
            customer_type=customer_type.strip().lower(),
            updated_at=self._now(),
        )
        self._route_assignments[normalized_customer] = assignment
        if self._repository is not None:
            self._repository.upsert_route_assignment(assignment.as_dict())
        self._push_audit(
            process="routing",
            action="route_assignment_upserted",
            context=assignment.as_dict(),
        )
        return assignment

    def create_document(
        self,
        document_type: str,
        company_id: str,
        branch_id: str,
        customer_id: str,
        issue_date: date,
        due_date: date,
        amount: Decimal,
        seller_id: str = "",
        route_id: str = "",
        customer_type: str = "general",
        zone: str = "",
        fiscal_code: str = "",
        notes: str = "",
    ) -> ReceivableDocument:
        normalized_type = document_type.strip().lower()
        if normalized_type not in {"invoice", "debit_note", "credit_note"}:
            raise ValueError("document_type must be invoice, debit_note or credit_note")
        if due_date < issue_date:
            raise ValueError("due_date must be greater than or equal to issue_date")
        amount_q = self._quantize(amount)
        if amount_q <= 0:
            raise ValueError("amount must be greater than zero")
        company = company_id.strip().upper()
        branch = branch_id.strip().upper()
        if not company or not branch:
            raise ValueError("company_id and branch_id are required")
        customer = customer_id.strip().upper()
        if not customer:
            raise ValueError("customer_id is required")
        sequence_key = (company, normalized_type)
        sequence = self._doc_sequence.get(sequence_key, 0) + 1
        self._doc_sequence[sequence_key] = sequence
        status = "open"
        outstanding = amount_q
        if normalized_type == "credit_note":
            status = "applied"
            self._customer_credit[customer] = self._quantize(
                self._customer_credit.get(customer, Decimal("0.00")) + amount_q
            )
            outstanding = Decimal("0.00")
        document = ReceivableDocument(
            document_id=str(uuid4()),
            document_type=normalized_type,
            sequence_number=sequence,
            company_id=company,
            branch_id=branch,
            customer_id=customer,
            seller_id=seller_id.strip().upper(),
            route_id=route_id.strip().upper(),
            customer_type=customer_type.strip().lower(),
            zone=zone.strip().upper(),
            issue_date=issue_date.isoformat(),
            due_date=due_date.isoformat(),
            amount=amount_q,
            outstanding_amount=outstanding,
            status=status,
            fiscal_code=fiscal_code.strip().upper(),
            notes=notes.strip(),
            created_at=self._now(),
        )
        self._documents[document.document_id] = document
        if self._repository is not None:
            self._repository.upsert_document(document.as_dict())
            if normalized_type == "credit_note":
                self._repository.upsert_customer_credit(
                    customer, self._customer_credit.get(customer, Decimal("0.00"))
                )
        self._push_audit(
            process="documents",
            action="document_created",
            context=document.as_dict(),
        )
        return document

    def apply_payment(
        self,
        document_id: str,
        amount: Decimal,
        payment_method: str,
        collector_id: str,
        bank_deposit: bool = False,
    ) -> tuple[PaymentReceipt, ReceivableDocument, Decimal]:
        document = self._get_document(document_id)
        amount_q = self._quantize(amount)
        if amount_q <= 0:
            raise ValueError("amount must be greater than zero")
        if document.status in {"closed", "cancelled"}:
            raise ValueError("document is not open for payments")
        new_outstanding = self._quantize(document.outstanding_amount - amount_q)
        over_payment = Decimal("0.00")
        if new_outstanding < 0:
            over_payment = self._quantize(-new_outstanding)
            new_outstanding = Decimal("0.00")
            customer_credit = self._customer_credit.get(document.customer_id, Decimal("0.00"))
            self._customer_credit[document.customer_id] = self._quantize(
                customer_credit + over_payment
            )
            if self._repository is not None:
                self._repository.upsert_customer_credit(
                    document.customer_id, self._customer_credit[document.customer_id]
                )

        next_status = "closed" if new_outstanding == 0 else "partial"
        updated = self._replace_document(
            document=document,
            outstanding_amount=new_outstanding,
            status=next_status,
        )
        deposit_id = str(uuid4()) if bank_deposit else None
        receipt = PaymentReceipt(
            receipt_id=str(uuid4()),
            customer_id=document.customer_id,
            company_id=document.company_id,
            branch_id=document.branch_id,
            document_id=document.document_id,
            amount=amount_q,
            payment_method=payment_method.strip().lower(),
            bank_deposit_id=deposit_id,
            collector_id=collector_id.strip().upper(),
            happened_at=self._now(),
        )
        self._receipts.append(receipt)
        if receipt.collector_id:
            assigned = self._collector_documents.get(receipt.collector_id, set())
            assigned.add(document.document_id)
            self._collector_documents[receipt.collector_id] = assigned
        if self._repository is not None:
            self._repository.upsert_document(updated.as_dict())
            self._repository.add_receipt(receipt.as_dict())
            if receipt.collector_id:
                self._repository.upsert_collector_document(
                    collector_id=receipt.collector_id,
                    document_id=document.document_id,
                )
        self._push_audit(
            process="payments",
            action="payment_applied",
            context={
                "receipt": receipt.as_dict(),
                "document_status": updated.status,
                "document_outstanding_amount": str(updated.outstanding_amount),
                "over_payment_credit": str(over_payment),
            },
        )
        return receipt, updated, over_payment

    def apply_customer_credit(self, customer_id: str, document_id: str, amount: Decimal) -> dict[str, str]:
        customer = customer_id.strip().upper()
        available = self._customer_credit.get(customer, Decimal("0.00"))
        amount_q = self._quantize(amount)
        if amount_q <= 0:
            raise ValueError("amount must be greater than zero")
        if available < amount_q:
            raise ValueError("insufficient customer credit")
        document = self._get_document(document_id)
        if document.customer_id != customer:
            raise ValueError("document does not belong to customer")
        if document.status in {"closed", "cancelled"}:
            raise ValueError("document is not open for credits")
        outstanding = self._quantize(document.outstanding_amount - amount_q)
        applied = amount_q
        if outstanding < 0:
            applied = document.outstanding_amount
            outstanding = Decimal("0.00")
        next_status = "closed" if outstanding == 0 else "partial"
        updated = self._replace_document(
            document=document,
            outstanding_amount=outstanding,
            status=next_status,
        )
        self._customer_credit[customer] = self._quantize(available - applied)
        if self._repository is not None:
            self._repository.upsert_document(updated.as_dict())
            self._repository.upsert_customer_credit(customer, self._customer_credit[customer])
        result = {
            "customer_id": customer,
            "document_id": updated.document_id,
            "applied_amount": str(applied),
            "remaining_document_amount": str(updated.outstanding_amount),
            "remaining_customer_credit": str(self._customer_credit[customer]),
            "document_status": updated.status,
        }
        self._push_audit(process="credits", action="credit_applied", context=result)
        return result

    def register_future_check(
        self,
        customer_id: str,
        document_id: str,
        amount: Decimal,
        check_number: str,
        due_on: date,
    ) -> FutureCheck:
        document = self._get_document(document_id)
        customer = customer_id.strip().upper()
        if document.customer_id != customer:
            raise ValueError("document does not belong to customer")
        amount_q = self._quantize(amount)
        if amount_q <= 0:
            raise ValueError("amount must be greater than zero")
        document_issue_date = date.fromisoformat(document.issue_date)
        if due_on < document_issue_date:
            raise ValueError("due_on must be greater than or equal to document issue_date")
        check = FutureCheck(
            check_id=str(uuid4()),
            customer_id=customer,
            document_id=document_id,
            amount=amount_q,
            check_number=check_number.strip().upper(),
            due_on=due_on.isoformat(),
            status="scheduled",
            created_at=self._now(),
        )
        self._future_checks[check.check_id] = check
        if self._repository is not None:
            self._repository.upsert_future_check(check.as_dict())
        self._push_audit(process="checks", action="future_check_registered", context=check.as_dict())
        return check

    def apply_due_future_checks(self, as_of: date) -> list[dict[str, object]]:
        applied: list[dict[str, object]] = []
        for check_id, check in list(self._future_checks.items()):
            if check.status != "scheduled":
                continue
            if date.fromisoformat(check.due_on) > as_of:
                continue
            receipt, document, over_payment = self.apply_payment(
                document_id=check.document_id,
                amount=check.amount,
                payment_method="future_check",
                collector_id="SYSTEM",
                bank_deposit=True,
            )
            updated_check = FutureCheck(
                check_id=check.check_id,
                customer_id=check.customer_id,
                document_id=check.document_id,
                amount=check.amount,
                check_number=check.check_number,
                due_on=check.due_on,
                status="applied",
                created_at=check.created_at,
            )
            self._future_checks[check_id] = updated_check
            if self._repository is not None:
                self._repository.upsert_future_check(updated_check.as_dict())
            applied.append(
                {
                    "check": updated_check.as_dict(),
                    "receipt": receipt.as_dict(),
                    "document": document.as_dict(),
                    "over_payment_credit": str(over_payment),
                }
            )
        return applied

    def register_bounced_check(self, check_id: str, reason: str) -> BouncedCheck:
        check = self._future_checks.get(check_id)
        if check is None:
            raise ValueError("future check not found")
        if check.status != "applied":
            raise ValueError("only applied checks can be bounced")
        document = self._get_document(check.document_id)
        reopened_outstanding = self._quantize(document.outstanding_amount + check.amount)
        reopened = self._replace_document(
            document=document,
            outstanding_amount=reopened_outstanding,
            status="open",
        )
        bounced = BouncedCheck(
            check_id=check_id,
            document_id=check.document_id,
            customer_id=check.customer_id,
            amount=check.amount,
            reason=reason.strip(),
            happened_at=self._now(),
        )
        self._bounced_checks.append(bounced)
        self._future_checks[check_id] = FutureCheck(
            check_id=check.check_id,
            customer_id=check.customer_id,
            document_id=check.document_id,
            amount=check.amount,
            check_number=check.check_number,
            due_on=check.due_on,
            status="bounced",
            created_at=check.created_at,
        )
        if self._repository is not None:
            self._repository.upsert_document(reopened.as_dict())
            self._repository.add_bounced_check(bounced.as_dict())
            self._repository.upsert_future_check(self._future_checks[check_id].as_dict())
        self._push_audit(
            process="checks",
            action="check_bounced",
            context={
                "bounced_check": bounced.as_dict(),
                "document_id": reopened.document_id,
                "document_outstanding_amount": str(reopened.outstanding_amount),
            },
        )
        return bounced

    def schedule_billing(self, customer_id: str, period: str, amount: Decimal, next_run_on: date) -> ScheduledBilling:
        normalized_period = period.strip().lower()
        if normalized_period not in {"biweekly", "monthly", "annual"}:
            raise ValueError("period must be biweekly, monthly or annual")
        amount_q = self._quantize(amount)
        if amount_q <= 0:
            raise ValueError("amount must be greater than zero")
        schedule = ScheduledBilling(
            schedule_id=str(uuid4()),
            customer_id=customer_id.strip().upper(),
            period=normalized_period,
            amount=amount_q,
            next_run_on=next_run_on.isoformat(),
            active=True,
            created_at=self._now(),
        )
        self._scheduled_billing[schedule.schedule_id] = schedule
        if self._repository is not None:
            self._repository.upsert_scheduled_billing(schedule.as_dict())
        self._push_audit(
            process="billing_schedule",
            action="billing_schedule_created",
            context=schedule.as_dict(),
        )
        return schedule

    def get_collection_documents(self) -> list[dict[str, object]]:
        docs = [doc for doc in self._documents.values() if doc.outstanding_amount > 0]
        docs.sort(key=lambda item: item.due_date)
        return [doc.as_dict() for doc in docs]

    def aging_analysis(self, as_of: date) -> list[dict[str, str]]:
        grouped: dict[str, dict[str, Decimal]] = {}
        for doc in self._documents.values():
            if doc.outstanding_amount <= 0:
                continue
            customer_bucket = grouped.setdefault(
                doc.customer_id,
                {
                    "current": Decimal("0.00"),
                    "days_1_30": Decimal("0.00"),
                    "days_31_60": Decimal("0.00"),
                    "days_61_90": Decimal("0.00"),
                    "days_91_plus": Decimal("0.00"),
                    "total": Decimal("0.00"),
                },
            )
            days_overdue = (as_of - date.fromisoformat(doc.due_date)).days
            if days_overdue <= 0:
                bucket_name = "current"
            elif days_overdue <= 30:
                bucket_name = "days_1_30"
            elif days_overdue <= 60:
                bucket_name = "days_31_60"
            elif days_overdue <= 90:
                bucket_name = "days_61_90"
            else:
                bucket_name = "days_91_plus"
            customer_bucket[bucket_name] = self._quantize(
                customer_bucket[bucket_name] + doc.outstanding_amount
            )
            customer_bucket["total"] = self._quantize(customer_bucket["total"] + doc.outstanding_amount)
        rows: list[dict[str, str]] = []
        for customer_id, values in grouped.items():
            rows.append(
                {
                    "customer_id": customer_id,
                    "current": str(values["current"]),
                    "days_1_30": str(values["days_1_30"]),
                    "days_31_60": str(values["days_31_60"]),
                    "days_61_90": str(values["days_61_90"]),
                    "days_91_plus": str(values["days_91_plus"]),
                    "total": str(values["total"]),
                }
            )
        return sorted(rows, key=lambda row: row["customer_id"])

    def calculate_commissions(
        self,
        method: str,
        rate: Decimal,
        seller_id: str | None = None,
        collector_id: str | None = None,
    ) -> dict[str, str]:
        normalized_method = method.strip().lower()
        rate_q = self._quantize(rate)
        if rate_q < 0:
            raise ValueError("rate must be greater than or equal to zero")
        candidate_receipts = list(self._receipts)
        if seller_id:
            seller = seller_id.strip().upper()
            docs_for_seller = {
                doc.document_id for doc in self._documents.values() if doc.seller_id == seller
            }
            candidate_receipts = [
                receipt for receipt in candidate_receipts if receipt.document_id in docs_for_seller
            ]
        if collector_id:
            collector = collector_id.strip().upper()
            candidate_receipts = [
                receipt for receipt in candidate_receipts if receipt.collector_id == collector
            ]
        collected_total = self._quantize(
            sum((receipt.amount for receipt in candidate_receipts), Decimal("0.00"))
        )
        if normalized_method == "collected_amount":
            commission = self._quantize(collected_total * rate_q)
        elif normalized_method == "fixed_per_receipt":
            commission = self._quantize(rate_q * Decimal(str(len(candidate_receipts))))
        elif normalized_method == "mixed":
            variable = self._quantize(collected_total * rate_q)
            commission = self._quantize(variable + Decimal(str(len(candidate_receipts))))
        else:
            raise ValueError("method must be collected_amount, fixed_per_receipt or mixed")
        result = {
            "method": normalized_method,
            "rate": str(rate_q),
            "receipt_count": str(len(candidate_receipts)),
            "collected_total": str(collected_total),
            "commission_amount": str(commission),
        }
        self._push_audit(process="commissions", action="commission_calculated", context=result)
        return result

    def sync_customer_master(self, customer_id: str, company_ids: list[str]) -> dict[str, object]:
        customer = customer_id.strip().upper()
        target_companies = sorted({value.strip().upper() for value in company_ids if value.strip()})
        if not customer:
            raise ValueError("customer_id is required")
        if not target_companies:
            raise ValueError("company_ids must contain at least one value")
        result = {
            "customer_id": customer,
            "companies": target_companies,
            "synced_at": self._now(),
            "status": "ok",
        }
        self._push_audit(process="master_sync", action="customer_master_synced", context=result)
        return result

    def list_audit_events(self, limit: int = 100) -> list[dict[str, object]]:
        return [event.as_dict() for event in self._audit_events[-limit:]]

    def customer_credit_balance(self, customer_id: str) -> str:
        customer = customer_id.strip().upper()
        return str(self._quantize(self._customer_credit.get(customer, Decimal("0.00"))))

    def document_by_id(self, document_id: str) -> dict[str, object]:
        return self._get_document(document_id).as_dict()

    def list_collector_document_control(self, collector_id: str) -> list[str]:
        collector = collector_id.strip().upper()
        return sorted(self._collector_documents.get(collector, set()))

    def _replace_document(
        self,
        document: ReceivableDocument,
        outstanding_amount: Decimal,
        status: str,
    ) -> ReceivableDocument:
        updated = ReceivableDocument(
            document_id=document.document_id,
            document_type=document.document_type,
            sequence_number=document.sequence_number,
            company_id=document.company_id,
            branch_id=document.branch_id,
            customer_id=document.customer_id,
            seller_id=document.seller_id,
            route_id=document.route_id,
            customer_type=document.customer_type,
            zone=document.zone,
            issue_date=document.issue_date,
            due_date=document.due_date,
            amount=document.amount,
            outstanding_amount=outstanding_amount,
            status=status,
            fiscal_code=document.fiscal_code,
            notes=document.notes,
            created_at=document.created_at,
        )
        self._documents[document.document_id] = updated
        return updated

    def _get_document(self, document_id: str) -> ReceivableDocument:
        document = self._documents.get(document_id)
        if document is None:
            raise ValueError("document not found")
        return document

    def _push_audit(self, process: str, action: str, context: dict[str, object]) -> None:
        event = AuditEvent(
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

    def _quantize(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _now(self) -> str:
        return datetime.now(UTC).isoformat()

    def _hydrate(self, snapshot: dict[str, object]) -> None:
        for row in snapshot.get("routes", []):
            route_row = dict(row)
            assignment = RouteAssignment(
                customer_id=str(route_row["customer_id"]),
                seller_id=str(route_row["seller_id"]),
                route_group=str(route_row["route_group"]),
                route_id=str(route_row["route_id"]),
                visit_day=str(route_row["visit_day"]),
                visit_order=int(route_row["visit_order"]),
                zone=str(route_row["zone"]),
                customer_type=str(route_row["customer_type"]),
                updated_at=str(route_row["updated_at"]),
            )
            self._route_assignments[assignment.customer_id] = assignment

        for row in snapshot.get("documents", []):
            doc_row = dict(row)
            document = ReceivableDocument(
                document_id=str(doc_row["document_id"]),
                document_type=str(doc_row["document_type"]),
                sequence_number=int(doc_row["sequence_number"]),
                company_id=str(doc_row["company_id"]),
                branch_id=str(doc_row["branch_id"]),
                customer_id=str(doc_row["customer_id"]),
                seller_id=str(doc_row["seller_id"]),
                route_id=str(doc_row["route_id"]),
                customer_type=str(doc_row["customer_type"]),
                zone=str(doc_row["zone"]),
                issue_date=str(doc_row["issue_date"]),
                due_date=str(doc_row["due_date"]),
                amount=Decimal(str(doc_row["amount"])),
                outstanding_amount=Decimal(str(doc_row["outstanding_amount"])),
                status=str(doc_row["status"]),
                fiscal_code=str(doc_row["fiscal_code"]),
                notes=str(doc_row["notes"]),
                created_at=str(doc_row["created_at"]),
            )
            self._documents[document.document_id] = document
            sequence_key = (document.company_id, document.document_type)
            current_sequence = self._doc_sequence.get(sequence_key, 0)
            self._doc_sequence[sequence_key] = max(current_sequence, document.sequence_number)

        for row in snapshot.get("receipts", []):
            receipt_row = dict(row)
            receipt = PaymentReceipt(
                receipt_id=str(receipt_row["receipt_id"]),
                customer_id=str(receipt_row["customer_id"]),
                company_id=str(receipt_row["company_id"]),
                branch_id=str(receipt_row["branch_id"]),
                document_id=str(receipt_row["document_id"]),
                amount=Decimal(str(receipt_row["amount"])),
                payment_method=str(receipt_row["payment_method"]),
                bank_deposit_id=(
                    str(receipt_row["bank_deposit_id"])
                    if receipt_row["bank_deposit_id"] is not None
                    else None
                ),
                collector_id=str(receipt_row["collector_id"]),
                happened_at=str(receipt_row["happened_at"]),
            )
            self._receipts.append(receipt)

        for row in snapshot.get("future_checks", []):
            check_row = dict(row)
            check = FutureCheck(
                check_id=str(check_row["check_id"]),
                customer_id=str(check_row["customer_id"]),
                document_id=str(check_row["document_id"]),
                amount=Decimal(str(check_row["amount"])),
                check_number=str(check_row["check_number"]),
                due_on=str(check_row["due_on"]),
                status=str(check_row["status"]),
                created_at=str(check_row["created_at"]),
            )
            self._future_checks[check.check_id] = check

        for row in snapshot.get("bounced_checks", []):
            bounced_row = dict(row)
            bounced = BouncedCheck(
                check_id=str(bounced_row["check_id"]),
                document_id=str(bounced_row["document_id"]),
                customer_id=str(bounced_row["customer_id"]),
                amount=Decimal(str(bounced_row["amount"])),
                reason=str(bounced_row["reason"]),
                happened_at=str(bounced_row["happened_at"]),
            )
            self._bounced_checks.append(bounced)

        for row in snapshot.get("schedules", []):
            schedule_row = dict(row)
            schedule = ScheduledBilling(
                schedule_id=str(schedule_row["schedule_id"]),
                customer_id=str(schedule_row["customer_id"]),
                period=str(schedule_row["period"]),
                amount=Decimal(str(schedule_row["amount"])),
                next_run_on=str(schedule_row["next_run_on"]),
                active=bool(schedule_row["active"]),
                created_at=str(schedule_row["created_at"]),
            )
            self._scheduled_billing[schedule.schedule_id] = schedule

        for row in snapshot.get("credits", []):
            credit_row = dict(row)
            self._customer_credit[str(credit_row["customer_id"])] = Decimal(str(credit_row["amount"]))

        for row in snapshot.get("collector_rows", []):
            collector_row = dict(row)
            collector_id = str(collector_row["collector_id"])
            document_id = str(collector_row["document_id"])
            docs = self._collector_documents.get(collector_id, set())
            docs.add(document_id)
            self._collector_documents[collector_id] = docs

        for row in snapshot.get("audits", []):
            audit_row = dict(row)
            raw_context = str(audit_row["context_json"])
            try:
                context = json.loads(raw_context)
            except ValueError:
                context = {"raw": raw_context}
            event = AuditEvent(
                event_id=str(audit_row["event_id"]),
                process=str(audit_row["process"]),
                action=str(audit_row["action"]),
                context=context,
                happened_at=str(audit_row["happened_at"]),
            )
            self._audit_events.append(event)
