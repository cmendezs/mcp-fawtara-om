# mcp-fawtara-om 🇴🇲

<!-- mcp-name: io.github.cmendezs/mcp-fawtara-om -->

[![PyPI version](https://badge.fury.io/py/mcp-fawtara-om.svg)](https://badge.fury.io/py/mcp-fawtara-om)
[![Python](https://img.shields.io/pypi/pyversions/mcp-fawtara-om.svg)](https://pypi.org/project/mcp-fawtara-om/)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0) [![mcp-fawtara-om MCP server](https://glama.ai/mcp/servers/cmendezs/mcp-fawtara-om/badges/score.svg)](https://glama.ai/mcp/servers/cmendezs/mcp-fawtara-om)

---

## Introduction

`mcp-fawtara-om` is an [MCP (Model Context Protocol)](https://modelcontextprotocol.io) server
for Oman's electronic invoicing programme, Fawtara. It builds, parses and validates PINT OM
invoices offline and validates Oman Tax Data Documents. It is built on
[`mcp-einvoicing-core`](https://github.com/cmendezs/mcp-einvoicing-core), the shared base
library of the `mcp-einvoicing-*` servers.

It sends nothing: transmission goes through an accredited service provider. The official rule
files are not shipped with the package; you download them once and name their folders
(see [Configuration](#configuration)).

## Installation

Requires Python 3.11 or later.

```bash
uvx "mcp-fawtara-om[xslt2]"
```

From source:

```bash
git clone https://github.com/cmendezs/mcp-fawtara-om.git
cd mcp-fawtara-om
uv sync --all-extras
```

## Configuration

| Variable | Required | Default | Description |
|---|---|---|---|
| `OM_PINT_BILLING_ARTEFACTS_DIR` | To validate billing invoices | none | The unzipped PINT OM billing resources (holds `trn-invoice/` and `trn-creditnote/`) |
| `OM_PINT_SELFBILLING_ARTEFACTS_DIR` | To validate self-billed invoices | none | The unzipped PINT OM self-billing resources, same layout |
| `OM_TDD_ARTEFACTS_DIR` | To validate a TDD | none | The unzipped Oman TDD resources (holds `trn-tdd/`) |
| `UBL_21_XSD_DIR` | To validate a TDD | none | The OASIS UBL 2.1 `xsdrt` folder (holds `common/`) |
| `LOG_LEVEL` | No | `INFO` | Logging level: `DEBUG`, `INFO`, `WARNING`, or `ERROR` |

Download the resource archives from [OpenPeppol](https://docs.peppol.eu/) and unzip each into
its own folder. Running the rules needs the `xslt2` extra (`saxonche`). A missing folder, file
or extra gives `valid: false` with `engine: "unavailable"`. This server needs no credentials.
See [`.env.example`](.env.example).

## Claude Desktop integration

Add this to your `claude_desktop_config.json` file:

```json
{
  "mcpServers": {
    "einvoicing-om": {
      "command": "uvx",
      "args": ["mcp-fawtara-om[xslt2]"],
      "env": {
        "OM_PINT_BILLING_ARTEFACTS_DIR": "/path/to/pint-om",
        "OM_PINT_SELFBILLING_ARTEFACTS_DIR": "/path/to/pint-om-sb",
        "OM_TDD_ARTEFACTS_DIR": "/path/to/om-tdd",
        "UBL_21_XSD_DIR": "/path/to/ubl-2.1/xsdrt"
      }
    }
  }
}
```

## Cursor integration

Cursor supports MCP servers over stdio. Add the configuration in:
- **Global** (all projects): `~/.cursor/mcp.json`
- **Project** (this repository only): `.cursor/mcp.json`

```json
{
  "mcpServers": {
    "einvoicing-om": {
      "command": "uvx",
      "args": ["mcp-fawtara-om[xslt2]"],
      "env": {
        "OM_PINT_BILLING_ARTEFACTS_DIR": "/path/to/pint-om",
        "OM_PINT_SELFBILLING_ARTEFACTS_DIR": "/path/to/pint-om-sb",
        "OM_TDD_ARTEFACTS_DIR": "/path/to/om-tdd",
        "UBL_21_XSD_DIR": "/path/to/ubl-2.1/xsdrt"
      }
    }
  }
}
```

Reload the Cursor window to apply the change.

## Kiro integration

Add the configuration in:
- **Global** (all projects): `~/.kiro/settings/mcp.json`
- **Workspace** (this repository only): `.kiro/settings/mcp.json`

```json
{
  "mcpServers": {
    "einvoicing-om": {
      "command": "uvx",
      "args": ["mcp-fawtara-om[xslt2]"],
      "env": {
        "OM_PINT_BILLING_ARTEFACTS_DIR": "/path/to/pint-om",
        "OM_PINT_SELFBILLING_ARTEFACTS_DIR": "/path/to/pint-om-sb",
        "OM_TDD_ARTEFACTS_DIR": "/path/to/om-tdd",
        "UBL_21_XSD_DIR": "/path/to/ubl-2.1/xsdrt"
      },
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

The file is reloaded on save.

> **Security tip:** write secrets as `"VAR_NAME": "${VAR_NAME}"` so the shell supplies them.

## Available tools

| Tool | Description |
|---|---|
| `om__get_scope` | Who the mandate covers and what this package does not do |
| `om__get_mandate_date` | The date from which a taxable person is in scope, from annual supplies |
| `om__validate_vatin` | Check the format of an Oman VATIN (`OM` and 10 digits) |
| `om__list_codes` | List VAT categories, exemption reasons, transaction types and other codes |
| `om__decode_transaction_type` | Name the flags of the 20 character transaction type |
| `om__build_invoice` | Build a billing invoice, credit note or debit note |
| `om__build_self_billed_invoice` | Build a self-billed invoice or credit note |
| `om__parse_invoice` | Read an invoice into the fields this package models |
| `om__validate_invoice` | Validate with the official PINT OM rules |
| `om__validate_tdd` | Validate a Tax Data Document with its XSD and Schematron |

The full reference is in [`docs/TOOLS.md`](docs/TOOLS.md).

Main input rules:

- `issue_time` is required. `document_uuid` must be a version 5 UUID; when you leave it out the
  package derives one and returns `uuid_generated: true`. The official namespace for it is not
  published in the material used here.
- `transaction_types` takes names such as `full`, `simplified`, `export` or `prepayment`.
  `full` is assumed when neither `full` nor `simplified` is given.
- Line amounts may have 3 decimals; document totals have 2. Totals are yours to give.
- A currency other than OMR needs `exchange_rate` and `tax_total_in_accounting_currency`.
- A field the model does not know is refused, never dropped.

## What this version does not do

- No QR code and no Tax Data Document building.
- Third-party, profit margin and special zone invoices are refused, on build and on parse.
- A standard rated invoice in a currency other than OMR cannot be built: in PINT OM 1.0.1,
  rule `IBR-066-OM` asks for a standard rated VAT entry in OMR and rule
  `ALIGNED-IBRP-S-01-OM` allows only one such entry in the document.
- `om__parse_invoice` returns the modelled fields only. Elements such as trade names, payee,
  card details, tax point date and line order references are not returned.

## Architecture

```
mcp-einvoicing-core
├── EN16931PintInvoice / Party / Line     ← OMInvoice, OMParty, OMInvoiceLine (models/)
├── EN16931ExtendedUBLSerializer / Parser ← OMUBLSerializer, OMUBLParser (wire_formats.py)
├── rules_loader and XSDValidator         ← runs your rule folders (validators/schematron.py)
├── genericode parser                     ← code list names (tools/om__reference.py)
└── TaxIdentifier.validate_om_vatin       ← OMParty.vat_id
```

The model refuses only what it cannot write or does not cover; the official rules decide whether
an invoice conforms.

## Vendor neutrality

This server implements the standard itself: it builds and validates the document locally. It is
not a client for a commercial invoicing platform, and it holds no keys or credentials.

Sending an invoice in Oman needs an accredited service provider, whose interface to businesses
is not standardised, so a later sending feature would need one adapter per provider.

## Supported standards

- **PINT OM billing** 1.0.1: `urn:peppol:pint:billing-1@om-1`, `urn:peppol:bis:billing`.
- **PINT OM self-billing** 1.0.1: `urn:peppol:pint:selfbilling-1@om-1`,
  `urn:peppol:bis:selfbilling`.
- **Oman Tax Data Document** 1.0.1: `urn:peppol:schema:om-taxdata:1.0` (validation only).

XML only; no JSON format is defined. Invoices are in Arabic, or in English with a translation on
request (have this checked against the Executive Regulations before relying on it). Sources:
[`specs/README.md`](specs/README.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security issues follow [SECURITY.md](SECURITY.md).

## Other e-invoicing MCP servers

| Country | Server |
|---------|--------|
| 🌍 Global | [mcp-einvoicing-core](https://github.com/cmendezs/mcp-einvoicing-core) |
| 🇧🇪 Belgium | [mcp-einvoicing-be](https://github.com/cmendezs/mcp-einvoicing-be) |
| 🇧🇷 Brazil | [mcp-nfe-br](https://github.com/cmendezs/mcp-nfe-br) |
| 🇭🇷 Croatia | [mcp-eracun-hr](https://github.com/cmendezs/mcp-eracun-hr) |
| 🇫🇷 France | [mcp-facture-electronique-fr](https://github.com/cmendezs/mcp-facture-electronique-fr) |
| 🇩🇪 Germany | [mcp-einvoicing-de](https://github.com/cmendezs/mcp-einvoicing-de) |
| 🇬🇷 Greece | [mcp-mydata-gr](https://github.com/cmendezs/mcp-mydata-gr) |
| 🇮🇳 India | [mcp-einvoicing-in](https://github.com/cmendezs/mcp-einvoicing-in) |
| 🇮🇹 Italy | [mcp-fattura-elettronica-it](https://github.com/cmendezs/mcp-fattura-elettronica-it) |
| 🇲🇽 Mexico | [mcp-cfdi-mx](https://github.com/cmendezs/mcp-cfdi-mx) |
| 🇴🇲 Oman | [mcp-fawtara-om](https://github.com/cmendezs/mcp-fawtara-om) |
| 🇵🇱 Poland | [mcp-ksef-pl](https://github.com/cmendezs/mcp-ksef-pl) |
| 🇷🇴 Romania | [mcp-efactura-ro](https://github.com/cmendezs/mcp-efactura-ro) |
| 🇸🇦 Saudi Arabia | [mcp-zatca-sa](https://github.com/cmendezs/mcp-zatca-sa) |
| 🇸🇬 Singapore | [mcp-invoicenow-sg](https://github.com/cmendezs/mcp-invoicenow-sg) |
| 🇸🇰 Slovakia | [mcp-elektronicka-faktura-sk](https://github.com/cmendezs/mcp-elektronicka-faktura-sk) |
| 🇪🇸 Spain | [mcp-facturacion-electronica-es](https://github.com/cmendezs/mcp-facturacion-electronica-es) |
| 🇦🇪 United Arab Emirates | [mcp-einvoicing-ae](https://github.com/cmendezs/mcp-einvoicing-ae) |

## License

This project is licensed under the **Apache 2.0** license: see [LICENSE](LICENSE) for details.
For the full version history, see [CHANGELOG.md](CHANGELOG.md).
