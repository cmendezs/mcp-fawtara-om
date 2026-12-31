"""Shared fixtures. Rule tests run only when the official folders are configured."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

RULE_ENVS = (
    "OM_PINT_BILLING_ARTEFACTS_DIR",
    "OM_PINT_SELFBILLING_ARTEFACTS_DIR",
    "OM_TDD_ARTEFACTS_DIR",
    "UBL_21_XSD_DIR",
)


@pytest.fixture
def no_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in RULE_ENVS:
        monkeypatch.delenv(name, raising=False)


def rules_dir(name: str) -> Path:
    value = os.environ.get(name, "")
    if not value or not Path(value).is_dir():
        pytest.skip(f"{name} is not set")
    return Path(value)
