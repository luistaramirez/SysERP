"""Helpers para la capa web: JSON seguro y logging."""

from __future__ import annotations

import logging
from typing import Any

from flask import request
from flask import jsonify

logger = logging.getLogger("syserp.web")


def get_json_or_400() -> tuple[dict[str, Any] | None, tuple[object, int] | None]:
    """
    Obtiene el body JSON de la petición o devuelve respuesta 400.
    Returns:
        (data, None) si el JSON es válido; (None, (response, 400)) si falta o es inválido.
    """
    data = request.get_json(force=True, silent=True)
    if data is None:
        if request.get_data(cache=False):
            return None, (jsonify({"error": "Invalid JSON body", "code": "INVALID_JSON"}), 400)
        return None, (jsonify({"error": "JSON body required", "code": "MISSING_BODY"}), 400)
    if not isinstance(data, dict):
        return None, (jsonify({"error": "JSON body must be an object", "code": "INVALID_JSON"}), 400)
    return data, None


def log_request_error(status_code: int, message: str | None = None) -> None:
    """Registra un error de petición (4xx/5xx)."""
    extra = {"path": request.path, "method": request.method, "status": status_code}
    if message:
        extra["message"] = message
    if status_code >= 500:
        logger.error("Request error: %s", status_code, extra=extra)
    else:
        logger.warning("Request error: %s %s", status_code, message or "", extra=extra)
