"""Build and parse PINT OM invoices."""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from lxml import etree
from mcp_einvoicing_core import DocumentGenerationError
from mcp_einvoicing_core.input_check import find_unknown_fields

from mcp_fawtara_om.models.invoice import OMInvoice, OMVariant
from mcp_fawtara_om.standards.pint_om import CUSTOMIZATION_IDS, PROFILE_IDS
from mcp_fawtara_om.wire_formats import OMUBLParser, OMUBLSerializer


def derive_uuid(data: dict[str, Any]) -> str:
    """Return a version 5 UUID made from the seller, number and date of *data*.

    The supplied Oman documents require a version 5 UUID and give no namespace or
    name for it, so this choice is this package's own.
    """
    seller = data.get("seller")
    seller_key = seller.get("vat_id") or seller.get("name") if isinstance(seller, dict) else None
    name = f"{seller_key}|{data.get('invoice_number')}|{data.get('invoice_date')}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"urn:mcp-fawtara-om:{name}"))


def build(invoice_data: dict[str, Any], variant: OMVariant) -> dict[str, Any]:
    """Return the XML and identifiers of the invoice described by *invoice_data*."""
    data = {**invoice_data, "variant": variant}
    unknown = find_unknown_fields(OMInvoice, data)
    if unknown:
        raise DocumentGenerationError(
            "Unknown fields, nothing generated: " + ", ".join(str(field) for field in unknown)
        )
    generated = not data.get("document_uuid")
    if generated:
        data["document_uuid"] = derive_uuid(data)
    try:
        invoice = OMInvoice.model_validate(data)
        xml = OMUBLSerializer().serialize(invoice).decode("utf-8")
    except DocumentGenerationError:
        raise
    except Exception as exc:
        raise DocumentGenerationError(str(exc)) from exc
    return {
        "xml": xml,
        "customization_id": CUSTOMIZATION_IDS[variant],
        "profile_id": PROFILE_IDS[variant],
        "transaction_type": invoice.invoice_type_code_name,
        "document_uuid": invoice.document_uuid,
        "uuid_generated": generated,
    }


async def om__build_invoice(
    invoice_data: Annotated[dict[str, Any], "Invoice fields matching the OMInvoice schema"],
) -> dict[str, Any]:
    """Build a PINT OM billing invoice, credit note or debit note (UBL 2.1).

    Type codes 381 and 261 give a ``CreditNote``. Refuses third-party, profit
    margin and special zone cases. No QR code and no Tax Data Document is made.
    Building does not run the rules: call ``om__validate_invoice`` on the result.
    """
    return build(invoice_data, "billing")


async def om__build_self_billed_invoice(
    invoice_data: Annotated[dict[str, Any], "Invoice fields matching the OMInvoice schema"],
) -> dict[str, Any]:
    """Build a PINT OM self-billed invoice (389) or self-billed credit note (261).

    The buyer issues it on behalf of the seller. Refuses the same cases as
    ``om__build_invoice``.
    """
    return build(invoice_data, "selfbilling")


async def om__parse_invoice(
    xml_content: Annotated[str, "Raw PINT OM UBL 2.1 invoice or credit note"],
) -> dict[str, Any]:
    """Parse a PINT OM invoice or credit note into structured data.

    Returns the fields this package models; other elements are not returned.
    Use ``om__validate_invoice`` for conformance.
    """
    try:
        invoice = OMUBLParser().parse(xml_content.encode("utf-8"))
    except etree.XMLSyntaxError as exc:
        return {"success": False, "error": f"XML parse error: {exc}"}
    except Exception as exc:  # parse and validation errors are reported, not raised
        return {"success": False, "error": f"{type(exc).__name__}: {exc}"}
    return {"success": True, "invoice": invoice.model_dump(mode="json")}
