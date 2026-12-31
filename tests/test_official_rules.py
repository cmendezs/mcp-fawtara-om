"""The official PINT OM and TDD rules. Skipped unless the folders are configured."""

from __future__ import annotations

from pathlib import Path

import pytest
import scenarios
from conftest import rules_dir
from lxml import etree

from mcp_fawtara_om.tools.om__build import build
from mcp_fawtara_om.tools.om__reference import om__list_codes
from mcp_fawtara_om.tools.om__validate import validate_invoice_xml, validate_tdd_xml
from mcp_fawtara_om.wire_formats import OMUBLParser, OMUBLSerializer

pytest.importorskip("saxonche")

ALL = [(n, m, "billing") for n, m in scenarios.BILLING.items()] + [
    (n, m, "selfbilling") for n, m in scenarios.SELF_BILLED.items()
]


@pytest.mark.parametrize(("name", "make", "variant"), ALL, ids=[a[0] for a in ALL])
def test_generated_invoice_passes(name: str, make, variant: str) -> None:
    rules_dir(
        "OM_PINT_SELFBILLING_ARTEFACTS_DIR"
        if variant == "selfbilling"
        else "OM_PINT_BILLING_ARTEFACTS_DIR"
    )
    result = validate_invoice_xml(build(make(), variant)["xml"].encode())  # type: ignore[arg-type]
    assert result["valid"], result.get("errors")
    assert not result.get("warnings")


def _samples(*envs: str, pattern: str) -> list[Path]:
    return [p for env in envs for p in sorted(rules_dir(env).glob(pattern))]


def test_official_pint_samples() -> None:
    files = _samples(
        "OM_PINT_BILLING_ARTEFACTS_DIR",
        "OM_PINT_SELFBILLING_ARTEFACTS_DIR",
        pattern="*/example/*.xml",
    )
    assert len(files) == 49
    rebuilt = 0
    for path in files:
        xml = path.read_bytes()
        result = validate_invoice_xml(xml)
        assert result["valid"], (path.name, result.get("errors"))
        try:
            invoice = OMUBLParser().parse(xml)
        except ValueError as exc:
            assert "does not support" in str(exc), path.name
            continue
        again = validate_invoice_xml(OMUBLSerializer().serialize(invoice))
        assert again["valid"], (path.name, again.get("errors"))
        rebuilt += 1
    assert rebuilt == 38


def test_official_tdd_samples() -> None:
    rules_dir("UBL_21_XSD_DIR")
    files = _samples("OM_TDD_ARTEFACTS_DIR", pattern="trn-tdd/example/*.xml")
    assert len(files) == 7
    for path in files:
        result = validate_tdd_xml(path.read_bytes())
        assert result["valid"], (path.name, result.get("errors"))


def test_broken_invoice_fails() -> None:
    rules_dir("OM_PINT_BILLING_ARTEFACTS_DIR")
    xml = build(scenarios.invoice(), "billing")["xml"]
    result = validate_invoice_xml(xml.replace(">380<", ">999<").encode())
    assert not result["valid"] and result["errors"]


def test_generated_invoice_is_schema_valid() -> None:
    folder = rules_dir("UBL_21_XSD_DIR") / "maindoc"
    if not folder.is_dir():
        pytest.skip("UBL maindoc schemas are not there")
    for _, make, variant in ALL:
        root = etree.fromstring(build(make(), variant)["xml"].encode())  # type: ignore[arg-type]
        name = etree.QName(root).localname
        etree.XMLSchema(etree.parse(folder / f"UBL-{name}-2.1.xsd")).assertValid(root)


async def test_code_list_names_come_from_the_folder() -> None:
    rules_dir("OM_PINT_BILLING_ARTEFACTS_DIR")
    result = await om__list_codes("credit_note_reasons")
    assert result["total"] == 5 and all(c["name"] for c in result["codes"])
