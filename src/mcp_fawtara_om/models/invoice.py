"""Oman invoice models: PINT OM billing and self-billing.

``OMInvoice`` extends core's ``EN16931PintInvoice``, itself an
``EN16931Invoice``. The PINT OM business rules are not implemented here: they run
from the operator's rules folder. The model only refuses input it cannot write,
cases this version does not cover, and values that no rule set would accept.
"""

from __future__ import annotations

from decimal import Decimal
from enum import StrEnum
from typing import Any, ClassVar, Literal

from mcp_einvoicing_core.en16931 import (
    EN16931AllowanceCharge,
    EN16931ExtendedAddress,
    EN16931ExtendedParty,
    EN16931PintAllowanceCharge,
    EN16931PintInvoice,
    EN16931PintLineItem,
)
from mcp_einvoicing_core.models import TaxIdentifier
from pydantic import Field, model_validator

from mcp_fawtara_om.standards.pint_om import (
    CREDIT_NOTE_TYPE_CODES,
    CURRENCY,
    CUSTOMIZATION_IDS,
    PROFILE_IDS,
    REFUSED_TRANSACTIONS,
    SELF_BILLED_TYPE_CODES,
    STANDARD_VAT_RATE,
    TransactionType,
    decode_transaction_type,
    encode_transaction_type,
)

OMVariant = Literal["billing", "selfbilling"]


class OMVatCategory(StrEnum):
    """VAT category codes PINT OM accepts."""

    STANDARD = "S"
    ZERO_RATED = "Z"
    EXEMPT = "E"
    NOT_SUBJECT = "O"


class OMAddress(EN16931ExtendedAddress):
    """Postal address. A foreign party may have no postcode, which is then left out."""

    postcode: str = Field("", description="Post code (BT-38 / BT-53)")


class OMParty(EN16931ExtendedParty):
    """Seller or buyer. A VAT number of a party in Oman is ``OM`` and 10 digits."""

    address: OMAddress

    @model_validator(mode="after")
    def _check_om_vatin(self) -> OMParty:
        if self.vat_id and self.address.country_code == "OM":
            ok, error = TaxIdentifier.validate_om_vatin(self.vat_id)
            if not ok:
                raise ValueError(f"vat_id: {error}")
        return self


class OMAllowanceCharge(EN16931PintAllowanceCharge):
    """Document level allowance or charge."""


class OMLineAllowanceCharge(EN16931AllowanceCharge):
    """Line allowance or charge. It takes the VAT category of its line."""

    tax_category: str = ""
    tax_rate: Decimal = Decimal("0")


class OMInvoiceLine(EN16931PintLineItem):
    """PINT OM invoice line."""

    tax_category: OMVatCategory = OMVatCategory.STANDARD
    line_allowances: list[OMLineAllowanceCharge] = Field(default_factory=list)  # type: ignore[assignment]
    item_type: Literal["G", "S"] | None = Field(
        None, description="Goods or services identification (BTOM-019)"
    )
    service_type_code: str | None = Field(
        None,
        pattern=r"^\d{8}$",
        description=(
            "Service type classification written beside item_type. Defaults to 00000000 "
            "for goods; required for services."
        ),
    )
    isic_code: str | None = Field(
        None, pattern=r"^\d{6}$", description="ISIC industrial classification (BTOM-033)"
    )
    gross_unit_price: Decimal | None = Field(
        None, ge=Decimal("0"), description="Item gross price (BT-148), when there is a discount"
    )
    exemption_reason_code: str | None = Field(
        None, description="VATEX-OM or VATZR-OM code of the line, for E and Z"
    )
    exemption_reason: str | None = Field(None, description="VAT exemption reason text of the line")

    @model_validator(mode="after")
    def _check_line(self) -> OMInvoiceLine:
        category = self.tax_category
        if category == OMVatCategory.STANDARD and self.tax_rate != STANDARD_VAT_RATE:
            raise ValueError(f"A standard rated line carries tax_rate {STANDARD_VAT_RATE}.")
        if category != OMVatCategory.STANDARD and self.tax_rate != 0:
            raise ValueError(f"A line of category {category.value} carries tax_rate 0.")
        for allowance in self.line_allowances:
            if allowance.tax_category not in ("", category.value) or allowance.tax_rate not in (
                Decimal("0"),
                self.tax_rate,
            ):
                raise ValueError(
                    "A line allowance or charge takes the VAT category and rate of its line."
                )
        if self.item_type == "S" and not self.service_type_code:
            raise ValueError("A service line needs service_type_code.")
        if self.service_type_code and not self.item_type:
            raise ValueError("service_type_code needs item_type.")
        if self.gross_unit_price is not None and self.gross_unit_price < self.unit_price:
            raise ValueError("gross_unit_price (BT-148) cannot be below unit_price (BT-146).")
        return self


class OMInvoice(EN16931PintInvoice):
    """Oman e-invoice, PINT OM billing or self-billing profile.

    ``invoice_type_code_name`` is the 20 character transaction type (BTOM-001).
    Give it, or give ``transaction_types``; the model keeps both in step.
    """

    _allowed_profiles: ClassVar[frozenset[str]] = frozenset(CUSTOMIZATION_IDS.values())

    variant: OMVariant = "billing"
    transaction_types: list[TransactionType] = Field(default_factory=list)
    seller: OMParty
    buyer: OMParty
    line_items: list[OMInvoiceLine]  # type: ignore[assignment]
    allowances_charges: list[OMAllowanceCharge] = Field(default_factory=list)  # type: ignore[assignment]
    currency_code: str = CURRENCY
    seller_uuid: str | None = Field(
        None,
        description=(
            "Seller UUID (BTOM-004), cac:AccountingSupplierParty/cbc:AdditionalAccountID, "
            "required when the buyer electronic address is 997770000099"
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _apply_defaults(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        data = dict(data)
        variant = data.get("variant") or "billing"
        if variant not in CUSTOMIZATION_IDS:
            return data
        data["variant"] = variant
        data.setdefault("profile", CUSTOMIZATION_IDS[variant])
        data.setdefault("business_process", PROFILE_IDS[variant])
        data.setdefault("invoice_type_code", "389" if variant == "selfbilling" else "380")

        name = data.get("invoice_type_code_name")
        types = [TransactionType(t) for t in data.get("transaction_types") or []]
        if name:
            decoded = decode_transaction_type(name)
            if types and set(types) != set(decoded):
                raise ValueError("invoice_type_code_name and transaction_types disagree.")
            types = decoded
        else:
            if TransactionType.SIMPLIFIED not in types and TransactionType.FULL not in types:
                types.insert(0, TransactionType.FULL)
            if variant == "selfbilling" and TransactionType.SELF_BILLED not in types:
                types.append(TransactionType.SELF_BILLED)
            data["invoice_type_code_name"] = encode_transaction_type(types)
        data["transaction_types"] = types

        if (data.get("currency_code") or CURRENCY).upper() != CURRENCY:
            data.setdefault("vat_accounting_currency_code", CURRENCY)
        return data

    @model_validator(mode="after")
    def _refuse_uncovered_cases(self) -> OMInvoice:
        refused = [
            text for flag, text in REFUSED_TRANSACTIONS.items() if flag in self.transaction_types
        ]
        if refused:
            raise ValueError(
                f"This version does not support {', '.join(refused)}. Nothing was built or read."
            )
        return self

    @model_validator(mode="after")
    def _check_variant(self) -> OMInvoice:
        self_billed = TransactionType.SELF_BILLED in self.transaction_types
        type_is_self_billed = self.invoice_type_code in SELF_BILLED_TYPE_CODES
        if self.variant == "selfbilling" and not (self_billed and type_is_self_billed):
            raise ValueError(
                "A self-billed document uses type 389 or 261 and the self_billed flag."
            )
        # An official billing sample (debit note) carries the self_billed flag, so
        # only the two self-billed type codes are tied to the self-billing profile.
        if self.variant == "billing" and type_is_self_billed:
            raise ValueError("Types 389 and 261 need variant selfbilling.")
        if self.profile != CUSTOMIZATION_IDS[self.variant]:
            raise ValueError("profile does not match variant.")
        return self

    @model_validator(mode="after")
    def _check_required_for_writing(self) -> OMInvoice:
        if not self.document_uuid:
            raise ValueError("document_uuid is mandatory (BTOM-002).")
        if self.issue_time is None:
            raise ValueError("issue_time is mandatory in PINT OM.")
        foreign = self.currency_code != CURRENCY
        if foreign and (
            self.exchange_rate is None or self.tax_total_in_accounting_currency is None
        ):
            raise ValueError(
                "An invoice not in OMR needs exchange_rate (BTOM-003) and "
                "tax_total_in_accounting_currency (BT-111, the VAT total in OMR)."
            )
        if foreign and self.vat_accounting_currency_code != CURRENCY:
            raise ValueError("vat_accounting_currency_code is OMR.")
        if not foreign and (self.exchange_rate or self.vat_accounting_currency_code):
            raise ValueError("An OMR invoice carries no exchange rate or accounting currency.")
        return self

    @model_validator(mode="after")
    def _refuse_dropped_fields(self) -> OMInvoice:
        """Refuse values the XML writer would leave out without a word."""
        if not self.preceding_invoice_reference and (
            self.preceding_invoice_uuid
            or self.preceding_invoice_status_code
            or self.preceding_invoice_date
        ):
            raise ValueError("The preceding invoice fields need preceding_invoice_reference.")
        if self.tax_representative is not None:
            written = {"name", "address", "vat_id"}
            extra = [
                name
                for name, value in self.tax_representative
                if name not in written and value not in (None, [])
            ]
            if extra:
                raise ValueError(
                    f"tax_representative carries name, address and vat_id only, not {extra}."
                )
        if self.invoice_type_code in CREDIT_NOTE_TYPE_CODES and self.tax_point_date_code:
            raise ValueError("A credit note has no tax point date code.")
        return self
