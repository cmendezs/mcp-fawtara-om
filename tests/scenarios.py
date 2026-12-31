"""Synthetic invoices, one per scenario this package builds. All data is invented."""

from __future__ import annotations

from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

SELLER_VATIN = "OM1100000001"
BUYER_VATIN = "OM1100000002"
DATE = "2026-12-01"
UUID_A = "02de16f6-2395-59ba-89c4-6de86caf661a"
UUID_B = "87f12c76-1bd9-54b7-83c3-a344d2edea02"


def address(country: str = "OM") -> dict[str, str]:
    return {
        "line_one": "Way 100, Building 1",
        "line_two": "Al Khuwair",
        "line_three": "P.O. Box 100",
        "city": "Muscat",
        "postcode": "100",
        "country_code": country,
    }


def party(name: str, vatin: str | None, endpoint: str, country: str = "OM") -> dict[str, Any]:
    data: dict[str, Any] = {
        "name": name,
        "address": address(country),
        "vat_id": vatin,
        "electronic_address": endpoint,
        "electronic_address_scheme": "0248",
        "contact_name": "Accounts",
        "contact_phone": "+96824000000",
        "contact_email": "accounts@example.om",
    }
    return data


def line(
    line_id: str = "1",
    quantity: str = "2",
    price: str = "100",
    category: str = "S",
    **extra: Any,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "line_id": line_id,
        "name": "Water pump",
        "description": "Water pump",
        "quantity": quantity,
        "unit_code": "H87",
        "unit_price": price,
        "line_net_amount": str(Decimal(quantity) * Decimal(price)),
        "tax_category": category,
        "tax_rate": "5" if category == "S" else "0",
        "item_type": "G",
        "isic_code": "000000",
        "classifications": [{"code": "010121100001", "list_id": "HS"}],
    }
    if category == "E":
        data["exemption_reason_code"] = "VATEX-OM-03"
    if category == "Z":
        data["exemption_reason_code"] = "VATZR-OM-01"
    data.update(extra)
    return data


def _round(value: Decimal, places: str = "0.01") -> Decimal:
    return value.quantize(Decimal(places), rounding=ROUND_HALF_UP)


def totals(data: dict[str, Any]) -> dict[str, Any]:
    """Add the VAT breakdown and document totals computed from lines and allowances."""
    lines = data["line_items"]
    allowances = data.get("allowances_charges", [])
    line_sum = sum((Decimal(x["line_net_amount"]) for x in lines), Decimal(0))
    off = sum((Decimal(a["amount"]) for a in allowances if not a["is_charge"]), Decimal(0))
    on = sum((Decimal(a["amount"]) for a in allowances if a["is_charge"]), Decimal(0))
    breakdown: dict[str, list[Any]] = {}
    for item in lines:
        group = breakdown.setdefault(
            item["tax_category"], [Decimal(0), item["tax_rate"], item.get("exemption_reason_code")]
        )
        group[0] += Decimal(item["line_net_amount"])
    for a in allowances:
        sign = 1 if a["is_charge"] else -1
        breakdown[a["tax_category"]][0] += sign * Decimal(a["amount"])
    tax_lines = []
    for category, (base, rate, reason) in breakdown.items():
        entry = {
            "category": category,
            "rate": rate,
            "taxable_amount": str(_round(base)),
            "tax_amount": str(_round(base * Decimal(rate) / 100)),
        }
        if reason:
            entry["exemption_reason_code"] = reason
        tax_lines.append(entry)
    vat = sum((Decimal(t["tax_amount"]) for t in tax_lines), Decimal(0))
    exclusive = _round(line_sum - off + on)
    prepaid = Decimal(data.get("prepaid_amount", "0"))
    data.update(
        sum_of_line_net_amounts=str(_round(line_sum)),
        allowances_total=str(_round(off)),
        charges_total=str(_round(on)),
        tax_exclusive_amount=str(exclusive),
        tax_total=str(vat),
        tax_inclusive_amount=str(exclusive + vat),
        amount_due=str(exclusive + vat - prepaid),
        tax_lines=tax_lines,
    )
    if data.get("currency_code", "OMR") != "OMR":
        data["tax_total_in_accounting_currency"] = str(_round(vat * Decimal(data["exchange_rate"])))
    return data


def invoice(
    transaction_types: list[str] | None = None,
    lines: list[dict[str, Any]] | None = None,
    **extra: Any,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "invoice_number": "INV-1",
        "document_uuid": UUID_A,
        "invoice_date": DATE,
        "issue_time": "10:30:00",
        "due_date": DATE,
        "transaction_types": transaction_types or ["full"],
        "seller": party("Seller LLC", SELLER_VATIN, "1100000001"),
        "buyer": party("Buyer LLC", BUYER_VATIN, "1100000002"),
        "payment_means": {"type_code": "10"},
        "line_items": lines or [line()],
    }
    data.update(extra)
    return totals(data)


_PERIOD = {"billing_period_start": "2026-11-01", "billing_period_end": "2026-11-30"}
_LINE_PERIOD = {"period_start": "2026-11-01", "period_end": "2026-11-30"}
_CORRECTION = {
    "preceding_invoice_reference": "INV-0",
    "preceding_invoice_date": "2026-11-20",
    "preceding_invoice_uuid": UUID_B,
    "preceding_invoice_status_code": "VAL",
}
_ATTACHMENT = {"id": "EXP-1", "uuid": UUID_B, "description": "Export evidence"}
_DELIVER_HOME = {"address": {**address(), "region": "Muscat", "country_subentity_code": "MO"}}


def _export() -> dict[str, Any]:
    buyer = party("Importer FZE", None, "1100000002", "AE")
    buyer["identifiers"] = [{"id": "AE-100", "scheme_name": "OTHID"}]
    return invoice(
        ["full", "export"],
        [line(category="Z")],
        buyer=buyer,
        delivery={"address": address("AE")},
        attachments=[_ATTACHMENT],
    )


def _import_rcm() -> dict[str, Any]:
    seller = party("Software Inc", None, "1100000001", "GB")
    seller["identifiers"] = [{"id": "GB-100", "scheme_name": "OTHID"}]
    return invoice(
        ["full", "import_rcm"],
        [line(item_type="S", service_type_code="81000000", classifications=[])],
        seller=seller,
    )


def _import_goods() -> dict[str, Any]:
    seller = party("Exporter GmbH", None, "1100000001", "DE")
    seller["identifiers"] = [{"id": "DE-100", "scheme_name": "OTHID"}]
    buyer = party("Buyer LLC", BUYER_VATIN, "1100000002")
    buyer["identifiers"] = [{"id": "C-100", "scheme_name": "ICID"}]
    return invoice(
        ["full", "import_goods"],
        [line(origin_country_code="DE")],
        seller=seller,
        buyer=buyer,
        delivery={
            "terms_id": "CIF",
            "shipment_id": "DECL-1",
            "shipment_delivery_date": DATE,
        },
    )


def _allowances() -> dict[str, Any]:
    first = line(
        "1",
        line_net_amount="190",
        line_allowances=[{"is_charge": False, "amount": "10", "reason_code": "95"}],
    )
    second = line("2", category="E")
    return invoice(
        lines=[first, second],
        allowances_charges=[
            {
                "is_charge": False,
                "amount": "5",
                "reason_code": "95",
                "tax_category": "S",
                "tax_rate": "5",
            },
            {
                "is_charge": True,
                "amount": "3",
                "reason_code": "FC",
                "tax_category": "E",
                "tax_rate": "0",
                "exemption_reason_code": "VATEX-OM-03",
            },
        ],
    )


def _prepayment_final() -> dict[str, Any]:
    return invoice(
        prepaid_amount="50",
        attachments=[{"id": "PRE-1", "uuid": UUID_B, "document_type_code": "PDR"}],
    )


def _foreign_currency() -> dict[str, Any]:
    return invoice(
        lines=[line("1", category="Z"), line("2", category="E")],
        currency_code="USD",
        exchange_rate="0.3845",
    )


def _three_decimals() -> dict[str, Any]:
    return invoice(lines=[line(quantity="3", price="0.125", line_net_amount="0.375")])


def _placeholder_buyer() -> dict[str, Any]:
    buyer = party("Walk-in customer", None, "997770000099")
    return invoice(["simplified"], buyer=buyer, seller_uuid=UUID_B)


BILLING: dict[str, Callable[[], dict[str, Any]]] = {
    "standard": invoice,
    "mixed_categories": lambda: invoice(
        lines=[line("1"), line("2", category="Z"), line("3", category="E")]
    ),
    "not_subject": lambda: invoice(lines=[line(category="O")]),
    "simplified": lambda: invoice(["simplified"]),
    "placeholder_buyer": _placeholder_buyer,
    "summary": lambda: invoice(["full", "summary"], [line(**_LINE_PERIOD)], **_PERIOD),
    "continuous": lambda: invoice(["full", "continuous"], **_PERIOD),
    "export": _export,
    "deemed": lambda: invoice(["full", "deemed"]),
    "import_rcm": _import_rcm,
    "import_goods": _import_goods,
    "ecommerce": lambda: invoice(["full", "ecommerce"], delivery=_DELIVER_HOME),
    "prepayment": lambda: invoice(["full", "prepayment"]),
    "prepayment_final": _prepayment_final,
    "allowances": _allowances,
    "foreign_currency": _foreign_currency,
    "three_decimals": _three_decimals,
    "credit_note": lambda: invoice(invoice_type_code="381", **_CORRECTION),
    "debit_note": lambda: invoice(invoice_type_code="383", **_CORRECTION),
}

SELF_BILLED: dict[str, Callable[[], dict[str, Any]]] = {
    "self_billed": invoice,
    "self_billed_credit_note": lambda: invoice(invoice_type_code="261", **_CORRECTION),
}
