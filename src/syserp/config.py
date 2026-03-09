"""Configuración centralizada desde variables de entorno."""

from __future__ import annotations

import os


def _env(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()


def _is_production() -> bool:
    env = _env("FLASK_ENV", "").lower()
    if env == "production":
        return True
    return _env("SYSERP_ENV", "").lower() in ("production", "prod")


def _is_truthy(value: str) -> bool:
    return value.lower() in ("1", "true", "yes", "on")


class Config:
    """Configuración de la aplicación."""

    # Base de datos
    db_url: str = property(lambda self: _env("SYSERP_DB_URL"))
    admin_db_path: str = property(lambda self: _env("SYSERP_ADMIN_DB_PATH", "syserp_admin.db"))
    ar_db_path: str = property(lambda self: _env("SYSERP_AR_DB_PATH", "syserp_ar.db"))
    billing_db_path: str = property(lambda self: _env("SYSERP_BILLING_DB_PATH", "syserp_billing.db"))
    ap_db_path: str = property(lambda self: _env("SYSERP_AP_DB_PATH", "syserp_ap.db"))
    is_db_path: str = property(lambda self: _env("SYSERP_IS_DB_PATH", "syserp_is.db"))
    fa_db_path: str = property(lambda self: _env("SYSERP_FA_DB_PATH", "syserp_fa.db"))
    payroll_db_path: str = property(lambda self: _env("SYSERP_PAYROLL_DB_PATH", "syserp_payroll.db"))

    # Seguridad
    enforce_module_security: bool = property(
        lambda self: _is_truthy(_env("SYSERP_ENFORCE_MODULE_SECURITY", "0"))
    )
    admin_bootstrap_token: str = property(lambda self: _env("SYSERP_ADMIN_BOOTSTRAP_TOKEN"))

    # CORS: en producción no permitir * por defecto
    cors_origin: str = property(lambda self: _cors_origin())

    # Opcional: no ejecutar init_schema en arranque cuando se usan solo migraciones
    skip_init_schema: bool = property(
        lambda self: _is_truthy(_env("SYSERP_SKIP_INIT_SCHEMA", "0"))
    )

    # Rate limiting
    rate_limit_storage_url: str = property(
        lambda self: _env("SYSERP_RATE_LIMIT_STORAGE", "memory://")
    )
    rate_limit_default: str = property(
        lambda self: _env("SYSERP_RATE_LIMIT_DEFAULT", "200/hour")
    )
    rate_limit_enabled: bool = property(
        lambda self: _is_truthy(_env("SYSERP_RATE_LIMIT_ENABLED", "0")) or _is_production()
    )


def _cors_origin() -> str:
    origin = _env("SYSERP_CORS_ORIGIN")
    if origin:
        return origin
    if _is_production():
        return ""  # En producción sin origen definido: no CORS wildcard
    return "*"


def get_config() -> Config:
    """Devuelve la instancia de configuración."""
    return _config


_config = Config()
