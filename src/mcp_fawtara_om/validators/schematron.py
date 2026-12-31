"""The rule sets this package runs, read from operator-supplied folders.

The PINT OM and Oman TDD files are OpenPeppol material with no redistribution
grant, so this package ships none of them, compiled or not. The operator unzips
each official resource archive and names the folder in an environment variable:

- ``OM_PINT_BILLING_ARTEFACTS_DIR``: the PINT OM billing archive, holding
  ``trn-invoice/`` and ``trn-creditnote/``.
- ``OM_PINT_SELFBILLING_ARTEFACTS_DIR``: the self-billing archive, same layout.
- ``OM_TDD_ARTEFACTS_DIR``: the TDD archive, holding ``trn-tdd/``.
- ``UBL_21_XSD_DIR``: the OASIS UBL 2.1 ``xsdrt`` folder (holding ``common/``),
  which the TDD schema imports.

A missing folder or file gives the result ``unavailable``, never a pass.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from mcp_einvoicing_core.rules_loader import RuleLoader, load_rules, rules_file, rules_folder
from mcp_einvoicing_core.schematron import BaseStructuredValidator, XSDValidator

BILLING_DIR_ENV = "OM_PINT_BILLING_ARTEFACTS_DIR"
SELFBILLING_DIR_ENV = "OM_PINT_SELFBILLING_ARTEFACTS_DIR"
TDD_DIR_ENV = "OM_TDD_ARTEFACTS_DIR"
UBL_DIR_ENV = "UBL_21_XSD_DIR"

#: The two compiled Schematron files that together make a PINT OM verdict.
PINT_RULE_SETS = ("PINT-UBL-validation-preprocessed", "PINT-jurisdiction-aligned-rules")

_UBL_COMMON = (
    "UBL-UnqualifiedDataTypes-2.1.xsd",
    "UBL-CommonBasicComponents-2.1.xsd",
    "UBL-CommonAggregateComponents-2.1.xsd",
    "UBL-CommonExtensionComponents-2.1.xsd",
)


def pint_loader(env: str, transaction: str, name: str) -> RuleLoader:
    """Loader of one stylesheet; *transaction* is ``trn-invoice`` or ``trn-creditnote``."""

    def load() -> tuple[BaseStructuredValidator, str | None]:
        return load_rules(env, f"{transaction}/schematron/{name}.xslt", require_version=False)

    return load


def tdd_schematron() -> tuple[BaseStructuredValidator, str | None]:
    return load_rules(TDD_DIR_ENV, "trn-tdd/schematron/peppol-om-tdd.xslt", require_version=False)


@lru_cache(maxsize=4)
def _xsd(path: Path, ubl_common: Path, imports: tuple[str, ...]) -> BaseStructuredValidator:
    known = {url: str(ubl_common / url.rsplit("/", 1)[-1]) for url in imports}
    return XSDValidator(path, known_imports=known)


def tdd_xsd() -> tuple[BaseStructuredValidator, str | None]:
    path = rules_file(rules_folder(TDD_DIR_ENV), "trn-tdd/xsd/peppol-tdd-1.0.0.xsd", TDD_DIR_ENV)
    ubl = rules_folder(UBL_DIR_ENV)
    for name in _UBL_COMMON:
        rules_file(ubl, f"common/{name}", UBL_DIR_ENV)
    text = path.read_text(encoding="utf-8")
    imports = tuple(
        part.split('"', 1)[0]
        for part in text.split('schemaLocation="')[1:]
        if part.split('"', 1)[0].endswith(_UBL_COMMON)
    )
    return _xsd(path, ubl / "common", imports), None
