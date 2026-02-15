from syserp.reports import ReportFormat, ReportPayload, ReportService


def test_csv_export_contains_headers_and_rows() -> None:
    service = ReportService()
    payload = ReportPayload(
        title="Ventas",
        columns=["invoice_id", "total"],
        rows=[{"invoice_id": "INV-001", "total": 100}],
    )
    data = service.generate(payload, ReportFormat.CSV).decode("utf-8")
    assert "invoice_id,total" in data
    assert "INV-001,100" in data


def test_report_format_alias_for_xlsx() -> None:
    fmt = ReportFormat.from_value("xlsx")
    assert fmt == ReportFormat.EXCEL
