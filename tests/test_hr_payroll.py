from decimal import Decimal

from syserp.hr import (
    DisciplinaryAction,
    Employee,
    PayrollFixedBonus,
    JobPosition,
    PayrollFixedDeduction,
    PayrollRateRule,
    PayrollService,
    Salary,
)


def test_biweekly_pay_from_monthly_base() -> None:
    employee = Employee(
        employee_id="EMP-01",
        full_name="Ana Perez",
        position=JobPosition(position_id="POS-1", title="Contador", department="Finanzas"),
        salary=Salary(amount=Decimal("30000"), currency="DOP", periodicity="biweekly"),
    )
    result = PayrollService().calculate_period_pay(employee)
    assert result.period_type == "biweekly"
    assert result.gross_pay == Decimal("15000.00")
    assert result.currency == "DOP"


def test_biweekly_pay_accepts_quincenal_alias() -> None:
    employee = Employee(
        employee_id="EMP-02",
        full_name="Luis Ramirez",
        position=JobPosition(position_id="POS-2", title="Analista", department="RRHH"),
        salary=Salary(amount=Decimal("20000"), currency="DOP", periodicity="quincenal"),
    )
    result = PayrollService().calculate_period_pay(employee)
    assert result.period_type == "biweekly"
    assert result.gross_pay == Decimal("10000.00")


def test_monthly_payroll_with_taxes_withholdings_and_deductions() -> None:
    employee = Employee(
        employee_id="EMP-03",
        full_name="Maria Soto",
        position=JobPosition(position_id="POS-3", title="Gerente", department="Admin"),
        salary=Salary(amount=Decimal("50000"), currency="DOP", periodicity="monthly"),
    )
    result = PayrollService().calculate_period_pay(
        employee,
        tax_rules=[PayrollRateRule(name="ISR", rate=Decimal("0.10"))],
        withholding_rules=[PayrollRateRule(name="AFP", rate=Decimal("0.03"))],
        fixed_deductions=[PayrollFixedDeduction(name="Seguro", amount=Decimal("500"))],
    )
    assert result.gross_pay == Decimal("50000.00")
    assert result.tax_total == Decimal("5000.00")
    assert result.withholding_total == Decimal("1500.00")
    assert result.fixed_deduction_total == Decimal("500.00")
    assert result.net_pay == Decimal("43000.00")


def test_hourly_payroll_requires_worked_hours() -> None:
    employee = Employee(
        employee_id="EMP-04",
        full_name="Pedro Lara",
        position=JobPosition(position_id="POS-4", title="Tecnico", department="Soporte"),
        salary=Salary(amount=Decimal("300"), currency="DOP", periodicity="hourly"),
    )
    result = PayrollService().calculate_period_pay(employee, worked_hours=Decimal("10.5"))
    assert result.period_type == "hourly"
    assert result.gross_pay == Decimal("3150.00")
    assert result.net_pay == Decimal("3150.00")


def test_disciplinary_action_reduces_net_pay() -> None:
    employee = Employee(
        employee_id="EMP-05",
        full_name="Carlos Mejia",
        position=JobPosition(position_id="POS-5", title="Auxiliar", department="Operacion"),
        salary=Salary(amount=Decimal("20000"), currency="DOP", periodicity="monthly"),
    )
    result = PayrollService().calculate_period_pay(
        employee,
        disciplinary_actions=[
            DisciplinaryAction(
                action_id="AM-001",
                reason="Amonestacion por tardanza",
                penalty_type="percentage",
                penalty_value=Decimal("0.02"),
            )
        ],
    )
    assert result.disciplinary_total == Decimal("400.00")
    assert result.net_pay == Decimal("19600.00")


def test_monthly_payroll_supports_multiple_taxes_and_bonuses() -> None:
    employee = Employee(
        employee_id="EMP-06",
        full_name="Rosa Diaz",
        position=JobPosition(position_id="POS-6", title="Coordinador", department="Finanzas"),
        salary=Salary(amount=Decimal("40000"), currency="DOP", periodicity="monthly"),
    )
    result = PayrollService().calculate_period_pay(
        employee,
        tax_rules=[
            PayrollRateRule(name="ISR", rate=Decimal("0.10")),
            PayrollRateRule(name="Seguro Laboral", rate=Decimal("0.02")),
        ],
        withholding_rules=[PayrollRateRule(name="AFP", rate=Decimal("0.03"))],
        bonuses=[
            PayrollFixedBonus(name="Bono productividad", amount=Decimal("2500")),
            PayrollFixedBonus(name="Bono puntualidad", amount=Decimal("500")),
        ],
    )
    assert result.tax_total == Decimal("4800.00")
    assert result.bonus_total == Decimal("3000.00")
    assert result.net_pay == Decimal("37000.00")
