from __future__ import annotations

from datetime import date
from decimal import Decimal
from io import BytesIO
import json
import os

from flask import Flask, jsonify, request, send_file

from syserp.accounting import InventoryService
from syserp.fiscal.engine import CountryTaxSelector, FiscalInvoicePayload
from syserp.fiscal.implementations import DominicanRepublicTaxEngine, MexicoTaxEngine
from syserp.hr import (
    DisciplinaryAction,
    Employee,
    PayrollFixedBonus,
    JobPosition,
    PayrollFixedDeduction,
    PayrollRateRule,
    SQLitePayrollRepository,
    PayrollService,
    Salary,
)
from syserp.reports import ReportFormat, ReportPayload, ReportService
from syserp.sales import (
    FiscalMetadata,
    Invoice,
    InvoiceLine,
    InvoicePrintService,
    Money,
    PartyTaxProfile,
)


def create_app() -> Flask:
    app = Flask(__name__)
    selector = CountryTaxSelector([DominicanRepublicTaxEngine(), MexicoTaxEngine()])
    report_service = ReportService()
    invoice_print_service = InvoicePrintService()
    payroll_service = PayrollService()
    inventory_service = InventoryService()
    payroll_repo = _build_payroll_repository()
    payroll_repo.init_schema()
    cors_origin = os.getenv("SYSERP_CORS_ORIGIN", "*")

    @app.after_request
    def add_cors_headers(response: object) -> object:
        response.headers["Access-Control-Allow-Origin"] = cors_origin
        response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
        return response

    @app.get("/")
    def index() -> tuple[dict[str, object], int]:
        return {
            "service": "syserp-web",
            "status": "ok",
            "docs": {
                "health": "/health",
                "fiscal_compute": "/api/fiscal/compute",
                "reports_export": "/api/reports/export",
                "invoices_print": "/api/invoices/print",
                "inventory_movement": "/api/accounting/inventory/move",
                "inventory_snapshot": "/api/accounting/inventory/<sku>",
                "payroll_calculate": "/api/hr/payroll/calculate",
                "payroll_receipt": "/api/hr/payroll/receipt",
            },
        }, 200

    @app.route("/api/<path:_path>", methods=["OPTIONS"])
    def api_options(_path: str) -> tuple[str, int]:
        return "", 204

    @app.get("/health")
    def health() -> tuple[dict[str, str], int]:
        return {"status": "ok", "service": "syserp-web"}, 200

    @app.post("/api/fiscal/compute")
    def compute_fiscal() -> tuple[object, int]:
        payload = request.get_json(force=True)
        fiscal_payload = FiscalInvoicePayload(
            invoice_id=payload["invoice_id"],
            country_code=payload["country_code"],
            subtotal=Decimal(str(payload["subtotal"])),
        )
        engine = selector.select(fiscal_payload.country_code)
        result = engine.compute(fiscal_payload)
        return (
            jsonify(
                {
                    "tax_amount": str(result.tax_amount),
                    "fiscal_document_type": result.fiscal_document_type,
                    "provider": result.provider,
                }
            ),
            200,
        )

    @app.post("/api/reports/export")
    def export_report() -> object:
        payload = request.get_json(force=True)
        try:
            report_format = ReportFormat.from_value(payload["format"])
        except ValueError:
            return jsonify({"error": "Unsupported report format"}), 400
        report_payload = ReportPayload(
            title=payload.get("title", "SYSERP Report"),
            columns=payload["columns"],
            rows=payload.get("rows", []),
        )
        try:
            report_bytes = report_service.generate(report_payload, report_format)
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 400

        mime_map = {
            ReportFormat.CSV: "text/csv",
            ReportFormat.EXCEL: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ReportFormat.PDF: "application/pdf",
        }
        ext_map = {
            ReportFormat.CSV: "csv",
            ReportFormat.EXCEL: "xlsx",
            ReportFormat.PDF: "pdf",
        }
        filename = payload.get("file_name", "report")
        extension = ext_map[report_format]
        return send_file(
            BytesIO(report_bytes),
            mimetype=mime_map[report_format],
            as_attachment=True,
            download_name=f"{filename}.{extension}",
        )

    @app.post("/api/invoices/print")
    def print_invoice() -> object:
        payload = request.get_json(force=True)
        output_format = payload.get("format", "pdf").strip().lower()
        invoice_data = payload["invoice"]

        issuer = None
        if invoice_data.get("issuer"):
            issuer = PartyTaxProfile(**invoice_data["issuer"])
        customer = None
        if invoice_data.get("customer"):
            customer = PartyTaxProfile(**invoice_data["customer"])

        fiscal_data = invoice_data.get("fiscal", {})
        issue_date_raw = fiscal_data.get("issue_date")
        issue_date = date.fromisoformat(issue_date_raw) if issue_date_raw else None
        fiscal = FiscalMetadata(
            document_type=fiscal_data.get("document_type", "INVOICE"),
            fiscal_sequence=fiscal_data.get("fiscal_sequence", ""),
            issue_date=issue_date,
            payment_terms=fiscal_data.get("payment_terms", "Contado"),
        )

        lines = [
            InvoiceLine(
                sku=line["sku"],
                description=line["description"],
                quantity=Decimal(str(line["quantity"])),
                unit_price=Money(
                    amount=Decimal(str(line["unit_price"]["amount"])),
                    currency=line["unit_price"]["currency"],
                ),
            )
            for line in invoice_data.get("lines", [])
        ]
        invoice = Invoice(
            invoice_id=invoice_data["invoice_id"],
            customer_id=invoice_data["customer_id"],
            country_code=invoice_data["country_code"],
            issuer=issuer,
            customer=customer,
            fiscal=fiscal,
            lines=lines,
        )

        if output_format == "pdf":
            try:
                document = invoice_print_service.render_pdf(
                    invoice, logo_path=payload.get("logo_path")
                )
            except RuntimeError as exc:
                return jsonify({"error": str(exc)}), 400
            return send_file(
                BytesIO(document),
                mimetype="application/pdf",
                as_attachment=True,
                download_name=f"{invoice.invoice_id}.pdf",
            )

        if output_format == "txt":
            document = invoice_print_service.render_thermal_text(invoice)
            return send_file(
                BytesIO(document.encode("utf-8")),
                mimetype="text/plain",
                as_attachment=True,
                download_name=f"{invoice.invoice_id}.txt",
            )

        return jsonify({"error": "Unsupported invoice format. Use pdf or txt"}), 400

    @app.post("/api/accounting/inventory/move")
    def apply_inventory_movement() -> tuple[object, int]:
        payload = request.get_json(force=True)
        try:
            movement, snapshot = inventory_service.apply_movement(
                sku=str(payload["sku"]),
                movement_type=str(payload["movement_type"]),
                quantity=Decimal(str(payload["quantity"])),
                reason=str(payload.get("reason", "")),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        return (
            jsonify(
                {
                    "movement": {
                        "movement_id": movement.movement_id,
                        "sku": movement.sku,
                        "movement_type": movement.movement_type,
                        "quantity": str(movement.quantity),
                        "reason": movement.reason,
                        "happened_at": movement.happened_at,
                    },
                    "snapshot": snapshot.as_dict(),
                }
            ),
            200,
        )

    @app.get("/api/accounting/inventory/<sku>")
    def get_inventory_snapshot(sku: str) -> tuple[object, int]:
        try:
            snapshot = inventory_service.get_snapshot(sku)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        movements = inventory_service.list_movements(sku=sku)
        return (
            jsonify(
                {
                    **snapshot.as_dict(),
                    "movements": [
                        {
                            "movement_id": movement.movement_id,
                            "movement_type": movement.movement_type,
                            "quantity": str(movement.quantity),
                            "reason": movement.reason,
                            "happened_at": movement.happened_at,
                        }
                        for movement in movements
                    ],
                }
            ),
            200,
        )

    @app.post("/api/hr/payroll/calculate")
    def calculate_payroll() -> tuple[object, int]:
        payload = request.get_json(force=True)
        try:
            employee = _employee_from_payload(payload["employee"])
            result = payroll_service.calculate_period_pay(
                employee=employee,
                worked_hours=_optional_decimal(payload, "worked_hours"),
                tax_rules=_rate_rules(payload.get("tax_rules", [])),
                withholding_rules=_rate_rules(payload.get("withholding_rules", [])),
                bonuses=_bonuses(payload.get("bonuses", [])),
                fixed_deductions=_fixed_deductions(payload.get("fixed_deductions", [])),
                disciplinary_actions=_disciplinary_actions(payload.get("disciplinary_actions", [])),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400
        response_payload = result.as_dict()
        if bool(payload.get("persist", False)):
            run_record = payroll_repo.save_payroll_run(employee, result, metadata=payload)
            response_payload["run_id"] = run_record.run_id
            response_payload["created_at"] = run_record.created_at
        return jsonify(response_payload), 200

    @app.get("/api/hr/payroll/history/<employee_id>")
    def payroll_history(employee_id: str) -> tuple[object, int]:
        limit = request.args.get("limit", default=50, type=int)
        runs = payroll_repo.list_runs(employee_id=employee_id, limit=limit)
        return jsonify([_run_record_as_dict(run) for run in runs]), 200

    @app.post("/api/hr/payroll/receipt")
    def payroll_receipt() -> object:
        payload = request.get_json(force=True)
        output_format = payload.get("format", "pdf").strip().lower()
        try:
            employee = _employee_from_payload(payload["employee"])
            result = payroll_service.calculate_period_pay(
                employee=employee,
                worked_hours=_optional_decimal(payload, "worked_hours"),
                tax_rules=_rate_rules(payload.get("tax_rules", [])),
                withholding_rules=_rate_rules(payload.get("withholding_rules", [])),
                bonuses=_bonuses(payload.get("bonuses", [])),
                fixed_deductions=_fixed_deductions(payload.get("fixed_deductions", [])),
                disciplinary_actions=_disciplinary_actions(payload.get("disciplinary_actions", [])),
            )
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

        base_file_name = payload.get("file_name", f"payroll_{employee.employee_id}")
        if output_format == "txt":
            output_bytes = payroll_service.payslip_text(employee, result).encode("utf-8")
            response = send_file(
                BytesIO(output_bytes),
                mimetype="text/plain",
                as_attachment=True,
                download_name=f"{base_file_name}.txt",
            )
            if bool(payload.get("persist", False)):
                run_id = str(payload.get("run_id", "")).strip()
                if not run_id:
                    run_record = payroll_repo.save_payroll_run(employee, result, metadata=payload)
                    run_id = run_record.run_id
                receipt_record = payroll_repo.save_signed_receipt(
                    run_id=run_id,
                    file_name=base_file_name,
                    output_format="txt",
                    mime_type="text/plain",
                    content=output_bytes,
                )
                response.headers["X-Receipt-Id"] = receipt_record.receipt_id
                response.headers["X-Receipt-SHA256"] = receipt_record.sha256
                response.headers["X-Receipt-Signature"] = receipt_record.signature
                response.headers["X-Payroll-Run-Id"] = run_id
            return response

        try:
            report_format = ReportFormat.from_value(output_format)
        except ValueError:
            return jsonify({"error": "Unsupported receipt format"}), 400

        report_payload = ReportPayload(
            title=f"Recibo de pago {employee.employee_id}",
            columns=["concepto", "valor"],
            rows=payroll_service.payslip_rows(employee, result),
        )
        try:
            report_bytes = report_service.generate(report_payload, report_format)
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 400

        mime_map = {
            ReportFormat.CSV: "text/csv",
            ReportFormat.EXCEL: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ReportFormat.PDF: "application/pdf",
        }
        ext_map = {
            ReportFormat.CSV: "csv",
            ReportFormat.EXCEL: "xlsx",
            ReportFormat.PDF: "pdf",
        }
        output_bytes = report_bytes
        mime_type = mime_map[report_format]
        extension = ext_map[report_format]
        response = send_file(
            BytesIO(output_bytes),
            mimetype=mime_type,
            as_attachment=True,
            download_name=f"{base_file_name}.{extension}",
        )
        if bool(payload.get("persist", False)):
            run_id = str(payload.get("run_id", "")).strip()
            if not run_id:
                run_record = payroll_repo.save_payroll_run(employee, result, metadata=payload)
                run_id = run_record.run_id
            receipt_record = payroll_repo.save_signed_receipt(
                run_id=run_id,
                file_name=base_file_name,
                output_format=output_format,
                mime_type=mime_type,
                content=output_bytes,
            )
            response.headers["X-Receipt-Id"] = receipt_record.receipt_id
            response.headers["X-Receipt-SHA256"] = receipt_record.sha256
            response.headers["X-Receipt-Signature"] = receipt_record.signature
            response.headers["X-Payroll-Run-Id"] = run_id
        return response

    @app.get("/api/hr/payroll/receipts/<receipt_id>")
    def download_receipt(receipt_id: str) -> object:
        lookup = payroll_repo.get_receipt(receipt_id)
        if lookup is None:
            return jsonify({"error": "Receipt not found"}), 404
        record, content = lookup
        response = send_file(
            BytesIO(content),
            mimetype=record.mime_type,
            as_attachment=True,
            download_name=f"{record.file_name}.{record.output_format}",
        )
        response.headers["X-Receipt-Id"] = record.receipt_id
        response.headers["X-Receipt-SHA256"] = record.sha256
        response.headers["X-Receipt-Signature"] = record.signature
        response.headers["X-Payroll-Run-Id"] = record.run_id
        return response

    return app


def _employee_from_payload(data: dict[str, object]) -> Employee:
    position_data = data["position"]
    salary_data = data["salary"]
    position = JobPosition(
        position_id=str(position_data["position_id"]),
        title=str(position_data["title"]),
        department=str(position_data["department"]),
    )
    salary = Salary(
        amount=Decimal(str(salary_data["amount"])),
        currency=str(salary_data["currency"]),
        periodicity=str(salary_data.get("periodicity", "monthly")),
    )
    return Employee(
        employee_id=str(data["employee_id"]),
        full_name=str(data["full_name"]),
        position=position,
        salary=salary,
        active=bool(data.get("active", True)),
    )


def _rate_rules(items: list[dict[str, object]]) -> list[PayrollRateRule]:
    return [
        PayrollRateRule(name=str(item["name"]), rate=Decimal(str(item["rate"])))
        for item in items
    ]


def _fixed_deductions(items: list[dict[str, object]]) -> list[PayrollFixedDeduction]:
    return [
        PayrollFixedDeduction(name=str(item["name"]), amount=Decimal(str(item["amount"])))
        for item in items
    ]


def _bonuses(items: list[dict[str, object]]) -> list[PayrollFixedBonus]:
    return [
        PayrollFixedBonus(name=str(item["name"]), amount=Decimal(str(item["amount"])))
        for item in items
    ]


def _disciplinary_actions(items: list[dict[str, object]]) -> list[DisciplinaryAction]:
    actions: list[DisciplinaryAction] = []
    for item in items:
        action_date_raw = item.get("action_date")
        action_date = date.fromisoformat(str(action_date_raw)) if action_date_raw else None
        actions.append(
            DisciplinaryAction(
                action_id=str(item["action_id"]),
                reason=str(item["reason"]),
                penalty_type=str(item.get("penalty_type", "fixed")),
                penalty_value=Decimal(str(item.get("penalty_value", "0"))),
                action_date=action_date,
                active=bool(item.get("active", True)),
            )
        )
    return actions


def _optional_decimal(payload: dict[str, object], key: str) -> Decimal | None:
    value = payload.get(key)
    if value is None:
        return None
    return Decimal(str(value))


def _run_record_as_dict(run: object) -> dict[str, object]:
    metadata = {}
    raw = getattr(run, "metadata_json", "{}")
    try:
        metadata = json.loads(raw)
    except ValueError:
        metadata = {"raw": raw}
    return {
        "run_id": getattr(run, "run_id"),
        "employee_id": getattr(run, "employee_id"),
        "period_type": getattr(run, "period_type"),
        "gross_pay": str(getattr(run, "gross_pay")),
        "net_pay": str(getattr(run, "net_pay")),
        "currency": getattr(run, "currency"),
        "created_at": getattr(run, "created_at"),
        "metadata": metadata,
    }


def _build_payroll_repository() -> object:
    db_url = os.getenv("SYSERP_DB_URL", "").strip()
    if db_url:
        try:
            from syserp.hr.orm_persistence import SQLAlchemyPayrollRepository
        except ModuleNotFoundError as exc:
            raise RuntimeError("Install ORM dependencies with: pip install -e \".[orm]\"") from exc
        return SQLAlchemyPayrollRepository(db_url=db_url)
    return SQLitePayrollRepository(
        db_path=os.getenv("SYSERP_PAYROLL_DB_PATH", "syserp_payroll.db")
    )


if __name__ == "__main__":
    create_app().run(debug=True)
