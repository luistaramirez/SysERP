from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
import json
from uuid import uuid4

from syserp.core import ModuleAuditRecord
from syserp.ap.persistence import ApRepository


@dataclass(slots=True, frozen=True)
class Supplier:
    supplier_id: str
    company_id: str
    branch_id: str
    name: str
    accounting_type: str
    currency: str
    informal: bool
    ncf_prefix: str
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "supplier_id": self.supplier_id,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "name": self.name,
            "accounting_type": self.accounting_type,
            "currency": self.currency,
            "informal": self.informal,
            "ncf_prefix": self.ncf_prefix,
            "created_at": self.created_at,
        }


@dataclass(slots=True, frozen=True)
class PayableDocument:
    document_id: str
    supplier_id: str
    company_id: str
    branch_id: str
    document_type: str
    sequence_number: int
    currency: str
    amount: Decimal
    balance: Decimal
    credit_applied: Decimal
    small_adjusted: Decimal
    status: str
    encf_code: str
    dgii_status: str
    payment_locked: bool
    reversed: bool
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "document_id": self.document_id,
            "supplier_id": self.supplier_id,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "document_type": self.document_type,
            "sequence_number": self.sequence_number,
            "currency": self.currency,
            "amount": str(self.amount),
            "balance": str(self.balance),
            "credit_applied": str(self.credit_applied),
            "small_adjusted": str(self.small_adjusted),
            "status": self.status,
            "encf_code": self.encf_code,
            "dgii_status": self.dgii_status,
            "payment_locked": self.payment_locked,
            "reversed": self.reversed,
            "created_at": self.created_at,
        }


@dataclass(slots=True, frozen=True)
class PaymentRequest:
    request_id: str
    document_id: str
    bank_request_id: str
    amount: Decimal
    currency: str
    status: str
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "request_id": self.request_id,
            "document_id": self.document_id,
            "bank_request_id": self.bank_request_id,
            "amount": str(self.amount),
            "currency": self.currency,
            "status": self.status,
            "created_at": self.created_at,
        }


@dataclass(slots=True, frozen=True)
class SupportFile:
    support_id: str
    company_id: str
    branch_id: str
    document_id: str
    file_name: str
    file_kind: str
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return {
            "support_id": self.support_id,
            "company_id": self.company_id,
            "branch_id": self.branch_id,
            "document_id": self.document_id,
            "file_name": self.file_name,
            "file_kind": self.file_kind,
            "created_at": self.created_at,
        }


class AccountsPayableService:
    """Servicio principal de Cuentas por Pagar."""

    def __init__(self, repository: ApRepository | None = None) -> None:
        self._repository = repository
        self._suppliers: dict[str, Supplier] = {}
        self._documents: dict[str, PayableDocument] = {}
        self._payment_requests: list[PaymentRequest] = []
        self._support_files: list[SupportFile] = []
        self._audit_events: list[ModuleAuditRecord] = []
        self._document_sequence: dict[tuple[str, str], int] = {}
        if self._repository is not None:
            self._hydrate(self._repository.load_state())

    def create_supplier(
        self,
        company_id: str,
        branch_id: str,
        name: str,
        accounting_type: str,
        currency: str,
        informal: bool = False,
        ncf_prefix: str = "B11",
    ) -> Supplier:
        company = company_id.strip().upper()
        branch = branch_id.strip().upper()
        supplier = Supplier(
            supplier_id=str(uuid4()),
            company_id=company,
            branch_id=branch,
            name=name.strip(),
            accounting_type=accounting_type.strip().lower() or "general",
            currency=currency.strip().upper() or "DOP",
            informal=bool(informal),
            ncf_prefix=(ncf_prefix.strip().upper() or "B11") if informal else "",
            created_at=self._now(),
        )
        self._suppliers[supplier.supplier_id] = supplier
        if self._repository is not None:
            self._repository.upsert_supplier(supplier.as_dict())
        self._push_audit("suppliers", "supplier_created", supplier.as_dict())
        return supplier

    def create_document(
        self,
        supplier_id: str,
        company_id: str,
        branch_id: str,
        document_type: str,
        amount: Decimal,
        currency: str = "DOP",
        encf_code: str = "",
    ) -> PayableDocument:
        supplier = self._suppliers.get(supplier_id)
        if supplier is None:
            raise ValueError("supplier not found")
        doc_type = document_type.strip().lower()
        if doc_type not in {"invoice", "debit_note", "credit_note"}:
            raise ValueError("unsupported document_type")
        amount_q = self._quantize(amount)
        if amount_q <= 0:
            raise ValueError("amount must be greater than zero")

        company = company_id.strip().upper()
        branch = branch_id.strip().upper()
        key = (company, doc_type)
        sequence = self._document_sequence.get(key, 0) + 1
        self._document_sequence[key] = sequence

        document = PayableDocument(
            document_id=str(uuid4()),
            supplier_id=supplier_id,
            company_id=company,
            branch_id=branch,
            document_type=doc_type,
            sequence_number=sequence,
            currency=currency.strip().upper() or supplier.currency,
            amount=amount_q,
            balance=amount_q,
            credit_applied=Decimal("0.00"),
            small_adjusted=Decimal("0.00"),
            status="active",
            encf_code=encf_code.strip().upper(),
            dgii_status="pending",
            payment_locked=False,
            reversed=False,
            created_at=self._now(),
        )
        self._documents[document.document_id] = document
        if self._repository is not None:
            self._repository.upsert_document(document.as_dict())
        self._push_audit(
            "documents",
            "document_created",
            {
                **document.as_dict(),
                "fixed_assets_interface": True,
                "banks_interface": True,
                "accounting_interface": True,
            },
        )
        return document

    def apply_payment(
        self,
        document_id: str,
        amount: Decimal,
        generate_bank_request: bool = True,
    ) -> dict[str, object]:
        document = self._get_document(document_id)
        if document.payment_locked:
            raise ValueError("document payment is locked")
        if document.reversed:
            raise ValueError("document is reversed")
        amount_q = self._quantize(amount)
        if amount_q <= 0:
            raise ValueError("amount must be greater than zero")

        new_balance = self._quantize(document.balance - amount_q)
        credit_generated = Decimal("0.00")
        if new_balance < 0:
            credit_generated = self._quantize(-new_balance)
            new_balance = Decimal("0.00")

        status = "paid" if new_balance == 0 else document.status
        updated = self._replace_document(document, balance=new_balance, status=status)

        bank_request_id = ""
        payment_request: PaymentRequest | None = None
        if generate_bank_request:
            bank_request_id = f"BNK-{uuid4()}"
            payment_request = PaymentRequest(
                request_id=str(uuid4()),
                document_id=document_id,
                bank_request_id=bank_request_id,
                amount=amount_q,
                currency=document.currency,
                status="requested",
                created_at=self._now(),
            )
            self._payment_requests.append(payment_request)
            if self._repository is not None:
                self._repository.add_payment_request(payment_request.as_dict())

        response = {
            "document": updated.as_dict(),
            "applied_amount": str(amount_q),
            "credit_generated": str(credit_generated),
            "bank_request_id": bank_request_id,
            "payment_request": payment_request.as_dict() if payment_request else None,
        }
        self._push_audit("payments", "payment_applied", response)
        return response

    def apply_credit(
        self,
        source_document_id: str,
        target_document_id: str,
        amount: Decimal,
    ) -> dict[str, object]:
        source = self._get_document(source_document_id)
        target = self._get_document(target_document_id)
        amount_q = self._quantize(amount)
        if amount_q <= 0:
            raise ValueError("amount must be greater than zero")
        if source.balance < amount_q:
            raise ValueError("insufficient source balance")
        if target.balance <= 0:
            raise ValueError("target balance is already settled")

        applicable = amount_q if amount_q <= target.balance else target.balance
        source_updated = self._replace_document(
            source,
            balance=self._quantize(source.balance - applicable),
            credit_applied=self._quantize(source.credit_applied + applicable),
            status="paid" if self._quantize(source.balance - applicable) == 0 else source.status,
        )
        target_new_balance = self._quantize(target.balance - applicable)
        target_updated = self._replace_document(
            target,
            balance=target_new_balance,
            credit_applied=self._quantize(target.credit_applied + applicable),
            status="paid" if target_new_balance == 0 else target.status,
        )
        result = {
            "source_document": source_updated.as_dict(),
            "target_document": target_updated.as_dict(),
            "applied_credit": str(applicable),
        }
        self._push_audit("credits", "credit_applied", result)
        return result

    def adjust_minor_balance(self, document_id: str, max_adjustment: Decimal = Decimal("1.00")) -> PayableDocument:
        document = self._get_document(document_id)
        threshold = self._quantize(max_adjustment)
        if threshold <= 0:
            raise ValueError("max_adjustment must be greater than zero")
        if document.balance > threshold:
            raise ValueError("document balance is greater than allowed adjustment")
        adjusted = self._replace_document(
            document,
            small_adjusted=self._quantize(document.small_adjusted + document.balance),
            balance=Decimal("0.00"),
            status="paid",
        )
        self._push_audit("adjustments", "minor_balance_adjusted", adjusted.as_dict())
        return adjusted

    def set_payment_lock(self, document_id: str, locked: bool, reason: str = "") -> PayableDocument:
        document = self._get_document(document_id)
        updated = self._replace_document(document, payment_locked=bool(locked))
        self._push_audit(
            "payments",
            "payment_locked" if locked else "payment_unlocked",
            {"reason": reason.strip(), **updated.as_dict()},
        )
        return updated

    def reverse_document(self, document_id: str, reason: str = "") -> PayableDocument:
        document = self._get_document(document_id)
        updated = self._replace_document(
            document,
            status="reversed",
            reversed=True,
            payment_locked=True,
            balance=Decimal("0.00"),
        )
        self._push_audit("documents", "document_reversed", {"reason": reason.strip(), **updated.as_dict()})
        return updated

    def register_support_file(
        self,
        company_id: str,
        branch_id: str,
        document_id: str,
        file_name: str,
        file_kind: str = "daily_support",
    ) -> SupportFile:
        _ = self._get_document(document_id)
        support = SupportFile(
            support_id=str(uuid4()),
            company_id=company_id.strip().upper(),
            branch_id=branch_id.strip().upper(),
            document_id=document_id,
            file_name=file_name.strip(),
            file_kind=file_kind.strip().lower() or "daily_support",
            created_at=self._now(),
        )
        self._support_files.append(support)
        if self._repository is not None:
            self._repository.add_support_file(support.as_dict())
        self._push_audit("supports", "support_uploaded", support.as_dict())
        return support

    def send_purchase_encf(self, document_id: str, encf_code: str) -> PayableDocument:
        document = self._get_document(document_id)
        updated = self._replace_document(
            document,
            encf_code=encf_code.strip().upper(),
            dgii_status="sent",
        )
        self._push_audit("dgii", "purchase_e41_sent", updated.as_dict())
        return updated

    def approve_encf(self, document_id: str, approval_code: str) -> dict[str, object]:
        document = self._get_document(document_id)
        updated = self._replace_document(document, dgii_status="approved")
        result = {
            "document": updated.as_dict(),
            "approval_code": approval_code.strip().upper(),
            "status": "approved",
        }
        self._push_audit("dgii", "commercial_approval_sent", result)
        return result

    def report_documents(
        self,
        company_id: str | None = None,
        branch_id: str | None = None,
        currency: str = "DOP",
        usd_rate: Decimal = Decimal("58"),
    ) -> list[dict[str, object]]:
        rows = self._filter_documents(company_id=company_id, branch_id=branch_id)
        report_currency = currency.strip().upper() or "DOP"
        rate = self._quantize(usd_rate)
        if rate <= 0:
            raise ValueError("usd_rate must be greater than zero")
        result: list[dict[str, object]] = []
        for document in rows:
            amount = document.amount
            balance = document.balance
            if report_currency == "USD" and document.currency == "DOP":
                amount = self._quantize(amount / rate)
                balance = self._quantize(balance / rate)
            if report_currency == "DOP" and document.currency == "USD":
                amount = self._quantize(amount * rate)
                balance = self._quantize(balance * rate)
            result.append(
                {
                    "document_id": document.document_id,
                    "supplier_id": document.supplier_id,
                    "document_type": document.document_type,
                    "status": document.status,
                    "currency": report_currency,
                    "amount": str(amount),
                    "balance": str(balance),
                    "encf_code": document.encf_code,
                    "dgii_status": document.dgii_status,
                    "payment_locked": document.payment_locked,
                    "created_at": document.created_at,
                }
            )
        return result

    def aging_rows(
        self,
        company_id: str | None = None,
        branch_id: str | None = None,
    ) -> list[dict[str, object]]:
        rows = self._filter_documents(company_id=company_id, branch_id=branch_id)
        today = datetime.now(UTC)
        result: list[dict[str, object]] = []
        for document in rows:
            created = datetime.fromisoformat(document.created_at)
            age_days = (today - created).days
            if age_days <= 30:
                bucket = "0-30"
            elif age_days <= 60:
                bucket = "31-60"
            elif age_days <= 90:
                bucket = "61-90"
            else:
                bucket = "91+"
            result.append(
                {
                    "document_id": document.document_id,
                    "supplier_id": document.supplier_id,
                    "age_days": age_days,
                    "bucket": bucket,
                    "currency": document.currency,
                    "balance": str(document.balance),
                    "status": document.status,
                }
            )
        return result

    def dgii_606_rows(self, company_id: str | None = None, branch_id: str | None = None) -> list[dict[str, object]]:
        rows = self._filter_documents(company_id=company_id, branch_id=branch_id)
        return [
            {
                "encf_code": doc.encf_code,
                "supplier_id": doc.supplier_id,
                "document_type": doc.document_type,
                "amount": str(doc.amount),
                "status": doc.status,
                "dgii_status": doc.dgii_status,
                "created_at": doc.created_at,
            }
            for doc in rows
            if doc.encf_code
        ]

    def dgii_txt(self, rows: list[dict[str, object]]) -> str:
        if not rows:
            return ""
        headers = list(rows[0].keys())
        lines = ["|".join(headers)]
        for row in rows:
            lines.append("|".join(str(row.get(header, "")) for header in headers))
        return "\n".join(lines)

    def withholding_certificate(self, document_id: str, retention_rate: Decimal = Decimal("0.10")) -> dict[str, str]:
        document = self._get_document(document_id)
        rate = self._quantize(retention_rate)
        if rate <= 0 or rate >= 1:
            raise ValueError("retention_rate must be greater than 0 and lower than 1")
        retained = self._quantize(document.amount * rate)
        payable_net = self._quantize(document.amount - retained)
        result = {
            "document_id": document.document_id,
            "supplier_id": document.supplier_id,
            "gross_amount": str(document.amount),
            "retention_rate": str(rate),
            "retained_amount": str(retained),
            "net_amount": str(payable_net),
            "currency": document.currency,
            "issued_at": self._now(),
        }
        self._push_audit("reports", "withholding_certificate_printed", result)
        return result

    def list_audit_events(self, limit: int = 100) -> list[dict[str, object]]:
        return [item.as_dict() for item in self._audit_events[-limit:]]

    def document_by_id(self, document_id: str) -> dict[str, object]:
        return self._get_document(document_id).as_dict()

    def _replace_document(self, document: PayableDocument, **changes: object) -> PayableDocument:
        updated = PayableDocument(
            document_id=document.document_id,
            supplier_id=document.supplier_id,
            company_id=document.company_id,
            branch_id=document.branch_id,
            document_type=document.document_type,
            sequence_number=document.sequence_number,
            currency=document.currency,
            amount=document.amount,
            balance=self._quantize(Decimal(str(changes.get("balance", document.balance)))),
            credit_applied=self._quantize(Decimal(str(changes.get("credit_applied", document.credit_applied)))),
            small_adjusted=self._quantize(Decimal(str(changes.get("small_adjusted", document.small_adjusted)))),
            status=str(changes.get("status", document.status)),
            encf_code=str(changes.get("encf_code", document.encf_code)),
            dgii_status=str(changes.get("dgii_status", document.dgii_status)),
            payment_locked=bool(changes.get("payment_locked", document.payment_locked)),
            reversed=bool(changes.get("reversed", document.reversed)),
            created_at=document.created_at,
        )
        self._documents[updated.document_id] = updated
        if self._repository is not None:
            self._repository.upsert_document(updated.as_dict())
        return updated

    def _filter_documents(
        self,
        company_id: str | None,
        branch_id: str | None,
    ) -> list[PayableDocument]:
        company = (company_id or "").strip().upper()
        branch = (branch_id or "").strip().upper()
        rows = list(self._documents.values())
        if company:
            rows = [row for row in rows if row.company_id == company]
        if branch:
            rows = [row for row in rows if row.branch_id == branch]
        rows.sort(key=lambda item: item.created_at)
        return rows

    def _get_document(self, document_id: str) -> PayableDocument:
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
        for row in snapshot.get("suppliers", []):
            data = dict(row)
            supplier = Supplier(
                supplier_id=str(data["supplier_id"]),
                company_id=str(data["company_id"]),
                branch_id=str(data["branch_id"]),
                name=str(data["name"]),
                accounting_type=str(data["accounting_type"]),
                currency=str(data["currency"]),
                informal=bool(data["informal"]),
                ncf_prefix=str(data["ncf_prefix"]),
                created_at=str(data["created_at"]),
            )
            self._suppliers[supplier.supplier_id] = supplier

        for row in snapshot.get("documents", []):
            data = dict(row)
            document = PayableDocument(
                document_id=str(data["document_id"]),
                supplier_id=str(data["supplier_id"]),
                company_id=str(data["company_id"]),
                branch_id=str(data["branch_id"]),
                document_type=str(data["document_type"]),
                sequence_number=int(data["sequence_number"]),
                currency=str(data["currency"]),
                amount=Decimal(str(data["amount"])),
                balance=Decimal(str(data["balance"])),
                credit_applied=Decimal(str(data["credit_applied"])),
                small_adjusted=Decimal(str(data["small_adjusted"])),
                status=str(data["status"]),
                encf_code=str(data["encf_code"]),
                dgii_status=str(data["dgii_status"]),
                payment_locked=bool(data["payment_locked"]),
                reversed=bool(data["reversed"]),
                created_at=str(data["created_at"]),
            )
            self._documents[document.document_id] = document
            key = (document.company_id, document.document_type)
            self._document_sequence[key] = max(self._document_sequence.get(key, 0), document.sequence_number)

        for row in snapshot.get("payments", []):
            data = dict(row)
            self._payment_requests.append(
                PaymentRequest(
                    request_id=str(data["request_id"]),
                    document_id=str(data["document_id"]),
                    bank_request_id=str(data["bank_request_id"]),
                    amount=Decimal(str(data["amount"])),
                    currency=str(data["currency"]),
                    status=str(data["status"]),
                    created_at=str(data["created_at"]),
                )
            )

        for row in snapshot.get("supports", []):
            data = dict(row)
            self._support_files.append(
                SupportFile(
                    support_id=str(data["support_id"]),
                    company_id=str(data["company_id"]),
                    branch_id=str(data["branch_id"]),
                    document_id=str(data["document_id"]),
                    file_name=str(data["file_name"]),
                    file_kind=str(data["file_kind"]),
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
