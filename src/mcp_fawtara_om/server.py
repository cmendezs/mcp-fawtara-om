"""MCP server entry point: registers the Oman Fawtara tools."""

from typing import Any

from mcp_einvoicing_core import EInvoicingMCPServer

from mcp_fawtara_om.tools.om__build import (
    om__build_invoice,
    om__build_self_billed_invoice,
    om__parse_invoice,
)
from mcp_fawtara_om.tools.om__reference import (
    om__decode_transaction_type,
    om__get_mandate_date,
    om__get_scope,
    om__list_codes,
    om__validate_vatin,
)
from mcp_fawtara_om.tools.om__validate import om__validate_invoice, om__validate_tdd

TOOLS = (
    om__get_scope,
    om__get_mandate_date,
    om__validate_vatin,
    om__list_codes,
    om__decode_transaction_type,
    om__build_invoice,
    om__build_self_billed_invoice,
    om__parse_invoice,
    om__validate_invoice,
    om__validate_tdd,
)


def _register_om_tools(mcp: Any) -> None:
    for tool in TOOLS:
        mcp.tool()(tool)


mcp = EInvoicingMCPServer(
    "mcp-fawtara-om",
    instructions=(
        "Tools for Oman Fawtara e-invoicing: build, parse and validate PINT OM invoices "
        "(billing and self-billing) offline, validate Tax Data Documents, and look up Oman "
        "codes and mandate dates. Validation runs the official PINT OM rules from folders "
        "the operator supplies (OM_PINT_BILLING_ARTEFACTS_DIR, "
        "OM_PINT_SELFBILLING_ARTEFACTS_DIR, OM_TDD_ARTEFACTS_DIR, UBL_21_XSD_DIR) and needs "
        "the 'xslt2' extra; without them the result is 'unavailable', never a pass. "
        "Run om__validate_invoice on every built invoice. Nothing is sent anywhere."
    ),
)
mcp.register_plugin(_register_om_tools, "om")


def main() -> None:
    """Run the MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
