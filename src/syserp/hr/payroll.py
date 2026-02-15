from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP

from syserp.hr.discipline import DisciplinaryAction
from syserp.hr.models import Employee


@dataclass(slots=True, frozen=True)
class PayrollRateRule:
    name: str
    rate: Decimal


@dataclass(slots=True, frozen=True)
class PayrollFixedDeduction:
    name: str
    amount: Decimal


@dataclass(slots=True, frozen=True)
class PayrollFixedBonus:
    name: str
    amount: Decimal


@dataclass(slots=True, frozen=True)
class PayrollAmountLine:
    name: str
    amount: Decimal


@dataclass(slots=True, frozen=True)
class PayrollResult:
    employee_id: str
    period_type: str
    gross_pay: Decimal
    tax_total: Decimal
    withholding_total: Decimal
    bonus_total: Decimal
    fixed_deduction_total: Decimal
    disciplinary_total: Decimal
    net_pay: Decimal
    currency: str
    taxes: list[PayrollAmountLine] = field(default_factory=list)
    withholdings: list[PayrollAmountLine] = field(default_factory=list)
    bonuses: list[PayrollAmountLine] = field(default_factory=list)
    fixed_deductions: list[PayrollAmountLine] = field(default_factory=list)
    disciplinary_deductions: list[PayrollAmountLine] = field(default_factory=list)
    worked_hours: Decimal | None = None

    def as_dict(self) -> dict[str, object]:
        return {
            "employee_id": self.employee_id,
            "period_type": self.period_type,
            "gross_pay": str(self.gross_pay),
            "tax_total": str(self.tax_total),
            "withholding_total": str(self.withholding_total),
            "bonus_total": str(self.bonus_total),
            "fixed_deduction_total": str(self.fixed_deduction_total),
            "disciplinary_total": str(self.disciplinary_total),
            "net_pay": str(self.net_pay),
            "currency": self.currency,
            "worked_hours": str(self.worked_hours) if self.worked_hours is not None else None,
            "taxes": [{"name": t.name, "amount": str(t.amount)} for t in self.taxes],
            "withholdings": [{"name": w.name, "amount": str(w.amount)} for w in self.withholdings],
            "bonuses": [{"name": b.name, "amount": str(b.amount)} for b in self.bonuses],
            "fixed_deductions": [
                {"name": d.name, "amount": str(d.amount)} for d in self.fixed_deductions
            ],
            "disciplinary_deductions": [
                {"name": d.name, "amount": str(d.amount)}
                for d in self.disciplinary_deductions
            ],
        }


class PayrollService:
    """Calculo de nomina por periodicidad, impuestos y retenciones."""

    def calculate_period_pay(
        self,
        employee: Employee,
        worked_hours: Decimal | None = None,
        tax_rules: list[PayrollRateRule] | None = None,
        withholding_rules: list[PayrollRateRule] | None = None,
        bonuses: list[PayrollFixedBonus] | None = None,
        fixed_deductions: list[PayrollFixedDeduction] | None = None,
        disciplinary_actions: list[DisciplinaryAction] | None = None,
    ) -> PayrollResult:
        tax_rules = tax_rules or []
        withholding_rules = withholding_rules or []
        bonuses = bonuses or []
        fixed_deductions = fixed_deductions or []
        disciplinary_actions = disciplinary_actions or []

        periodicity = employee.salary.periodicity.strip().lower()
        amount = employee.salary.amount

        if periodicity in {"monthly", "mensual"}:
            gross = amount
            period_type = "monthly"
        elif periodicity in {"biweekly", "quincenal", "quincena"}:
            gross = self._quantize(amount / Decimal("2"))
            period_type = "biweekly"
        elif periodicity in {"hourly", "hora", "por_hora"}:
            if worked_hours is None:
                raise ValueError("worked_hours is required for hourly payroll")
            gross = self._quantize(amount * worked_hours)
            period_type = "hourly"
        else:
            raise ValueError(f"Unsupported payroll periodicity: {employee.salary.periodicity}")

        gross_q = self._quantize(gross)
        tax_lines = [
            PayrollAmountLine(name=rule.name, amount=self._quantize(gross_q * rule.rate))
            for rule in tax_rules
        ]
        withholding_lines = [
            PayrollAmountLine(name=rule.name, amount=self._quantize(gross_q * rule.rate))
            for rule in withholding_rules
        ]
        bonus_lines = [
            PayrollAmountLine(name=b.name, amount=self._quantize(b.amount))
            for b in bonuses
        ]
        fixed_deduction_lines = [
            PayrollAmountLine(name=d.name, amount=self._quantize(d.amount))
            for d in fixed_deductions
        ]
        disciplinary_lines = [
            PayrollAmountLine(
                name=action.reason,
                amount=self._quantize(action.penalty_amount(gross_q)),
            )
            for action in disciplinary_actions
            if action.active
        ]

        tax_total = self._sum_lines(tax_lines)
        withholding_total = self._sum_lines(withholding_lines)
        bonus_total = self._sum_lines(bonus_lines)
        fixed_deduction_total = self._sum_lines(fixed_deduction_lines)
        disciplinary_total = self._sum_lines(disciplinary_lines)
        net_pay = self._quantize(
            gross_q
            + bonus_total
            - tax_total
            - withholding_total
            - fixed_deduction_total
            - disciplinary_total
        )
        if net_pay < 0:
            net_pay = Decimal("0.00")

        return PayrollResult(
            employee_id=employee.employee_id,
            period_type=period_type,
            gross_pay=gross_q,
            tax_total=tax_total,
            withholding_total=withholding_total,
            bonus_total=bonus_total,
            fixed_deduction_total=fixed_deduction_total,
            disciplinary_total=disciplinary_total,
            net_pay=net_pay,
            currency=employee.salary.currency,
            taxes=tax_lines,
            withholdings=withholding_lines,
            bonuses=bonus_lines,
            fixed_deductions=fixed_deduction_lines,
            disciplinary_deductions=disciplinary_lines,
            worked_hours=worked_hours,
        )

    def payslip_rows(self, employee: Employee, result: PayrollResult) -> list[dict[str, str]]:
        rows = [
            {"concepto": "Empleado", "valor": f"{employee.employee_id} - {employee.full_name}"},
            {"concepto": "Periodo", "valor": result.period_type},
            {"concepto": "Salario Bruto", "valor": f"{result.gross_pay} {result.currency}"},
            {"concepto": "Impuestos", "valor": f"{result.tax_total} {result.currency}"},
            {"concepto": "Retenciones", "valor": f"{result.withholding_total} {result.currency}"},
            {"concepto": "Bonos", "valor": f"{result.bonus_total} {result.currency}"},
            {
                "concepto": "Deducciones fijas",
                "valor": f"{result.fixed_deduction_total} {result.currency}",
            },
            {
                "concepto": "Amonestaciones",
                "valor": f"{result.disciplinary_total} {result.currency}",
            },
            {"concepto": "Neto a pagar", "valor": f"{result.net_pay} {result.currency}"},
        ]
        return rows

    def payslip_text(self, employee: Employee, result: PayrollResult) -> str:
        lines = [
            "RECIBO DE PAGO",
            "-" * 40,
            f"Empleado: {employee.employee_id} - {employee.full_name}",
            f"Puesto: {employee.position.title}",
            f"Periodo: {result.period_type}",
            "-" * 40,
            f"Bruto: {result.gross_pay} {result.currency}",
            f"Impuestos: {result.tax_total} {result.currency}",
            f"Retenciones: {result.withholding_total} {result.currency}",
            f"Bonos: {result.bonus_total} {result.currency}",
            f"Deducciones fijas: {result.fixed_deduction_total} {result.currency}",
            f"Amonestaciones: {result.disciplinary_total} {result.currency}",
            "-" * 40,
            f"Neto: {result.net_pay} {result.currency}",
            "-" * 40,
        ]
        return "\n".join(lines)

    def _sum_lines(self, lines: list[PayrollAmountLine]) -> Decimal:
        return self._quantize(sum((line.amount for line in lines), start=Decimal("0")))

    def _quantize(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
