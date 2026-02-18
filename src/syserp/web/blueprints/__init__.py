"""Blueprints por dominio para la API."""

from .admin_bp import create_admin_blueprint
from .auth import (
    MODULE_ENDPOINT_PERMISSIONS,
    ensure_ap_access,
    ensure_ar_access,
    ensure_billing_access,
    ensure_fa_access,
    ensure_is_access,
    ensure_module_access,
)

__all__ = [
    "MODULE_ENDPOINT_PERMISSIONS",
    "create_admin_blueprint",
    "ensure_ap_access",
    "ensure_ar_access",
    "ensure_billing_access",
    "ensure_fa_access",
    "ensure_is_access",
    "ensure_module_access",
]
