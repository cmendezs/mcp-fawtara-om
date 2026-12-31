"""Pre-publish audit: verify mcp-fawtara-om coherence against mcp-einvoicing-core.

Run from this repository's root:
    uv run python audit/audit_vs_core.py --fail-on blocking

Exit codes: 0 passed, 1 warnings only, 2 blocking failures.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from mcp_einvoicing_core.audit import (
    SEVERITY_BLOCKING,
    SEVERITY_OK,
    AuditReport,
    CheckFinding,
    CheckResult,
    _try_import,
    make_report,
    parse_audit_args,
    render_summary_table,
    run_check_core_coverage,
    run_check_no_internal_references,
    run_check_version_compatibility,
)

_PACKAGE = "mcp-fawtara-om"
_MODULE = "mcp_fawtara_om"
_ROOT = Path(__file__).resolve().parent.parent
_PYPROJECT = _ROOT / "pyproject.toml"
_SOURCES = _ROOT / "specs" / "README.md"

# ---------------------------------------------------------------------------
# CHECK 1 configuration — country-specific constants
# ---------------------------------------------------------------------------

# PINT OM is a UBL 2.1 specialisation of EN 16931, hence the EN16931Invoice pathway.
_IS_EN16931_FAMILY: bool = True
_PRIMARY_INVOICE_CLASS: tuple[str, str] | None = (f"{_MODULE}.models.invoice", "OMInvoice")

_MODULES: list[str] = [
    f"{_MODULE}.server",
    f"{_MODULE}.models.invoice",
    f"{_MODULE}.standards.pint_om",
    f"{_MODULE}.validators.schematron",
    f"{_MODULE}.tools.om__build",
    f"{_MODULE}.tools.om__reference",
    f"{_MODULE}.tools.om__validate",
    f"{_MODULE}.wire_formats",
]

_INTENTIONAL_OVERRIDES: dict[str, set[str]] = {
    "mcp_einvoicing_core.base_server": {
        # OVERRIDE-REASON: names that the core module imports from the standard library or
        # pydantic
        "ABC",
        "Any",
        "BaseModel",
        "Callable",
        "ConfigDict",
        "Field",
        "FastMCP",
        "Generic",
        "TypeVar",
        "abstractmethod",
        # OVERRIDE-REASON: tools are plain functions that call the core UBL serializer and parser
        # subclasses, not the base server ABCs
        "BaseDocumentGenerator",
        "BaseDocumentParser",
        "BaseDocumentValidator",
        "BaseScopeInfo",
        # OVERRIDE-REASON: no transmission in v0.1.0, so no lifecycle, search or submission
        "BaseLifecycleManager",
        "SearchCriteria",
        "SubmissionMetadata",
        "SubmitResult",
        # OVERRIDE-REASON: the VATIN check runs in a field_validator on OMParty
        "BasePartyValidator",
        "TaxIdValidationResult",
        # OVERRIDE-REASON: the invoice tree is EN16931Invoice, not InvoiceDocument
        "InvoiceDocument",
        "InvoiceParty",
        # OVERRIDE-REASON: no tool writes to a remote system, and scrub is not applied yet
        "assert_not_read_only",
        "scrub",
    },
    "mcp_einvoicing_core.digital_signature": {
        # OVERRIDE-REASON: names that the core module imports from the standard library or
        # pydantic
        "ABC",
        "Any",
        "abstractmethod",
        "dataclass",
        "datetime",
        "field",
        # OVERRIDE-REASON: v0.1.0 signs nothing; signing for transport belongs to the accredited
        # service provider
        "BaseDocumentSigner",
        "CAdESSigner",
        "CAdESSignerConfig",
        "PEMSigningMaterial",
        "SelloDigitalSigner",
        "SelloDigitalSignerConfig",
        "XAdESEPESSigner",
        "XAdESSignerConfig",
        "XMLDSigSigner",
        "XMLDSigSignerConfig",
        "canonicalize_c14n11",
        "load_certificate_der",
        "load_pem_signing_material",
        "sign_data",
    },
    "mcp_einvoicing_core.download_rules": {
        # OVERRIDE-REASON: OpenPeppol files are supplied by the operator in folders; nothing is
        # downloaded
        "DownloadSpec",
        "Path",
        "dataclass",
        "download_artefacts",
        "entry_points",
        "field",
        "main",
    },
    "mcp_einvoicing_core.en16931": {
        # OVERRIDE-REASON: names that the core module imports from the standard library or
        # pydantic
        "Annotated",
        "Any",
        "BaseModel",
        "Decimal",
        "Field",
        "date",
        "time",
        "field_validator",
        "model_validator",
        # OVERRIDE-REASON: OMInvoice extends the PINT classes; these parent and field types are
        # used through inheritance
        "EN16931Address",
        "EN16931Attachment",
        "EN16931Delivery",
        "EN16931DeliveryAddress",
        "EN16931ExtendedInvoice",
        "EN16931ExtendedLineItem",
        "EN16931ItemClassification",
        "EN16931Party",
        "EN16931PartyIdentifier",
        "EN16931PaymentMeans",
        "EN16931PintAttachment",
        "EN16931SellerContact",
        "EN16931Tax",
    },
    "mcp_einvoicing_core.exceptions": {
        # OVERRIDE-REASON: v0.1.0 is offline, with no HTTP client, authentication or retries
        "AuthenticationError",
        "PlatformError",
        # OVERRIDE-REASON: model checks raise pydantic errors; the serializer raises
        # DocumentGenerationError; validators return result objects
        "EInvoicingError",
        "PartyValidationError",
        "SchematronValidationError",
        "ValidationError",
        "XSDValidationError",
        # OVERRIDE-REASON: no tool argument is used in a file or URL path
        "UnsafePathError",
    },
    "mcp_einvoicing_core.http_client": {
        # OVERRIDE-REASON: v0.1.0 is offline, with no HTTP client, authentication or retries
        "APIKeyConfig",
        "Any",
        "AuthMode",
        "AuthenticationError",
        "BaseEInvoicingClient",
        "BaseEInvoicingConfig",
        "BaseModel",
        "BaseSettings",
        "Field",
        "JWSConfig",
        "OAuthConfig",
        "OAuthValues",
        "Path",
        "PlatformError",
        "StrEnum",
        "TokenCache",
        "build_default_ssl_context",
        "build_hardened_async_client",
        "compute_retry_delay",
        "field_validator",
        "parsedate_to_datetime",
        "reject_dot_segments",
        "urlparse",
    },
    "mcp_einvoicing_core.models": {
        # OVERRIDE-REASON: names that the core module imports from the standard library or
        # pydantic
        "BaseModel",
        "Decimal",
        "Field",
        "field_validator",
        "model_validator",
        # OVERRIDE-REASON: the invoice tree is EN16931Invoice, so the InvoiceDocument classes are
        # not used
        "InvoiceDocument",
        "InvoiceLineItem",
        "InvoiceParty",
        "PartyAddress",
        "PaymentTerms",
        "VATSummary",
        "TaxIdValidationResult",
    },
    "mcp_einvoicing_core.pdf": {
        # OVERRIDE-REASON: PINT OM is UBL XML only; no hybrid PDF
        "PDFEmbedder",
    },
    "mcp_einvoicing_core.peppol": {
        # OVERRIDE-REASON: no participant lookup or transmission in v0.1.0
        "Callable",
        "PeppolEnvironment",
        "PeppolLookupResult",
        "PeppolParticipantId",
        "PeppolSMPClient",
        "PeppolServiceInfo",
        "PlatformError",
        "StrEnum",
        "dataclass",
        "field",
        "resolve_naptr",
    },
    "mcp_einvoicing_core.profile_registry": {
        # OVERRIDE-REASON: identifiers live in standards/pint_om.py
        "ProfileEntry",
        "ProfileRegistry",
        "dataclass",
        "set_profile_registry",
    },
    "mcp_einvoicing_core.qr": {
        # OVERRIDE-REASON: no QR code in v0.1.0
        "generate_qr_png_base64",
    },
    "mcp_einvoicing_core.schematron": {
        # OVERRIDE-REASON: names that the core module imports from the standard library or
        # pydantic
        "ABC",
        "Path",
        "abstractmethod",
        "dataclass",
        "field",
        # OVERRIDE-REASON: rule sets are loaded and run through core rules_loader and
        # XSDValidator, which use these internally
        "BaseJSONValidator",
        "BaseXSDValidator",
        "SaxonSchematronValidator",
        "SchematronValidator",
        "ValidationMessage",
        "ValidationResult",
        "XSDValidator",
        "get_xslt_version",
        "load_schematron_validator",
        "safe_parser",
    },
    "mcp_einvoicing_core.xml_utils": {
        # OVERRIDE-REASON: names that the core module imports from the standard library or
        # pydantic
        "Any",
        "Decimal",
        # OVERRIDE-REASON: XML writing and parsing go through the core serializer and parser,
        # which call these
        "DiscouragedCharacterError",
        "filter_empty_values",
        "format_amount",
        "format_quantity",
        "safe_parser",
        "sanitize_xml_text",
        "xml_element",
        "xml_escape",
        "xml_optional",
        "validate_date_iso",
        # OVERRIDE-REASON: tools take XML text and return plain dicts; untrusted-content marking
        # is not applied yet
        "format_error",
        "mark_untrusted",
        "mark_untrusted_fields",
        "resolve_xml_input",
        # OVERRIDE-REASON: no separate IBAN check beyond the core model
        "validate_iban",
    },
}


def _finding(tag: str, severity: str, symbol: str, message: str) -> CheckFinding:
    return CheckFinding(
        check_id="CHECK_0",
        tag=tag,
        severity=severity,
        symbol=symbol,
        message=message,
    )


def run_check_0() -> CheckResult:
    """CHECK 0 — scaffold gates that block implementation and publication."""
    result = CheckResult(check_id="CHECK_0", name="Scaffold gates")

    if _PRIMARY_INVOICE_CLASS is None:
        result.findings.append(
            _finding(
                "[MISSING]",
                SEVERITY_BLOCKING,
                "_PRIMARY_INVOICE_CLASS",
                (
                    "Pathway is declared but no primary invoice class is registered "
                    "for the tree check."
                ),
            )
        )
    else:
        result.findings.append(
            _finding("[OK]", SEVERITY_OK, "_IS_EN16931_FAMILY", "Invoice-tree pathway declared.")
        )

    server_mod, err = _try_import(f"{_MODULE}.server")
    if server_mod is None:
        result.findings.append(
            _finding(
                "[MISSING]",
                SEVERITY_BLOCKING,
                f"{_MODULE}.server",
                f"Could not import the server module: {err}",
            )
        )
    else:
        for attr in ("mcp", "main"):
            present = hasattr(server_mod, attr)
            result.findings.append(
                _finding(
                    "[OK]" if present else "[MISSING]",
                    SEVERITY_OK if present else SEVERITY_BLOCKING,
                    f"server.{attr}",
                    f"server.{attr} is {'present' if present else 'absent'}.",
                )
            )

    return result


def run_check_5() -> CheckResult:
    """CHECK 5 — normative spec sources are recorded with an authority URL."""
    result = CheckResult(check_id="CHECK_5", name="Spec sources")

    if not _SOURCES.exists():
        result.findings.append(
            CheckFinding(
                check_id="CHECK_5",
                tag="[MISSING]",
                severity=SEVERITY_BLOCKING,
                symbol="specs/README.md",
                message="specs/README.md is absent. One authority URL per standard is required.",
            )
        )
        return result

    text = _SOURCES.read_text(encoding="utf-8")
    unresolved = text.count("[NEED:")
    if unresolved:
        result.findings.append(
            CheckFinding(
                check_id="CHECK_5",
                tag="[NEED]",
                severity=SEVERITY_BLOCKING,
                symbol="specs/README.md",
                message=(
                    f"{unresolved} unresolved [NEED:] marker(s) remain. Every standard needs an "
                    "authority URL and a retrieval date before this package can publish."
                ),
            )
        )
    else:
        result.findings.append(
            CheckFinding(
                check_id="CHECK_5",
                tag="[OK]",
                severity=SEVERITY_OK,
                symbol="specs/README.md",
                message="All spec sources carry an authority URL and a retrieval date.",
            )
        )

    return result


def run_audit() -> AuditReport:
    """Execute all checks and return the aggregated AuditReport. No side effects."""
    report = make_report(_PACKAGE, _PYPROJECT)

    check_0 = run_check_0()
    report.checks.append(check_0)

    report.checks.append(
        run_check_core_coverage(
            package_name=_PACKAGE,
            package_modules=_MODULES,
            intentional_overrides=_INTENTIONAL_OVERRIDES,
            is_en16931_family=_IS_EN16931_FAMILY,
            primary_invoice_class=_PRIMARY_INVOICE_CLASS,
        )
    )

    report.checks.append(
        run_check_version_compatibility(
            package_name=_PACKAGE,
            pyproject_path=_PYPROJECT,
        )
    )
    report.checks.append(run_check_5())

    report.checks.append(run_check_no_internal_references(repo_root=_ROOT))

    return report


def main(argv: list[str] | None = None) -> int:
    args = parse_audit_args(f"Pre-publish audit: {_PACKAGE} vs mcp-einvoicing-core", argv)
    report = run_audit()

    output_path = Path(args.output) if args.output else _ROOT / "audit" / "report.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")

    if not args.quiet:
        print(render_summary_table(report))
        print(f"\nJSON report written to: {output_path}")

    if args.fail_on == "never":
        return 0
    if args.fail_on == "warnings":
        return min(report.exit_code, 2)
    return 2 if report.total_blocking > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
