"""Rules 430-437 against seismic-response's checks, on the response fixtures it tests with.

See ``data/responses/README.md`` for where the fixtures come from.
"""

from __future__ import annotations

import pytest
from seismic_response.checks import check_file

from stationxml_validator import read_file
from stationxml_validator.registry import ADDED_RULES

from .helpers import DATA, validator_with_unregistered

RESPONSES = DATA / "responses"
FIXTURES = sorted(p.name for p in RESPONSES.iterdir() if p.suffix != ".md")
#: Fixtures for which the checks report findings.
WITH_FINDINGS = {
    "RESP.XX.GAINFIRST..BHZ",
    "RESP.XX.NYQ.00.ZZZ",
    "fir_continuation.resp",
    "gain_freq_mismatch.resp",
    "pz_cancel.resp",
    "pz_hz_fir_odd.resp",
    "pz_pole_only.resp",
    "single_stage.resp",
    "station-precision.xml",
    "station-pz-excess-pole.xml",
    "station-pz-zero-freq.xml",
    "units_acc.resp",
    "units_dis.resp",
    "units_nm_acc.resp",
}


@pytest.mark.parametrize("name", FIXTURES)
def test_added_rules_report_the_checks(name):
    path = RESPONSES / name
    results = validator_with_unregistered().validate(read_file(path))
    violations = sorted(
        (rule_id, v.severity.value.lower(), v.description)
        for rule_id, rule_violations in results.items()
        if rule_id in ADDED_RULES
        for v in rule_violations
    )
    findings = sorted(
        (f.rule, f.severity, f.message)
        for _, channel in check_file(path, defer=(411, 412, 413))
        for f in channel
    )
    assert violations == findings
    assert bool(findings) == (name in WITH_FINDINGS)
