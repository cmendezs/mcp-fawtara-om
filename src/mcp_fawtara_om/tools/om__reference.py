"""Scope, mandate date, VATIN, code lists and transaction type of Oman Fawtara."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Annotated, Any, Literal

from mcp_einvoicing_core.genericode import parse_genericode
from mcp_einvoicing_core.models import TaxIdentifier
from mcp_einvoicing_core.rules_loader import RulesUnavailableError, rules_file, rules_folder

from mcp_fawtara_om.standards import pint_om
from mcp_fawtara_om.validators import schematron

PHASE_THRESHOLD_OMR = Decimal("5000000")
PHASE_1 = date(2027, 4, 1)
PHASE_2 = date(2027, 10, 1)

#: Code lists readable from the operator's billing rules folder.
_FILE_LISTS = {
    "exemption_reasons": "Aligned-TaxExemptionCodes",
    "zero_rate_reasons": "ZeroRating",
    "transaction_types": "transactiontype",
    "party_identifier_schemes": "BuyerSellerIdentifier",
    "credit_note_reasons": "IssuanceReason",
    "country_subdivisions": "CountrySubdivision",
    "item_types": "ItemType",
    "service_types": "ServiceType",
    "incoterms": "Incoterms",
    "isic": "ISIC",
    "payment_means": "UNCL4461",
    "units": "UNECERec20",
}
_BUILT_IN: dict[str, list[str]] = {
    "vat_categories": list(pint_om.VAT_CATEGORIES),
    "exemption_reasons": list(pint_om.EXEMPT_REASON_CODES),
    "zero_rate_reasons": list(pint_om.ZERO_RATE_REASON_CODES),
    "party_identifier_schemes": list(pint_om.PARTY_ID_SCHEMES),
    "transaction_types": [
        pint_om.encode_transaction_type([flag]) for flag in pint_om.TRANSACTION_BITS
    ],
}
_MAX_CODES = 200

CodeListName = Literal[
    "vat_categories",
    "exemption_reasons",
    "zero_rate_reasons",
    "transaction_types",
    "party_identifier_schemes",
    "credit_note_reasons",
    "country_subdivisions",
    "item_types",
    "service_types",
    "incoterms",
    "isic",
    "payment_means",
    "units",
]


async def om__get_scope() -> dict[str, Any]:
    """Describe who Oman e-invoicing covers and what this package does not do."""
    return {
        "covered_by_the_mandate": (
            "B2B, B2C and B2G supplies of VAT-registered persons, exports, and self-billed "
            "imports (Tax Authority FAQ, edition of 30 November 2026)."
        ),
        "network": (
            "Peppol-based, with one accredited service provider per taxpayer. The tax data "
            "document goes to the Tax Authority through the provider."
        ),
        "issue_deadline": "Within 15 days (Executive Regulations art. 143).",
        "this_package": {
            "does": "Builds, parses and validates PINT OM invoices offline.",
            "does_not": [
                "send invoices to a service provider or the Tax Authority",
                "build Tax Data Documents (it validates them)",
                "make the QR code (mandatory for B2C on the readable copy)",
                "build standard rated invoices in a currency other than OMR",
                *[f"support {text}" for text in pint_om.REFUSED_TRANSACTIONS.values()],
            ],
        },
    }


async def om__get_mandate_date(
    annual_supplies_omr: Annotated[
        str, "Annual taxable supplies in OMR, as a number, for example '6500000'"
    ],
) -> dict[str, Any]:
    """Return the date from which e-invoicing applies to a taxable person."""
    try:
        amount = Decimal(annual_supplies_omr)
    except InvalidOperation:
        return {"success": False, "error": "annual_supplies_omr is not a number."}
    if not amount.is_finite() or amount < 0:
        return {"success": False, "error": "annual_supplies_omr is zero or more."}
    first = amount > PHASE_THRESHOLD_OMR
    return {
        "success": True,
        "phase": 1 if first else 2,
        "applies_from": (PHASE_1 if first else PHASE_2).isoformat(),
        "rule": "Above OMR 5,000,000: 2027-04-01. Otherwise: 2027-10-01.",
        "source": "Tax Authority Decision 189/2026, article 3.",
        "note": (
            "The Tax Authority FAQ measures supplies made from 2026-04-01 to 2027-03-31, or "
            "expected from 2027-04-01 to 2028-03-31."
        ),
    }


async def om__validate_vatin(
    vatin: Annotated[str, "Oman VAT identification number, OM followed by 10 digits"],
) -> dict[str, Any]:
    """Check the format of an Oman VATIN. No checksum is defined and no register is queried."""
    valid, error = TaxIdentifier.validate_om_vatin(vatin)
    return {"valid": valid, "error": error or None, "checked": "format only"}


async def om__list_codes(
    code_list: Annotated[CodeListName, "Name of the code list"],
    search: Annotated[str | None, "Keep codes or names containing this text"] = None,
) -> dict[str, Any]:
    """List the codes of a PINT OM code list.

    Names are read from the billing rules folder
    (``OM_PINT_BILLING_ARTEFACTS_DIR``). Without it, only the code values this
    package knows are returned, with ``source: "built-in"``, or ``unavailable``.
    """
    source = "built-in"
    entries: list[dict[str, str | None]] = [
        {"code": code, "name": None} for code in _BUILT_IN.get(code_list, [])
    ]
    if code_list == "vat_categories":
        entries = [{"code": c, "name": n} for c, n in pint_om.VAT_CATEGORIES.items()]
    elif code_list in _FILE_LISTS:
        try:
            folder = rules_folder(schematron.BILLING_DIR_ENV)
            path = rules_file(
                folder,
                f"trn-invoice/codelist/{_FILE_LISTS[code_list]}.gc",
                schematron.BILLING_DIR_ENV,
            )
            parsed = parse_genericode(path.read_bytes())
            entries = [
                {"code": row.get("id") or row.get("code") or "", "name": row.get("name")}
                for row in parsed.rows
            ]
            source = schematron.BILLING_DIR_ENV
        except (RulesUnavailableError, OSError, ValueError) as exc:
            if not entries:
                return {"success": False, "engine": "unavailable", "error": str(exc)}
    if search:
        needle = search.casefold()
        entries = [e for e in entries if needle in f"{e['code']} {e['name'] or ''}".casefold()]
    return {
        "success": True,
        "code_list": code_list,
        "source": source,
        "total": len(entries),
        "codes": entries[:_MAX_CODES],
        "truncated": len(entries) > _MAX_CODES,
    }


async def om__decode_transaction_type(
    code: Annotated[str, "20 character transaction type, for example 10000010000000000000"],
) -> dict[str, Any]:
    """Name the flags of an Oman invoice transaction type (BTOM-001)."""
    try:
        flags = pint_om.decode_transaction_type(code)
    except ValueError as exc:
        return {"success": False, "error": str(exc)}
    full = pint_om.TransactionType.FULL in flags
    simplified = pint_om.TransactionType.SIMPLIFIED in flags
    return {
        "success": True,
        "flags": [flag.value for flag in flags],
        "exactly_one_of_full_or_simplified": full != simplified,
        "unsupported_by_this_package": [
            flag.value for flag in flags if flag in pint_om.REFUSED_TRANSACTIONS
        ],
    }
