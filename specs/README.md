# mcp-fawtara-om: specification assets

Source material for Oman's Fawtara e-invoicing. The government documents below are
kept in this repository for reference. They are **not** part of the wheel or the
source distribution, and their reuse rights have not been verified.

The OpenPeppol resources (PINT OM and Oman TDD) are **not** in this repository:
OpenPeppol holds their copyright and they carry no redistribution licence.
Download them from [OpenPeppol](https://docs.peppol.eu/) and point the
`OM_*_ARTEFACTS_DIR` variables at the unzipped folders.

## Directory layout

| Folder | Content |
|---|---|
| `legislation/` | VAT Law, Executive Regulations and amendments, Decision 189/2026, Official Gazette 1660 |
| `fawtara/` | Tax Authority FAQ and portal user manuals |

## Sources and versions

| Standard | Version | Authority URL | Retrieved |
|---|---|---|---|
| PINT OM (billing and self-billing) | 1.0.1 (2026-07-29) | https://docs.peppol.eu/ | 2026-12-31 |
| Oman Tax Data Document | 1.0.1 (2026-07-29) | https://docs.peppol.eu/ | 2026-12-31 |
| Oman VAT Law and Executive Regulations | Law 121/2020; Decision 53/2021 as amended, including 189/2026 | https://tms.taxoman.gov.om/ | 2026-12-31 |

The documents were supplied as local files. The URLs name the publishing authority
and were not fetched when the files were added.

## Pending specs

| Document | Status | Notes |
|---|---|---|
| Peppol Oman Architecture 1.0.2, Appendix D | missing | Needed for the QR code |
| PINT OM and TDD semantic model and syntax pages | missing | Field meanings here follow the rules and the official samples |
| Endpoint identifier format under scheme 0248 | missing | The samples use two forms |
| Namespace and name of the version 5 UUID | missing | The package derives its own when none is given |
| Response to the Tax Data Document | missing | Needed to report a transmission status |
| An accredited service provider's API | missing | Needed to send invoices |
