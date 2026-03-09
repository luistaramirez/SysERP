"""Blueprints por dominio para la API."""

from .admin_bp import create_admin_blueprint
from .ap_bp import create_ap_blueprint
from .ar_bp import create_ar_blueprint
from .auth import (
    MODULE_ENDPOINT_PERMISSIONS,
    ensure_ap_access,
    ensure_ar_access,
    ensure_billing_access,
    ensure_fa_access,
    ensure_is_access,
    ensure_module_access,
)
from .billing_bp import create_billing_blueprint
from .fa_bp import create_fa_blueprint
from .isupply_bp import create_isupply_blueprint

__all__ = [
    "MODULE_ENDPOINT_PERMISSIONS",
    "create_admin_blueprint",
    "create_ap_blueprint",
    "create_ar_blueprint",
    "create_billing_blueprint",
    "create_fa_blueprint",
    "create_isupply_blueprint",
    "ensure_ap_access",
    "ensure_ar_access",
    "ensure_billing_access",
    "ensure_fa_access",
    "ensure_is_access",
    "ensure_module_access",
]
