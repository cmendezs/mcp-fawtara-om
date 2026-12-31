# Tool reference — `mcp_fawtara_om`

This file is generated from the MCP server's tool registry by `scripts/gen_tool_reference.py`. Do not edit it by hand; run the script instead.

**Tools:** 10

## `om__build_invoice`

Build a PINT OM billing invoice, credit note or debit note (UBL 2.1).

Type codes 381 and 261 give a ``CreditNote``. Refuses third-party, profit
margin and special zone cases. No QR code and no Tax Data Document is made.
Building does not run the rules: call ``om__validate_invoice`` on the result.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `invoice_data` | object | yes |  | Invoice fields matching the OMInvoice schema |

## `om__build_self_billed_invoice`

Build a PINT OM self-billed invoice (389) or self-billed credit note (261).

The buyer issues it on behalf of the seller. Refuses the same cases as
``om__build_invoice``.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `invoice_data` | object | yes |  | Invoice fields matching the OMInvoice schema |

## `om__decode_transaction_type`

Name the flags of an Oman invoice transaction type (BTOM-001).

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `code` | string | yes |  | 20 character transaction type, for example 10000010000000000000 |

## `om__get_mandate_date`

Return the date from which e-invoicing applies to a taxable person.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `annual_supplies_omr` | string | yes |  | Annual taxable supplies in OMR, as a number, for example '6500000' |

## `om__get_scope`

Describe who Oman e-invoicing covers and what this package does not do.

_No parameters._

## `om__list_codes`

List the codes of a PINT OM code list.

Names are read from the billing rules folder
(``OM_PINT_BILLING_ARTEFACTS_DIR``). Without it, only the code values this
package knows are returned, with ``source: "built-in"``, or ``unavailable``.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `code_list` | string | yes |  | Name of the code list |
| `search` | string | null | no | `None` | Keep codes or names containing this text |

## `om__parse_invoice`

Parse a PINT OM invoice or credit note into structured data.

Returns the fields this package models; other elements are not returned.
Use ``om__validate_invoice`` for conformance.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `xml_content` | string | yes |  | Raw PINT OM UBL 2.1 invoice or credit note |

## `om__validate_invoice`

Validate an Oman invoice against the official PINT OM rules.

Needs the rules folder named by ``OM_PINT_BILLING_ARTEFACTS_DIR`` or
``OM_PINT_SELFBILLING_ARTEFACTS_DIR``. When a rule set cannot run, the
result is ``valid: false`` with ``engine: "unavailable"``.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `xml` | string | yes |  | Raw PINT OM UBL 2.1 invoice or credit note |
| `variant` | string | null | no | `None` | 'billing' or 'selfbilling'. Read from CustomizationID when omitted. |

## `om__validate_tdd`

Validate an Oman Tax Data Document against its XSD and Schematron.

This package does not build TDD documents. Needs ``OM_TDD_ARTEFACTS_DIR``
and ``UBL_21_XSD_DIR``; without them the result is ``unavailable``.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `xml` | string | yes |  | Raw Oman Tax Data Document (pxs:TaxData) XML |

## `om__validate_vatin`

Check the format of an Oman VATIN. No checksum is defined and no register is queried.

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `vatin` | string | yes |  | Oman VAT identification number, OM followed by 10 digits |
