"""UBL 2.1 serializer and parser for PINT OM (billing and self-billing).

Builds on core's ``EN16931ExtendedUBLSerializer`` and ``EN16931ExtendedUBLParser``
and adds what PINT OM needs and core does not model: goods or services and ISIC
identification, item gross price, the line VAT exemption reason and the seller
UUID.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from lxml import etree
from mcp_einvoicing_core import DocumentGenerationError
from mcp_einvoicing_core.en16931 import EN16931Invoice, EN16931LineItem
from mcp_einvoicing_core.wire_formats import (
    UBL_NSMAP,
    EN16931ExtendedUBLParser,
    EN16931ExtendedUBLSerializer,
)
from mcp_einvoicing_core.xml_utils import safe_fromstring

from mcp_fawtara_om.models.invoice import OMInvoice, OMInvoiceLine
from mcp_fawtara_om.standards.pint_om import (
    CREDIT_NOTE_TYPE_CODES,
    CURRENCY,
    CUSTOMIZATION_IDS,
)

_CAC = UBL_NSMAP["cac"]
_CBC = UBL_NSMAP["cbc"]
_NS = {"cac": _CAC, "cbc": _CBC}
_ITEM_PATH = "cac:Item/cac:"


def _q(local: str, ns: str = _CAC) -> str:
    return f"{{{ns}}}{local}"


def _el(local: str, ns: str = _CAC, text: str | None = None) -> etree._Element:
    element = etree.Element(_q(local, ns))
    if text is not None:
        element.text = text
    return element


def _child(parent: etree._Element, local: str, ns: str = _CAC, text: str | None = None) -> Any:
    element = _el(local, ns, text)
    parent.append(element)
    return element


def _plain(value: Decimal) -> str:
    return format(value.normalize(), "f") if value else "0"


class OMUBLSerializer(EN16931ExtendedUBLSerializer):
    """Serialize an ``OMInvoice`` to UBL 2.1 XML bytes."""

    _credit_note_type_codes = CREDIT_NOTE_TYPE_CODES
    _line_amount_decimals = 3
    _categories_without_rate = frozenset({"O", "E"})
    _allowance_categories_without_rate = frozenset({"O", "E"})
    _omit_zero_prepaid_amount = True
    _emit_item_price_extension = True

    def serialize(self, invoice: EN16931Invoice) -> bytes:
        root = self._build_root(invoice)
        # PINT forbids empty elements, for example an omitted post code.
        for element in list(root.iter())[::-1]:
            parent = element.getparent()
            if parent is not None and len(element) == 0 and not (element.text or "").strip():
                parent.remove(element)
        return self._to_bytes(root)

    def _build_root(self, invoice: EN16931Invoice) -> etree._Element:
        if not isinstance(invoice, OMInvoice):
            raise TypeError("OMUBLSerializer needs an OMInvoice.")
        self._refuse_foreign_standard_rated(invoice)
        root = super()._build_root(invoice)
        if invoice.seller_uuid:
            supplier = root.find(_q("AccountingSupplierParty"))
            assert supplier is not None  # noqa: S101 - core always writes it
            supplier.insert(0, _el("AdditionalAccountID", _CBC, invoice.seller_uuid))
        return root

    @staticmethod
    def _refuse_foreign_standard_rated(invoice: OMInvoice) -> None:
        """Refuse the one case that PINT OM 1.0.1 cannot express.

        IBR-066-OM asks for a standard rated VAT entry in OMR, and
        ALIGNED-IBRP-S-01-OM allows one standard rated entry per rate in the whole
        document, so the entry in the invoice currency would have to be left out.
        """
        standard = any(line.category == "S" for line in invoice.tax_lines) or any(
            item.tax_category == "S" for item in invoice.line_items
        )
        if invoice.currency_code != CURRENCY and standard:
            raise DocumentGenerationError(
                "Standard rated invoices in a currency other than OMR cannot be built: in "
                "PINT OM 1.0.1, rules IBR-066-OM and ALIGNED-IBRP-S-01-OM contradict each "
                "other for this case. Nothing was built."
            )

    def _build_line(
        self,
        parent: etree._Element,
        line: EN16931LineItem,
        currency: str,
        line_tag: str,
        is_credit_note: bool,
    ) -> None:
        assert isinstance(line, OMInvoiceLine)  # noqa: S101 - guaranteed by OMInvoice
        super()._build_line(parent, line, currency, line_tag, is_credit_note)
        element = parent[-1]
        # A line allowance or charge has no VAT category of its own.
        for allowance in element.findall(_q("AllowanceCharge")):
            category = allowance.find(_q("TaxCategory"))
            if category is not None:
                allowance.remove(category)
        scheme = element.find("cac:Item/cac:ClassifiedTaxCategory/cac:TaxScheme", _NS)
        assert scheme is not None  # noqa: S101
        for tag, value in (
            ("TaxExemptionReasonCode", line.exemption_reason_code),
            ("TaxExemptionReason", line.exemption_reason),
        ):
            if value:
                scheme.addprevious(_el(tag, _CBC, value))
        if line.gross_unit_price is not None:
            self._add_gross_price(element, line, currency)

    @staticmethod
    def _add_gross_price(element: etree._Element, line: OMInvoiceLine, currency: str) -> None:
        price = element.find(_q("Price"))
        assert price is not None and line.gross_unit_price is not None  # noqa: S101
        if price.find(_q("BaseQuantity", _CBC)) is None:
            quantity = _child(price, "BaseQuantity", _CBC, _plain(line.unit_price_base_quantity))
            quantity.set("unitCode", line.unit_code)
        discount = _child(price, "AllowanceCharge")
        _child(discount, "ChargeIndicator", _CBC, "false")
        for tag, amount in (
            ("Amount", line.gross_unit_price - line.unit_price),
            ("BaseAmount", line.gross_unit_price),
        ):
            _child(discount, tag, _CBC, _plain(amount)).set("currencyID", currency)

    def _complete_line(self, element: etree._Element, line: Any, invoice: Any) -> None:
        super()._complete_line(element, line, invoice)
        if line.isic_code:
            identification = _el("AdditionalItemIdentification")
            _child(identification, "ID", _CBC, line.isic_code).set("schemeName", "CC")
            self._add_to_item(element, identification)
        if line.item_type:
            reference = _el("ItemSpecificationDocumentReference")
            code = line.service_type_code or "00000000"
            _child(reference, "ID", _CBC, code).set("schemeName", "MP")
            _child(reference, "DocumentTypeCode", _CBC, line.item_type)
            self._add_to_item(element, reference)


class OMUBLParser(EN16931ExtendedUBLParser):
    """Parse PINT OM UBL 2.1 into an ``OMInvoice``."""

    _invoice_model = OMInvoice
    _read_pint_details = True

    def parse(self, xml_bytes: bytes) -> OMInvoice:
        root = safe_fromstring(xml_bytes)
        if root.find("cac:AccountingSupplierParty/cac:Party/cac:AgentParty", _NS) is not None:
            raise ValueError("This version does not support third-party invoices.")
        invoice = super()._extract(root)
        assert isinstance(invoice, OMInvoice)  # noqa: S101
        return invoice

    def _read_pint_line(self, data: dict[str, Any], line: etree._Element) -> None:
        super()._read_pint_line(data, line)

        def text(path: str) -> str | None:
            return (line.findtext(path, namespaces=_NS) or "").strip() or None

        mp = _ITEM_PATH + "ItemSpecificationDocumentReference"
        data["item_type"] = text(f"{mp}/cbc:DocumentTypeCode")
        data["service_type_code"] = text(f"{mp}/cbc:ID[@schemeName='MP']")
        data["isic_code"] = text(
            f"{_ITEM_PATH}AdditionalItemIdentification/cbc:ID[@schemeName='CC']"
        )
        data["exemption_reason_code"] = text(
            f"{_ITEM_PATH}ClassifiedTaxCategory/cbc:TaxExemptionReasonCode"
        )
        data["exemption_reason"] = text(f"{_ITEM_PATH}ClassifiedTaxCategory/cbc:TaxExemptionReason")
        data["gross_unit_price"] = text("cac:Price/cac:AllowanceCharge/cbc:BaseAmount")
        for allowance, element in zip(
            data["line_allowances"], line.findall("cac:AllowanceCharge", _NS), strict=True
        ):
            if element.find("cac:TaxCategory", _NS) is None:
                allowance["tax_category"], allowance["tax_rate"] = "", Decimal("0")

    def _read_pint_invoice(self, data: dict[str, Any], root: etree._Element) -> None:
        super()._read_pint_invoice(data, root)
        data["variant"] = next(
            (name for name, urn in CUSTOMIZATION_IDS.items() if urn == data["profile"]), None
        )
        data["seller_uuid"] = (
            root.findtext("cac:AccountingSupplierParty/cbc:AdditionalAccountID", namespaces=_NS)
            or ""
        ).strip() or None
        data["transaction_types"] = []
        if data["variant"] is None:
            raise ValueError("CustomizationID is not a PINT OM identifier.")
