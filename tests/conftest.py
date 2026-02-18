"""Fixtures compartidas para pruebas."""

from __future__ import annotations

from pathlib import Path

import pytest

from syserp.web.app import create_app


@pytest.fixture
def app(tmp_path: Path):
    """Aplicación Flask con bases de datos en directorio temporal."""
    return create_app()


@pytest.fixture
def client(app):
    """Cliente de prueba HTTP para la aplicación."""
    return app.test_client()


@pytest.fixture
def app_isolated_db(tmp_path: Path, monkeypatch):
    """Aplicación con DBs aisladas en tmp_path (cada test tiene sus propios archivos)."""
    monkeypatch.setenv("SYSERP_ADMIN_DB_PATH", str(tmp_path / "admin.db"))
    monkeypatch.setenv("SYSERP_AR_DB_PATH", str(tmp_path / "ar.db"))
    monkeypatch.setenv("SYSERP_BILLING_DB_PATH", str(tmp_path / "billing.db"))
    monkeypatch.setenv("SYSERP_AP_DB_PATH", str(tmp_path / "ap.db"))
    monkeypatch.setenv("SYSERP_IS_DB_PATH", str(tmp_path / "is.db"))
    monkeypatch.setenv("SYSERP_FA_DB_PATH", str(tmp_path / "fa.db"))
    monkeypatch.setenv("SYSERP_PAYROLL_DB_PATH", str(tmp_path / "payroll.db"))
    return create_app()


@pytest.fixture
def client_isolated_db(app_isolated_db):
    """Cliente de prueba con bases de datos aisladas."""
    return app_isolated_db.test_client()
