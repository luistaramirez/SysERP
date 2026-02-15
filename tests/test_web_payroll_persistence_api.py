from __future__ import annotations

from pathlib import Path

from syserp.web.app import create_app


def test_payroll_calculate_persist_and_history(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "api_payroll.db"
    monkeypatch.setenv("SYSERP_PAYROLL_DB_PATH", str(db_path))
    app = create_app()
    client = app.test_client()

    calc = client.post(
        "/api/hr/payroll/calculate",
        json={
            "persist": True,
            "employee": {
                "employee_id": "EMP-HISTORY-1",
                "full_name": "History User",
                "position": {
                    "position_id": "POS-H-1",
                    "title": "Analista",
                    "department": "RRHH",
                },
                "salary": {"amount": 30000, "currency": "DOP", "periodicity": "monthly"},
            },
        },
    )
    assert calc.status_code == 200
    payload = calc.get_json()
    assert payload["run_id"]

    history = client.get("/api/hr/payroll/history/EMP-HISTORY-1")
    assert history.status_code == 200
    rows = history.get_json()
    assert len(rows) == 1
    assert rows[0]["employee_id"] == "EMP-HISTORY-1"


def test_payroll_receipt_persist_and_download_by_id(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "api_payroll_receipts.db"
    monkeypatch.setenv("SYSERP_PAYROLL_DB_PATH", str(db_path))
    app = create_app()
    client = app.test_client()

    response = client.post(
        "/api/hr/payroll/receipt",
        json={
            "persist": True,
            "format": "txt",
            "file_name": "recibo_emp_x",
            "employee": {
                "employee_id": "EMP-REC-1",
                "full_name": "Receipt User",
                "position": {
                    "position_id": "POS-R-1",
                    "title": "Tecnico",
                    "department": "Ops",
                },
                "salary": {"amount": 250, "currency": "DOP", "periodicity": "hourly"},
            },
            "worked_hours": 8,
        },
    )
    assert response.status_code == 200
    receipt_id = response.headers.get("X-Receipt-Id")
    assert receipt_id

    download = client.get(f"/api/hr/payroll/receipts/{receipt_id}")
    assert download.status_code == 200
    assert download.mimetype == "text/plain"
