"""Blueprint de nómina (HR)."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from io import BytesIO

from flask import Blueprint, request, jsonify, send_file

from syserp.hr import (
    DisciplinaryAction,
    Employee,
    JobPosition,
    PayrollFixedBonus,
    PayrollFixedDeduction,
    PayrollRateRule,
    PayrollService,
    Salary,
)
from syserp.reports import ReportFormat, ReportPayload, ReportService
from syserp.web.helpers import get_json_or_400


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


def create_hr_blueprint(
    payroll_service: PayrollService,
    payroll_repo: object,
    report_service: ReportService,
) -> Blueprint:
    bp = Blueprint("hr", __name__, url_prefix="/api/hr/payroll")

    @bp.post("/calculate")
    def calculate_payroll() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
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

    @bp.get("/history/<employee_id>")
    def payroll_history(employee_id: str) -> tuple[object, int]:
        limit = request.args.get("limit", default=50, type=int)
        runs = payroll_repo.list_runs(employee_id=employee_id, limit=limit)
        return jsonify([_run_record_as_dict(run) for run in runs]), 200

    @bp.post("/receipt")
    def payroll_receipt() -> object:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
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

    @bp.get("/receipts/<receipt_id>")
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

    return bp
