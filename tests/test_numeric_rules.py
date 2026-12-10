"""Rules 430-437: numerical checks of response values, and RESP and SAC PZ input."""

from __future__ import annotations

import copy
import math
from pathlib import Path

import pytest
from seismic_response import check_response, parse_response, read_response
from seismic_response.evaluate import stage_response
from seismic_response.model import (
    FIR,
    LAPLACE_RADIANS,
    Z_TRANSFORM,
    Channel,
    Decimation,
    Gain,
    PolesZeros,
    ResponseList,
    Stage,
)

from stationxml_validator import (
    UnrecognizedFileError,
    Validator,
    document_from_channels,
    read_file,
    validate,
)
from stationxml_validator.cli import main
from stationxml_validator.registry import ADDED_RULES

from .helpers import data

RESPONSES = Path(__file__).parent / "data" / "responses"
SENSOR_POLES = [complex(-0.037, 0.037), complex(-0.037, -0.037), complex(-251.3, 0), complex(-131.0, 467.3), complex(-131.0, -467.3)]  # fmt: skip
SENSOR_GAIN = 1500.0
DIGITIZER_GAIN = 4.0e5


def normalized(pz: PolesZeros, freq: float) -> PolesZeros:
    """``pz`` with A0 giving unity gain at ``freq``."""
    pz.a0, pz.a0_freq = 1.0, freq
    pz.a0 = 1.0 / abs(stage_response(Stage(1, filter=pz), freq))
    return pz


def sensor(**changes) -> Stage:
    pz = normalized(PolesZeros(LAPLACE_RADIANS, [0j, 0j], list(SENSOR_POLES)), 1.0)
    stage = Stage(1, "M/S - velocity", "V - volts", pz, gain=Gain(SENSOR_GAIN, 1.0))
    for name, value in changes.items():
        setattr(stage, name, value)
    return stage


def digitizer() -> Stage:
    return Stage(2, "V", "COUNTS", None, Decimation(200.0, 1), Gain(DIGITIZER_GAIN, 0.0))


def fir(
    sequence=3, coefficients=(0.25, 0.5, 0.25), symmetry="A", rate=200.0, factor=2, delay=0.005
) -> Stage:
    return Stage(
        sequence,
        "COUNTS",
        "COUNTS",
        FIR(symmetry, list(coefficients)),
        Decimation(rate, factor, estimated_delay=delay, correction_applied=delay),
        Gain(1.0, 0.0),
    )


def channel(*stages: Stage, sensitivity=None) -> Channel:
    stages = list(stages) or [sensor(), digitizer(), fir()]
    if sensitivity is None:
        sensitivity = SENSOR_GAIN * DIGITIZER_GAIN * abs(0.5 + 0.5 * math.cos(2 * math.pi / 200))
    return Channel(
        "XX", "TEST", "00", "BHZ", stages=[*stages, Stage(0, gain=Gain(sensitivity, 1.0))]
    )


def violations(chan: Channel) -> list:
    """Violations of the added rules, in rule order."""
    results = Validator().validate(document_from_channels([chan]))
    return [v for rule_id in sorted(results) if rule_id in ADDED_RULES for v in results[rule_id]]


def found(chan: Channel) -> list[tuple[int, str]]:
    return [(v.rule_id, v.severity.value) for v in violations(chan)]


def rule_ids(chan: Channel) -> set[int]:
    return {v.rule_id for v in violations(chan)}


# ------------------------------------------------------------------ whole channels


def test_consistent_response_has_no_violations():
    assert found(channel()) == []


@pytest.mark.parametrize(
    "relative",
    ["RESP.IU.ANMO.00.BHZ", "station-3.xml", "sacpz_II_PFO_BHZ.pz"],
)
def test_real_responses_pass(relative):
    assert validate(RESPONSES / relative, ignore_warnings=False).keys().isdisjoint(ADDED_RULES)


def test_real_response_list_is_checked_by_the_java_rules():
    assert set(validate(RESPONSES / "RESP.IM.ATTU..BHE")) == {405, 413, 420}


def test_channel_is_not_modified():
    chan = channel(sensor(), digitizer(), fir(coefficients=(0.5, 1.0, 0.5)))
    before = copy.deepcopy(chan)
    assert found(chan)
    assert chan == before


def test_unreadable_response_is_reported():
    results = validate(data("F3_425.xml"))
    [violation] = results[430]
    assert violation.description.startswith("Response not checked: ")


ZERO_BASED = b"""<?xml version="1.0" encoding="UTF-8"?>
<FDSNStationXML xmlns="http://www.fdsn.org/xml/station/1" schemaVersion="1.1">
 <Source>T</Source><Created>2020-01-01T00:00:00</Created>
 <Network code="XX"><Station code="TEST"><Latitude>0</Latitude><Longitude>0</Longitude><Elevation>0</Elevation><Site><Name>X</Name></Site>
  <Channel code="BHZ" locationCode="00"><Latitude>0</Latitude><Longitude>0</Longitude><Elevation>0</Elevation>
   <Depth>0</Depth><Azimuth>0</Azimuth><Dip>-90</Dip><SampleRate>20</SampleRate>
   <Response>
    <InstrumentSensitivity><Value>6e8</Value><Frequency>1</Frequency>
     <InputUnits><Name>m/s</Name></InputUnits><OutputUnits><Name>count</Name></OutputUnits></InstrumentSensitivity>
    <Stage number="0"><StageGain><Value>1500</Value><Frequency>1</Frequency></StageGain></Stage>
    <Stage number="1"><StageGain><Value>400000</Value><Frequency>2</Frequency></StageGain></Stage>
   </Response>
  </Channel>
 </Station></Network>
</FDSNStationXML>
"""


def test_zero_based_stages_are_left_to_rule_401():
    results = validate(ZERO_BASED)
    assert 401 in results
    assert results.keys().isdisjoint(ADDED_RULES)


def test_rules_can_be_ignored():
    chan = channel(sensitivity=SENSOR_GAIN * DIGITIZER_GAIN * 2)
    document = document_from_channels([chan])
    assert 430 in Validator().validate(document)
    assert 430 not in Validator(ignore_rules=[430]).validate(document)


# ------------------------------------------------------------------ one case per rule


def _sensitivity_mismatch():
    return channel(sensitivity=SENSOR_GAIN * DIGITIZER_GAIN * 1.2)


def _normalization_off():
    stage = sensor()
    stage.filter.a0 *= 1.1
    return channel(stage, digitizer(), fir())


def _fir_sum_off():
    return channel(sensor(), digitizer(), fir(coefficients=(0.5, 1.0, 0.5)))


def _gain_frequency_above_nyquist():
    stage = fir()
    stage.gain = Gain(1.0, 150.0)
    return channel(sensor(), digitizer(), stage)


def _missing_conjugate():
    pz = PolesZeros(LAPLACE_RADIANS, [], [complex(-0.037, 0.037), complex(-251.3, 0)])
    return channel(sensor(filter=normalized(pz, 1.0)))


def _unstable_pole():
    pz = PolesZeros(Z_TRANSFORM, [], [1.5 + 0j])
    stage = Stage(3, "COUNTS", "COUNTS", pz, Decimation(200.0, 1), Gain(1.0, 0.0))
    return channel(sensor(), digitizer(), stage)


def _fir_delay_off():
    return channel(sensor(), digitizer(), fir(delay=0.02))


def _bad_response_list():
    values = ResponseList([1.0, 0.1], [1.0, 1.0], [0.0, 0.0])
    return channel(Stage(1, "M/S", "COUNTS", values))


@pytest.mark.parametrize(
    ("make", "expected"),
    [
        (_sensitivity_mismatch, (430, "Warning")),
        (_normalization_off, (431, "Warning")),
        (_fir_sum_off, (432, "Warning")),
        (_gain_frequency_above_nyquist, (433, "Warning")),
        (_missing_conjugate, (434, "Warning")),
        (_unstable_pole, (435, "Error")),
        (_fir_delay_off, (436, "Warning")),
        (_bad_response_list, (437, "Warning")),
    ],
)
def test_each_rule_reports_its_check(make, expected):
    chan = make()
    rule_id = expected[0]
    assert expected in found(chan)
    reported = [v.description for v in violations(chan) if v.rule_id == rule_id]
    assert reported == [f.message for f in check_response(chan, rules=(rule_id,))]


# ------------------------------------------------------------------ RESP and SAC PZ input


def test_converted_document():
    [chan] = [c for c in read_response(RESPONSES / "pz_hz_fir_odd.resp")]
    document = document_from_channels([chan])
    assert document.response_only and document.skipped_rules == {411, 421}
    [network] = document.networks
    [converted] = network.stations[0].channels
    assert (network.code, converted.code, converted.location_code) == ("SY", "BHZ", "00")
    assert converted.evaluation is chan
    first = converted.response.stages[0]
    assert first.poles_zeros.pz_transfer_function_type == "LAPLACE (HERTZ)"
    assert (first.poles_zeros.input_units.name, first.poles_zeros.output_units.name) == ("m/s", "V")


def test_response_only_documents_get_response_rules_only():
    # RESP has no coordinates or station dates: the 1xx-3xx rules would report them missing.
    results = validate(RESPONSES / "pz_hz_fir_odd.resp")
    assert sorted(results) == [431, 432]


def test_sacpz_sensitivity_and_skipped_rules():
    document = read_file(RESPONSES / "sacpz_II_PFO_BHZ.pz")
    assert document.skipped_rules == {411, 420, 421, 431, 433}
    response = document.networks[0].stations[0].channels[0].response
    assert response.instrument_sensitivity.value == response.stages[0].stage_gain.value
    assert Validator().validate(document) == {}


def test_validate_bytes_of_each_format():
    assert validate((RESPONSES / "pz_hz_fir_odd.resp").read_bytes()).keys() == {431, 432}
    assert validate(data("pass.xml").read_bytes(), ignore_warnings=True) == {}
    with pytest.raises(UnrecognizedFileError):
        validate(b"neither format")


def test_command_line_reads_resp(capsys, tmp_path):
    assert main([str(RESPONSES / "pz_hz_fir_odd.resp"), "--ignore-rules", "432"]) == 0
    out = capsys.readouterr().out
    assert out.startswith(
        "431,Warning,SY,SYN1,BHZ,00,2000-01-01T00:00:00,,[stage 01] NormalizationFactor 2.5 "
    )
    assert "432," not in out
    for name in ("RESP.IU.ANMO.00.BHZ", "station-3.xml"):
        (tmp_path / name).write_bytes((RESPONSES / name).read_bytes())
    (tmp_path / "notes.txt").write_text("not a response")
    assert main([str(tmp_path), "--ignore-warnings", "--offline"]) == 0
    captured = capsys.readouterr()
    assert captured.out.count("PASSED") == 2 and "Skipping" in captured.err


def test_iir_without_numerators_and_infinite_rate_do_not_stop_validation():
    numerator = '<Numerator minusError="0.00000" plusError="0.00000">1.00000</Numerator>'
    xml = data("pass.xml").read_text()
    assert numerator in xml and "<InputSampleRate>512000.0</InputSampleRate>" in xml
    no_numerator = xml.replace(numerator, "<Denominator>1.0</Denominator>", 1)
    assert 433 in validate(no_numerator.encode())
    infinite_rate = xml.replace(
        "<InputSampleRate>512000.0</InputSampleRate>", "<InputSampleRate>INF</InputSampleRate>", 1
    )
    assert isinstance(validate(infinite_rate.encode()), dict)


SAC_PZ_GEOPHONE = """* NETWORK   (KNETWK): XX
* STATION    (KSTNM): GEO
* LOCATION   (KHOLE):
* CHANNEL   (KCMPNM): EHZ
* START             : 2020-01-01T00:00:00
* INPUT UNIT        : M
* OUTPUT UNIT       : COUNTS
ZEROS 3
POLES 2
-19.99 20.4
-19.99 -20.4
CONSTANT 1.0e9
"""


def test_sacpz_gain_frequency_is_not_checked():
    # The reader normalizes SAC PZ at 1 Hz, below this 4.5 Hz geophone's passband.
    assert validate(SAC_PZ_GEOPHONE.encode()) == {}
    [geophone] = parse_response(SAC_PZ_GEOPHONE)
    assert 433 in rule_ids(geophone)


def test_large_unrecognized_file_is_not_read_whole(tmp_path, monkeypatch):
    import stationxml_validator.convert as convert

    sizes = []
    response_format = convert.response_format
    monkeypatch.setattr(
        convert,
        "response_format",
        lambda content: sizes.append(len(content)) or response_format(content),
    )
    path = tmp_path / "data.mseed"
    path.write_bytes(b"\0" * 1_000_000)
    with pytest.raises(UnrecognizedFileError):
        read_file(path)
    assert sizes and max(sizes) <= 65536
