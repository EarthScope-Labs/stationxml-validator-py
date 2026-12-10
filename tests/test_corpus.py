"""Every fixture through every rule, including the unregistered ones.

Only schema-valid fixtures are collected.

Golden CSV files in ``data/golden`` record the command line output for each fixture
that has rule violations. Set ``UPDATE_GOLDEN=1`` to rewrite them.
"""

from __future__ import annotations

import io
import os

import pytest

from stationxml_validator import SchemaValidationError, read_document
from stationxml_validator.cli import Application, CommandLine
from stationxml_validator.rules import Violation

from .helpers import DATA, validator_with_unregistered

GOLDEN = DATA / "golden"


def _schema_valid(path):
    try:
        read_document(path)
    except SchemaValidationError:
        return False
    return True


FIXTURES = sorted(p.name for p in DATA.glob("*.xml") if _schema_valid(p))


@pytest.mark.parametrize("name", FIXTURES)
def test_all_rules_run(name):
    document = read_document(DATA / name)
    validator = validator_with_unregistered()
    results = validator.validate(document)
    for rule_id, violations in results.items():
        for violation in violations:
            assert isinstance(violation, Violation)
            assert violation.rule_id == rule_id
            assert violation.description
            assert violation.severity in validator.registry.get(rule_id).severities


@pytest.mark.parametrize("name", FIXTURES)
def test_golden_output(name):
    out = io.StringIO()
    Application(CommandLine(input=DATA / name)).run(out)
    text = out.getvalue()
    golden = GOLDEN / (name.removesuffix(".xml") + ".csv")
    if text.startswith("PASSED"):
        assert not golden.exists()
        return
    if os.environ.get("UPDATE_GOLDEN"):
        golden.write_text(text, encoding="utf-8", newline="")
    assert text == golden.read_text(encoding="utf-8")
