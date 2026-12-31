"""Model defaults and refusals."""

from __future__ import annotations

import pytest
import scenarios
from pydantic import ValidationError

from mcp_fawtara_om.models.invoice import OMInvoice
from mcp_fawtara_om.standards.pint_om import (
    TransactionType,
    decode_transaction_type,
    encode_transaction_type,
)


def test_defaults() -> None:
    invoice = OMInvoice.model_validate(scenarios.invoice())
    assert invoice.invoice_type_code_name == "10000000000000000000"
    assert invoice.currency_code == "OMR"
    assert invoice.profile.endswith("billing-1@om-1")


def test_transaction_type_round_trip() -> None:
    types = [TransactionType.FULL, TransactionType.EXPORT]
    code = encode_transaction_type(types)
    assert code == "10000010000000000000"
    assert decode_transaction_type(code) == types


@pytest.mark.parametrize("code", ["1", "0" * 20, "1" * 21, "0" * 19 + "1", "x" * 20])
def test_bad_transaction_type(code: str) -> None:
    with pytest.raises(ValueError):
        decode_transaction_type(code)


@pytest.mark.parametrize(
    "flag", ["third_party", "profit_margin", "profit_margin_self", "special_zone"]
)
def test_uncovered_cases_are_refused(flag: str) -> None:
    with pytest.raises(ValidationError, match="does not support"):
        OMInvoice.model_validate(scenarios.invoice(["full", flag]))


def test_om_vatin_is_checked() -> None:
    data = scenarios.invoice()
    data["seller"]["vat_id"] = "OM123"
    with pytest.raises(ValidationError, match="vat_id"):
        OMInvoice.model_validate(data)


def test_self_billed_type_needs_variant() -> None:
    with pytest.raises(ValidationError, match="selfbilling"):
        OMInvoice.model_validate(scenarios.invoice(invoice_type_code="389"))


def test_preceding_fields_need_reference() -> None:
    with pytest.raises(ValidationError, match="preceding_invoice_reference"):
        OMInvoice.model_validate(scenarios.invoice(preceding_invoice_uuid=scenarios.UUID_B))


def test_foreign_currency_needs_rate() -> None:
    data = scenarios.invoice(lines=[scenarios.line(category="Z")])
    data["currency_code"] = "USD"
    with pytest.raises(ValidationError, match="exchange_rate"):
        OMInvoice.model_validate(data)
