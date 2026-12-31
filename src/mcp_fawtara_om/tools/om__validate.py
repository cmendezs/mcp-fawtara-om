"""PINT OM invoice and Oman TDD validation against operator-supplied rules.

The verdict comes from the PINT OM rules only (the shared PINT rules and the
Oman jurisdiction rules). A rule set that cannot run makes the result
``valid: false`` with ``engine: "unavailable"``.
"""

from __future__ import annotations

from typing import Annotated, Any

from lxml import etree
from mcp_einvoicing_core import DocumentValidationResult
from mcp_einvoicing_core.rules_loader import RuleSetRun, run_rule_set
from mcp_einvoicing_core.xml_utils import safe_fromstring

from mcp_fawtara_om.models.invoice import OMVariant
from mcp_fawtara_om.standards.pint_om import CUSTOMIZATION_IDS, TDD_NAMESPACE
from mcp_fawtara_om.validators import schematron

_CBC = "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
_ROOTS = {
    "{urn:oasis:names:specification:ubl:schema:xsd:Invoice-2}Invoice": "trn-invoice",
    "{urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2}CreditNote": "trn-creditnote",
}
#: A report the rules use to state their own version; not a finding.
_INFORMATION_RULES = frozenset({"BTOM-META-001"})


def _result(
    runs: list[RuleSetRun], metadata: dict[str, Any], problems: list[str]
) -> dict[str, Any]:
    errors = list(problems)
    warnings: list[str] = []
    for run in runs:
        if run.engine == "unavailable":
            errors.append(f"OM-VALIDATION-UNAVAILABLE: {run.name}: {run.reason}")
        errors += [f"{m.rule_id}: {m.text}" for m in run.errors]
        warnings += [
            f"{m.rule_id}: {m.text}" for m in run.warnings if m.rule_id not in _INFORMATION_RULES
        ]
    ran = bool(runs) and all(run.engine == "run" for run in runs)
    result = DocumentValidationResult(
        valid=ran and not problems and all(run.passed for run in runs),
        errors=errors,
        warnings=warnings,
        metadata={
            **metadata,
            "engine": "schematron-xslt" if ran else "unavailable",
            "rulesets": [run.model_dump(exclude={"errors", "warnings"}) for run in runs],
        },
    )
    return dict(result.to_dict())


def validate_invoice_xml(xml: bytes, variant: str | None = None) -> dict[str, Any]:
    """Run the PINT OM rules of the document's profile on *xml*."""
    try:
        root = safe_fromstring(xml)
    except (etree.XMLSyntaxError, ValueError) as exc:
        return _result([], {"variant": variant}, [f"XML parse error: {exc}"])
    transaction = _ROOTS.get(str(root.tag))
    if transaction is None:
        return _result([], {"variant": variant}, ["Not a UBL Invoice or CreditNote."])
    if variant is None:
        customization = (root.findtext(f"{{{_CBC}}}CustomizationID") or "").strip()
        variant = next((n for n, urn in CUSTOMIZATION_IDS.items() if urn == customization), None)
        if variant is None:
            return _result([], {"variant": None}, ["CustomizationID is not a PINT OM identifier."])
    env = schematron.SELFBILLING_DIR_ENV if variant == "selfbilling" else schematron.BILLING_DIR_ENV
    runs = [
        run_rule_set(name, schematron.pint_loader(env, transaction, name), xml)
        for name in schematron.PINT_RULE_SETS
    ]
    return _result(runs, {"variant": variant, "transaction": transaction}, [])


def validate_tdd_xml(xml: bytes) -> dict[str, Any]:
    """Run the TDD XSD and Schematron on *xml*."""
    try:
        root = safe_fromstring(xml)
    except (etree.XMLSyntaxError, ValueError) as exc:
        return _result([], {}, [f"XML parse error: {exc}"])
    if root.tag != f"{{{TDD_NAMESPACE}}}TaxData":
        return _result([], {}, ["Not an Oman Tax Data Document (pxs:TaxData)."])
    runs = [
        run_rule_set("tdd-xsd", schematron.tdd_xsd, xml),
        run_rule_set("peppol-om-tdd", schematron.tdd_schematron, xml),
    ]
    return _result(runs, {}, [])


async def om__validate_invoice(
    xml: Annotated[str, "Raw PINT OM UBL 2.1 invoice or credit note"],
    variant: Annotated[
        OMVariant | None,
        "'billing' or 'selfbilling'. Read from CustomizationID when omitted.",
    ] = None,
) -> dict[str, Any]:
    """Validate an Oman invoice against the official PINT OM rules.

    Needs the rules folder named by ``OM_PINT_BILLING_ARTEFACTS_DIR`` or
    ``OM_PINT_SELFBILLING_ARTEFACTS_DIR``. When a rule set cannot run, the
    result is ``valid: false`` with ``engine: "unavailable"``.
    """
    return validate_invoice_xml(xml.encode("utf-8"), variant)


async def om__validate_tdd(
    xml: Annotated[str, "Raw Oman Tax Data Document (pxs:TaxData) XML"],
) -> dict[str, Any]:
    """Validate an Oman Tax Data Document against its XSD and Schematron.

    This package does not build TDD documents. Needs ``OM_TDD_ARTEFACTS_DIR``
    and ``UBL_21_XSD_DIR``; without them the result is ``unavailable``.
    """
    return validate_tdd_xml(xml.encode("utf-8"))
