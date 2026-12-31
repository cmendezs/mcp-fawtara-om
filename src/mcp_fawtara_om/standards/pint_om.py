"""PINT OM 1.0.1 identifiers, transaction type bits and built-in code values.

The code lists themselves belong to OpenPeppol and are not shipped. Names and
descriptions are read from the operator's rules folder; only the code values
that this package writes or checks are stated here.
"""

from __future__ import annotations

from decimal import Decimal
from enum import StrEnum

#: PINT OM release the serializer and the tests are built against.
PINT_OM_VERSION = "1.0.1"

CUSTOMIZATION_IDS = {
    "billing": "urn:peppol:pint:billing-1@om-1",
    "selfbilling": "urn:peppol:pint:selfbilling-1@om-1",
}
PROFILE_IDS = {
    "billing": "urn:peppol:bis:billing",
    "selfbilling": "urn:peppol:bis:selfbilling",
}
TDD_NAMESPACE = "urn:peppol:schema:om-taxdata:1.0"

#: Peppol participant scheme used for Oman electronic addresses.
PARTICIPANT_SCHEME = "0248"
#: Buyer electronic address that makes the seller UUID mandatory (IBR-173-OM).
BUYER_PLACEHOLDER_ENDPOINT = "997770000099"

CURRENCY = "OMR"
STANDARD_VAT_RATE = Decimal("5")

VAT_CATEGORIES = {
    "S": "Standard rated (5%)",
    "Z": "Zero rated",
    "E": "Exempt",
    "O": "Not subject to VAT",
}
EXEMPT_REASON_CODES = tuple(f"VATEX-OM-{n:02d}" for n in range(1, 13))
ZERO_RATE_REASON_CODES = tuple(f"VATZR-OM-{n:02d}" for n in range(1, 17))

CREDIT_NOTE_TYPE_CODES = frozenset({"381", "261"})
SELF_BILLED_TYPE_CODES = frozenset({"389", "261"})

PARTY_ID_SCHEMES = ("CR", "TIN", "CID", "PASNUM", "OTHID", "ICID", "SZLN")


class TransactionType(StrEnum):
    """One flag of the Oman invoice transaction type (BTOM-001)."""

    FULL = "full"
    SIMPLIFIED = "simplified"
    SELF_BILLED = "self_billed"
    THIRD_PARTY = "third_party"
    SUMMARY = "summary"
    CONTINUOUS = "continuous"
    EXPORT = "export"
    DEEMED = "deemed"
    IMPORT_RCM = "import_rcm"
    PROFIT_MARGIN = "profit_margin"
    PROFIT_MARGIN_SELF = "profit_margin_self"
    ECOMMERCE = "ecommerce"
    IMPORT_GOODS = "import_goods"
    SPECIAL_ZONE = "special_zone"
    PREPAYMENT = "prepayment"


#: Bit order of BTOM-001: position 1 first. Positions 16 to 20 are reserved.
TRANSACTION_BITS = tuple(TransactionType)
TRANSACTION_CODE_LENGTH = 20

#: Cases this version does not build or parse.
REFUSED_TRANSACTIONS = {
    TransactionType.THIRD_PARTY: "third-party invoices",
    TransactionType.PROFIT_MARGIN: "profit margin invoices",
    TransactionType.PROFIT_MARGIN_SELF: "profit margin self-invoices",
    TransactionType.SPECIAL_ZONE: "special zone supplies",
}


def encode_transaction_type(types: list[TransactionType]) -> str:
    """Return the 20 character bitmap of *types*."""
    chosen = set(types)
    bits = "".join("1" if flag in chosen else "0" for flag in TRANSACTION_BITS)
    return bits.ljust(TRANSACTION_CODE_LENGTH, "0")


def decode_transaction_type(code: str) -> list[TransactionType]:
    """Return the flags set in the bitmap *code*.

    Raises:
        ValueError: The code is not 20 characters of 0 and 1, sets no flag, or
            sets a reserved position.
    """
    if len(code) != TRANSACTION_CODE_LENGTH or set(code) - {"0", "1"}:
        raise ValueError("The transaction type is a string of 20 characters, each 0 or 1.")
    if "1" in code[len(TRANSACTION_BITS) :]:
        raise ValueError("Positions 16 to 20 of the transaction type are reserved.")
    flags = [flag for flag, bit in zip(TRANSACTION_BITS, code, strict=False) if bit == "1"]
    if not flags:
        raise ValueError("The transaction type sets no flag.")
    return flags
