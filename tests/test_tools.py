"""Reference tools, server registration and validation without rules."""

from __future__ import annotations

from pathlib import Path

import pytest
import scenarios

from mcp_fawtara_om.server import TOOLS
from mcp_fawtara_om.tools import om__reference as reference
from mcp_fawtara_om.tools.om__build import build
from mcp_fawtara_om.tools.om__validate import om__validate_invoice, om__validate_tdd


def test_tool_names() -> None:
    assert len(TOOLS) == 10 and all(tool.__name__.startswith("om__") for tool in TOOLS)


async def test_missing_rules_are_unavailable_never_a_pass(no_rules: None) -> None:
    result = await om__validate_invoice(build(scenarios.invoice(), "billing")["xml"])
    assert result["valid"] is False and result["engine"] == "unavailable"


async def test_folder_without_files_is_unavailable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("OM_PINT_BILLING_ARTEFACTS_DIR", str(tmp_path))
    result = await om__validate_invoice(build(scenarios.invoice(), "billing")["xml"])
    assert result["valid"] is False and result["engine"] == "unavailable"


async def test_tdd_without_rules(no_rules: None) -> None:
    xml = '<pxs:TaxData xmlns:pxs="urn:peppol:schema:om-taxdata:1.0"/>'
    result = await om__validate_tdd(xml)
    assert result["valid"] is False and result["engine"] == "unavailable"


@pytest.mark.parametrize(
    ("amount", "expected"),
    [("5000000.001", "2027-04-01"), ("5000000", "2027-10-01"), ("0", "2027-10-01")],
)
async def test_mandate_date(amount: str, expected: str) -> None:
    assert (await reference.om__get_mandate_date(amount))["applies_from"] == expected


@pytest.mark.parametrize("amount", ["-1", "abc", "NaN"])
async def test_mandate_date_rejects(amount: str) -> None:
    assert (await reference.om__get_mandate_date(amount))["success"] is False


async def test_vatin() -> None:
    assert (await reference.om__validate_vatin("OM1100000001"))["valid"] is True
    assert (await reference.om__validate_vatin("OM1"))["valid"] is False


async def test_codes_without_folder(no_rules: None) -> None:
    built_in = await reference.om__list_codes("zero_rate_reasons")
    assert built_in["source"] == "built-in" and built_in["total"] == 16
    assert (await reference.om__list_codes("isic"))["engine"] == "unavailable"


async def test_decode_and_scope() -> None:
    decoded = await reference.om__decode_transaction_type("10010000000000000000")
    assert decoded["unsupported_by_this_package"] == ["third_party"]
    assert (await reference.om__get_scope())["this_package"]["does_not"]
