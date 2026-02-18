"""Blueprint de cálculo fiscal."""

from __future__ import annotations

from decimal import Decimal

from flask import Blueprint, jsonify

from syserp.fiscal.engine import CountryTaxSelector, FiscalInvoicePayload
from syserp.web.helpers import get_json_or_400


def create_fiscal_blueprint(selector: CountryTaxSelector) -> Blueprint:
    bp = Blueprint("fiscal", __name__, url_prefix="/api/fiscal")

    @bp.post("/compute")
    def compute_fiscal() -> tuple[object, int]:
        data, err = get_json_or_400()
        if err is not None:
            return err
        payload = data
        fiscal_payload = FiscalInvoicePayload(
            invoice_id=payload["invoice_id"],
            country_code=payload["country_code"],
            subtotal=Decimal(str(payload["subtotal"])),
        )
        engine = selector.select(fiscal_payload.country_code)
        result = engine.compute(fiscal_payload)
        return (
            jsonify(
                {
                    "tax_amount": str(result.tax_amount),
                    "fiscal_document_type": result.fiscal_document_type,
                    "provider": result.provider,
                }
            ),
            200,
        )

    return bp
