from syserp.web.app import create_app


def test_root_endpoint_returns_service_metadata() -> None:
    app = create_app()
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    data = response.get_json()
    assert data["service"] == "syserp-web"
    assert data["status"] == "ok"
    assert data["docs"]["health"] == "/health"


def test_calculate_payroll_endpoint_returns_breakdown() -> None:
    app = create_app()
    client = app.test_client()
    response = client.post(
        "/api/hr/payroll/calculate",
        json={
            "employee": {
                "employee_id": "EMP-API-1",
                "full_name": "Test User",
                "position": {
                    "position_id": "POS-API-1",
                    "title": "Analista",
                    "department": "RRHH",
                },
                "salary": {"amount": 30000, "currency": "DOP", "periodicity": "monthly"},
            },
            "tax_rules": [{"name": "ISR", "rate": 0.1}],
            "withholding_rules": [{"name": "AFP", "rate": 0.03}],
        },
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["gross_pay"] == "30000.00"
    assert data["tax_total"] == "3000.00"
    assert data["withholding_total"] == "900.00"
    assert data["net_pay"] == "26100.00"


def test_calculate_payroll_endpoint_supports_multiple_taxes_and_bonuses() -> None:
    app = create_app()
    client = app.test_client()
    response = client.post(
        "/api/hr/payroll/calculate",
        json={
            "employee": {
                "employee_id": "EMP-API-3",
                "full_name": "Bonus User",
                "position": {
                    "position_id": "POS-API-3",
                    "title": "Lider",
                    "department": "Operacion",
                },
                "salary": {"amount": 40000, "currency": "DOP", "periodicity": "monthly"},
            },
            "tax_rules": [{"name": "ISR", "rate": 0.1}, {"name": "Seguro", "rate": 0.02}],
            "withholding_rules": [{"name": "AFP", "rate": 0.03}],
            "bonuses": [
                {"name": "Bono productividad", "amount": 2500},
                {"name": "Bono puntualidad", "amount": 500},
            ],
        },
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["tax_total"] == "4800.00"
    assert data["bonus_total"] == "3000.00"
    assert data["net_pay"] == "37000.00"


def test_payroll_receipt_txt_endpoint_downloads_file() -> None:
    app = create_app()
    client = app.test_client()
    response = client.post(
        "/api/hr/payroll/receipt",
        json={
            "format": "txt",
            "employee": {
                "employee_id": "EMP-API-2",
                "full_name": "Test User 2",
                "position": {
                    "position_id": "POS-API-2",
                    "title": "Tecnico",
                    "department": "Operacion",
                },
                "salary": {"amount": 250, "currency": "DOP", "periodicity": "hourly"},
            },
            "worked_hours": 8,
        },
    )
    assert response.status_code == 200
    assert response.mimetype == "text/plain"
