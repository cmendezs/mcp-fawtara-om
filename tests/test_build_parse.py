"""Building and parsing without the official rules."""

from __future__ import annotations

from decimal import Decimal

import pytest
import scenarios
from lxml import etree
from mcp_einvoicing_core import DocumentGenerationError

from mcp_fawtara_om.tools.om__build import build, om__parse_invoice
from mcp_fawtara_om.wire_formats import OMUBLParser, OMUBLSerializer

NS = {
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
}
ALL = [(n, m, "billing") for n, m in scenarios.BILLING.items()] + [
    (n, m, "selfbilling") for n, m in scenarios.SELF_BILLED.items()
]


@pytest.mark.parametrize(("name", "make", "variant"), ALL, ids=[a[0] for a in ALL])
def test_round_trip(name: str, make, variant: str) -> None:
    xml = build(make(), variant)["xml"].encode()  # type: ignore[arg-type]
    assert OMUBLSerializer().serialize(OMUBLParser().parse(xml)) == xml


def test_three_decimals_survive() -> None:
    xml = build(scenarios.BILLING["three_decimals"](), "billing")["xml"].encode()
    root = etree.fromstring(xml)
    line = root.find("cac:InvoiceLine", NS)
    assert line.findtext("cbc:LineExtensionAmount", namespaces=NS) == "0.375"
    total = root.find("cac:LegalMonetaryTotal/cbc:LineExtensionAmount", NS)
    assert total.text == "0.38"
    parsed = OMUBLParser().parse(xml)
    assert parsed.line_items[0].line_net_amount == Decimal("0.375")
    assert parsed.line_items[0].unit_price == Decimal("0.125")


def test_exempt_line_has_no_rate() -> None:
    xml = build(scenarios.BILLING["mixed_categories"](), "billing")["xml"]
    root = etree.fromstring(xml.encode())
    exempt = [
        c
        for c in root.iterfind(".//cac:ClassifiedTaxCategory", NS)
        if c.findtext("cbc:ID", namespaces=NS) == "E"
    ]
    assert exempt and exempt[0].find("cbc:Percent", NS) is None


def test_uuid_is_derived_and_stable() -> None:
    data = scenarios.invoice()
    del data["document_uuid"]
    first, second = build(data, "billing"), build(data, "billing")
    assert first["uuid_generated"] and first["document_uuid"] == second["document_uuid"]
    assert first["document_uuid"][14] == "5"


def test_unknown_field_is_refused() -> None:
    data = scenarios.invoice()
    data["line_items"][0]["discont"] = "1"
    with pytest.raises(DocumentGenerationError, match="Unknown fields"):
        build(data, "billing")


def test_standard_rated_foreign_currency_is_refused() -> None:
    data = scenarios.invoice(currency_code="USD", exchange_rate="0.3845")
    with pytest.raises(DocumentGenerationError, match="IBR-066-OM"):
        build(data, "billing")


async def test_third_party_document_is_refused() -> None:
    xml = build(scenarios.invoice(), "billing")["xml"].replace(
        "</cac:Contact>", "</cac:Contact><cac:AgentParty/>", 1
    )
    result = await om__parse_invoice(xml)
    assert result["success"] is False and "third-party" in result["error"]


async def test_parse_reports_bad_xml() -> None:
    assert (await om__parse_invoice("<x"))["success"] is False
