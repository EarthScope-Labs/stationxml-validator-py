"""Registered rules at the boundaries their descriptions state."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from stationxml_validator.model import (
    FIR,
    Channel,
    Coefficients,
    Gain,
    Network,
    PolesZeros,
    PoleZero,
    Polynomial,
    Response,
    ResponseStage,
    Sensitivity,
    Station,
    Units,
)
from stationxml_validator.registry import RuleRegistry

REGISTRY = RuleRegistry()


def condition(rule_id: int):
    return REGISTRY.get(rule_id).condition


def year(y: int) -> datetime:
    return datetime(y, 1, 1, tzinfo=UTC)


def _stage(number: int = 1, gain: Gain | None = None, **filters) -> ResponseStage:
    if not filters:
        filters = {"coefficients": Coefficients(Units("V"), Units("count"))}
    return ResponseStage(number=number, stage_gain=gain or Gain(1.0, 1.0), **filters)


@pytest.mark.parametrize(
    ("rule_id", "code", "ok"),
    [
        (101, "IU", True),
        (101, "I_", False),
        (101, "I*", False),
        (201, "ANMO", True),
        (201, "AN?O", False),
        (301, "BHZ", True),
        (301, "___", False),
    ],
)
def test_codes_are_alphanumeric(rule_id, code, ok):
    node = {101: Network, 201: Station, 301: Channel}[rule_id](code=code)
    evaluate = getattr(condition(rule_id), f"evaluate_{type(node).__name__.lower()}")
    assert (evaluate(node) == []) is ok


@pytest.mark.parametrize(
    ("location", "ok"),
    [("", True), ("00", True), ("A", True), ("  ", True), ("--", True), (" A", False),
     ("*", False), ("-", False), ("000", False)],
)  # fmt: skip
def test_location_codes(location, ok):
    assert (
        condition(302).evaluate_channel(Channel(code="BHZ", location_code=location)) == []
    ) is ok


@pytest.mark.parametrize(
    ("rule_id", "code", "azimuth", "dip", "ok"),
    [
        (333, "BHE", 85, 0, True),
        (333, "BHE", 95, 5, True),
        (333, "BHE", 265, -5, True),
        (333, "BHE", 275, 0, True),
        (333, "BHE", 84.9, 0, False),
        (333, "BHE", 90, 5.1, False),
        (334, "BHZ", 5, -90, True),
        (334, "BHZ", 355, -85, True),
        (334, "BHZ", 0, 85, True),
        (334, "BHZ", 0, 90, True),
        (334, "BHZ", 5.1, -90, False),
        (334, "BHZ", 0, -84.9, False),
        (334, "BHZ", 0, 91, False),
        (334, "BHZ", 0, -91, False),
    ],
)
def test_orientation_bounds_are_inclusive(rule_id, code, azimuth, dip, ok):
    channel = Channel(code=code, azimuth=azimuth, dip=dip)
    assert (condition(rule_id).evaluate_channel(channel) == []) is ok


def test_every_overlapping_epoch_pair_is_reported():
    stations = [
        Station(code="STA", start_date=year(2000), end_date=year(2020)),
        Station(code="STA", start_date=year(2005), end_date=year(2006)),
        Station(code="STA", start_date=year(2010), end_date=year(2011)),
        Station(code="STA", start_date=year(2020), end_date=year(2021)),
    ]
    assert len(condition(111).evaluate_network(Network(code="XX", stations=stations))) == 2


@pytest.mark.parametrize(
    ("rule_id", "node"), [(210, Station(code="STA")), (310, Channel(code="BHZ"))]
)
def test_station_and_channel_need_a_start_date(rule_id, node):
    evaluate = getattr(condition(rule_id), f"evaluate_{type(node).__name__.lower()}")
    assert evaluate(node)
    assert condition(110).evaluate_network(Network(code="XX")) == []


def test_single_stage_units_are_checked():
    stage = _stage(coefficients=Coefficients(Units("furlongs"), Units("count")))
    assert condition(402).evaluate_response(Channel(), Response(stages=[stage]))


@pytest.mark.parametrize(
    ("sensitivity", "ok"),
    [(None, True), (Sensitivity(-5.0, 1.0), True), (Sensitivity(0.0, 1.0), False),
     (Sensitivity(None, 1.0), False)],
)  # fmt: skip
def test_sensitivity_value(sensitivity, ok):
    response = Response(instrument_sensitivity=sensitivity, stages=[_stage()])
    assert (condition(410).evaluate_response(Channel(), response) == []) is ok


@pytest.mark.parametrize(
    ("gain", "ok"),
    [(Gain(-2.0, 1.0), True), (Gain(0.0, 1.0), False), (Gain(None, 1.0), False),
     (Gain(2.0, None), False)],
)  # fmt: skip
def test_stage_gain(gain, ok):
    response = Response(stages=[_stage(gain=gain)])
    assert (condition(413).evaluate_response(Channel(), response) == []) is ok


def test_stage_gain_without_frequency_skips_the_product():
    stages = [_stage(1, Gain(2.0, 1.0)), _stage(2, Gain(3.0, None))]
    response = Response(instrument_sensitivity=Sensitivity(2.0, 1.0), stages=stages)
    assert condition(412).evaluate_response(Channel(), response) == []


def test_zero_at_origin_needs_a_given_frequency_of_zero():
    origin = PolesZeros(Units("m/s"), Units("V"), zeros=[PoleZero(0, 0.0, 0.0)])
    stage = _stage(gain=Gain(1.0, 1.0), poles_zeros=origin)
    assert condition(414).evaluate_response(Channel(), Response(stages=[stage])) == []
    at_zero = Response(instrument_sensitivity=Sensitivity(1.0, 0.0), stages=[stage])
    assert condition(414).evaluate_response(Channel(), at_zero)


@pytest.mark.parametrize("polynomial_first", [True, False])
def test_polynomial_stage_exempts_sensitivity_in_any_order(polynomial_first):
    stages = [_stage(polynomial=Polynomial(Units("V"), Units("count"))), _stage(fir=FIR())]
    if not polynomial_first:
        stages.reverse()
    response = Response(instrument_polynomial=Polynomial(), stages=stages)
    assert condition(416).evaluate_response(Channel(), response) == []


def test_sensitivity_required_without_polynomial_stage():
    response = Response(instrument_polynomial=Polynomial(), stages=[_stage()])
    assert condition(416).evaluate_response(Channel(), response)
    assert (
        condition(416).evaluate_response(Channel(), Response(instrument_polynomial=Polynomial()))
        == []
    )
