"""The registered validation rules, grouped by the level they apply to.

Rules 1xx apply to networks, 2xx to stations, 3xx to channels and 4xx to channel
responses. Rules 322, 406, 417, 424 and 425 have conditions but are not registered.
Rules 430-437 (:data:`ADDED_RULES`) check response values numerically; the Java
StationXML Validator does not have them.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from .conditions import (
    AzimuthDipCondition,
    CalibrationUnitCondition,
    CodeCondition,
    Condition,
    ConjugateCondition,
    DecimationCondition,
    DecimationSampleRateCondition,
    DecimationStageGainCondition,
    DigitalFilterCondition,
    DistanceCondition,
    EastOrientationCondition,
    EmptySensitivityCondition,
    EpochOverlapCondition,
    EpochRangeCondition,
    FirDelayCondition,
    FirSumCondition,
    FrequencyCondition,
    GainFrequencyCondition,
    InstrumentSensitivityCondition,
    LocationCodeCondition,
    MissingDecimationCondition,
    NormalizationCondition,
    NorthOrientationCondition,
    PolesZerosCondition,
    PolynomialCondition,
    ResponseListCondition,
    ResponseListValuesCondition,
    SampleRateCondition,
    SeismometerUnitsCondition,
    SensitivityResponseCondition,
    SensorCondition,
    StabilityCondition,
    StageGainNonZeroCondition,
    StageGainProductCondition,
    StageSequenceCondition,
    StageUnitCondition,
    StartTimeCondition,
    StationElevationCondition,
    UnitCondition,
    VerticalOrientationCondition,
)
from .model import Channel, Network, Response, Station
from .restrictions import C1_C2, C1_C2_R1
from .rules.rule import Rule

#: The node types rules apply to, in the order the validator evaluates them.
LEVELS: tuple[type, ...] = (Network, Station, Channel, Response)

#: Rules that the Java StationXML Validator does not have.
ADDED_RULES: frozenset[int] = frozenset(range(430, 438))

_CODE = "[A-Z0-9]"


def default_rules() -> list[tuple[int, type, Condition]]:
    """The standard rules as ``(rule_id, level, condition)``."""
    # fmt: off
    return [
        (101, Network, CodeCondition(
            "Network code is 1 or 2 characters, each A-Z or 0-9.",
            pattern=_CODE + "{1,2}")),
        (110, Network, StartTimeCondition(
            "If a network has both startDate and endDate, endDate is after startDate.")),
        (111, Network, EpochOverlapCondition(
            "Stations of a network with the same code have epochs that do not overlap. An epoch may start when another ends.")),
        (112, Network, EpochRangeCondition(
            "Each station's epoch lies within its network's: the station starts no earlier than the network, and if the network has an endDate, the station has an endDate no later. Not checked when the network has no startDate.")),

        (201, Station, CodeCondition(
            "Station code is 1 to 5 characters, each A-Z or 0-9.",
            pattern=_CODE + "{1,5}")),
        (210, Station, StartTimeCondition(
            "Station has a startDate, and endDate, if given, is after it.")),
        (211, Station, EpochOverlapCondition(
            "Channels of a station with the same code and location code have epochs that do not overlap. An epoch may start when another ends.")),
        (212, Station, EpochRangeCondition(
            "Each channel's epoch lies within its station's: the channel starts no earlier than the station, and if the station has an endDate, the channel has an endDate no later. Not checked when the station has no startDate.")),
        (222, Station, DistanceCondition(
            "Each channel is within 1 km of its station, by great-circle distance. Missing coordinates are also a warning.",
            margin_km=1)),
        (223, Station, StationElevationCondition(
            "Each channel's Elevation is within 1000 m of its station's. Not checked when either has no Elevation.")),

        (301, Channel, CodeCondition(
            "Channel code is 3 characters, each A-Z or 0-9.",
            pattern=_CODE + "{3}")),
        (302, Channel, LocationCodeCondition(
            "Location code is empty, 1 or 2 characters each A-Z or 0-9, two spaces, or \"--\".",
            pattern="[A-Z0-9]{0,2}|  |--")),
        (303, Channel, CalibrationUnitCondition(
            "CalibrationUnits, if given, has a Name from the unit table (--units). A warning when the Name differs from a unit only in case.",
            required=False)),
        (304, Channel, SensorCondition(
            "Channel has a Sensor with a Description that is not blank.")),
        (305, Channel, SampleRateCondition(
            "A channel with a Response has a SampleRate, and it is not 0.",
            restrictions=C1_C2)),
        (310, Channel, StartTimeCondition(
            "Channel has a startDate, and endDate, if given, is after it.")),
        (320, Channel, AzimuthDipCondition(
            "A channel whose instrument code (the second letter of the channel code) is H, L, M or N has an Azimuth and a Dip.",
            restrictions=C1_C2)),
        (321, Channel, SeismometerUnitsCondition(
            "For a channel with instrument code H or L, the first stage's input units are m/s, cm/s, mm/s, um/s or nm/s and the last stage's output units are count or counts, in any case. Not checked when those units are missing.",
            restrictions=C1_C2)),
        (332, Channel, NorthOrientationCondition(
            "An N channel has an Azimuth from 355 through 360, 0 through 5, or 175 through 185, and a Dip from -5 through 5.",
            restrictions=C1_C2)),
        (333, Channel, EastOrientationCondition(
            "An E channel has an Azimuth from 85 through 95 or 265 through 275, and a Dip from -5 through 5.",
            restrictions=C1_C2)),
        (334, Channel, VerticalOrientationCondition(
            "A Z channel has an Azimuth from 355 through 360 or 0 through 5, and a Dip from -90 through -85 or 85 through 90.",
            restrictions=C1_C2)),

        (401, Response, StageSequenceCondition(
            "Stages are numbered 1, 2, 3 and so on, in order. A response numbered from 0 gets a single error.",
            restrictions=C1_C2)),
        (402, Response, UnitCondition(
            "Each stage's input and output units are given and are in the unit table (--units). A warning when a unit differs from the table only in case.",
            restrictions=C1_C2)),
        (403, Response, StageUnitCondition(
            "Each stage's input units equal the output units of the closest earlier stage that has units, matching case.",
            restrictions=C1_C2)),
        (404, Response, DigitalFilterCondition(
            "Each digital stage, that is FIR, Coefficients of type DIGITAL or PolesZeros of type DIGITAL (Z-TRANSFORM), has both Decimation and StageGain.",
            restrictions=C1_C2)),
        (405, Response, ResponseListCondition(
            "A response with a ResponseList stage also has a PolesZeros, Coefficients or FIR stage.",
            restrictions=C1_C2)),
        (410, Response, EmptySensitivityCondition(
            "InstrumentSensitivity, if given, has a Value other than 0.",
            restrictions=C1_C2_R1)),
        (411, Response, FrequencyCondition(
            "InstrumentSensitivity Frequency is no more than half the channel SampleRate (the Nyquist frequency).")),
        (412, Response, StageGainProductCondition(
            "When every stage has a StageGain at the InstrumentSensitivity Frequency, the product of the stage gains is within 5% of the InstrumentSensitivity Value, comparing magnitudes.",
            restrictions=C1_C2_R1)),
        (413, Response, StageGainNonZeroCondition(
            "Each stage other than a Polynomial has a StageGain with a Value other than 0 and a Frequency.",
            restrictions=C1_C2_R1)),
        (414, Response, PolesZerosCondition(
            "A PolesZeros stage with a zero at the origin (0, 0) is not normalized at 0 Hz: neither the InstrumentSensitivity Frequency nor the stage's StageGain Frequency is 0.",
            restrictions=C1_C2_R1)),
        (415, Response, PolynomialCondition(
            "A response with a Polynomial stage has an InstrumentPolynomial.",
            restrictions=C1_C2)),
        (416, Response, InstrumentSensitivityCondition(
            "A response with stages but no Polynomial stage has an InstrumentSensitivity.",
            restrictions=C1_C2)),
        (420, Response, MissingDecimationCondition(
            "A response with stages has a Decimation in at least one stage.",
            restrictions=C1_C2_R1)),
        (421, Response, DecimationSampleRateCondition(
            "The last Decimation's InputSampleRate divided by its Factor equals the channel SampleRate, within 0.0001. A warning when the channel has no SampleRate or the response has no Decimation.",
            restrictions=C1_C2_R1)),
        (422, Response, DecimationCondition(
            "Each Decimation has an InputSampleRate above 0 and a Factor of 1 or more, and its InputSampleRate equals the previous Decimation's InputSampleRate divided by its Factor, within 0.001.",
            restrictions=C1_C2_R1)),
        (423, Response, DecimationStageGainCondition(
            "A stage with both Decimation and StageGain also has a PolesZeros, Coefficients, ResponseList or FIR filter.",
            restrictions=C1_C2)),

        (430, Response, SensitivityResponseCondition(
            "The InstrumentSensitivity Value is within 5% of the product of the stage gains, each carried to the InstrumentSensitivity Frequency through the response of its stage, comparing magnitudes. Unlike 412, includes stages whose gains are given at other frequencies. Not reported where 411, 412 or 413 applies. A response that cannot be evaluated gets a 430 warning and no 431 to 437 checks. Rules 430 to 437 skip responses whose stages are numbered from 0.",
            restrictions=C1_C2_R1)),
        (431, Response, NormalizationCondition(
            "A LAPLACE PolesZeros stage's NormalizationFactor gives a gain of 1, within 2%, at its NormalizationFrequency. The message notes when PzTransferFunctionType looks to have Hz and rad/s swapped.",
            restrictions=C1_C2_R1)),
        (432, Response, FirSumCondition(
            "FIR coefficients sum to 1, within 0.02. The message notes a high-pass filter when they sum to about 0.",
            restrictions=C1_C2_R1)),
        (433, Response, GainFrequencyCondition(
            "A stage's StageGain Frequency is below the output Nyquist frequency of a digital stage, and within 3 dB of the stage's passband.",
            restrictions=C1_C2_R1)),
        (434, Response, ConjugateCondition(
            "Complex poles and zeros of a PolesZeros stage occur in conjugate pairs.",
            restrictions=C1_C2_R1)),
        (435, Response, StabilityCondition(
            "Poles of a PolesZeros stage are stable: real part below 0 for LAPLACE, modulus below 1 for DIGITAL (Z-TRANSFORM). A pole on that boundary is a warning instead, except an integrator, a LAPLACE pole at 0 or a DIGITAL pole at 1, which is accepted.",
            restrictions=C1_C2_R1)),
        (436, Response, FirDelayCondition(
            "The Decimation Delay of a symmetric FIR stage is half its length, (number of coefficients - 1) / 2 input samples, within one sample.",
            restrictions=C1_C2_R1)),
        (437, Response, ResponseListValuesCondition(
            "ResponseList frequencies are positive and increasing, amplitudes are finite and not negative, and phases are finite.",
            restrictions=C1_C2_R1)),
    ]
    # fmt: on


class RuleRegistry:
    """Rules by id, grouped by the level they apply to (one of :data:`LEVELS`).

    Starts with :func:`default_rules`, less ``ignore_rules``.
    """

    def __init__(self, ignore_rules: Iterable[int] = ()) -> None:
        self.by_level: dict[type, dict[int, Rule]] = {level: {} for level in LEVELS}
        ignore = set(ignore_rules)
        for rule_id, level, condition in default_rules():
            if rule_id not in ignore:
                self.add(rule_id, condition, level)

    def add(self, rule_id: int, condition: Condition, level: type) -> Rule:
        """Register ``condition`` as rule ``rule_id`` for ``level``, replacing any rule with that id."""
        if level not in self.by_level:
            raise ValueError(f"Rules cannot apply to {level.__name__}")
        self.remove(rule_id, missing_ok=True)
        rule = Rule(rule_id, condition)
        self.by_level[level][rule_id] = rule
        return rule

    def remove(self, rule_id: int, *, missing_ok: bool = False) -> Rule | None:
        """Remove and return a rule; raise :class:`KeyError` if absent unless ``missing_ok``."""
        for rules in self.by_level.values():
            if rule_id in rules:
                return rules.pop(rule_id)
        if missing_ok:
            return None
        raise KeyError(rule_id)

    def get(self, rule_id: int) -> Rule | None:
        for rules in self.by_level.values():
            if rule_id in rules:
                return rules[rule_id]
        return None

    def __contains__(self, rule_id: object) -> bool:
        return any(rule_id in rules for rules in self.by_level.values())

    def __iter__(self) -> Iterator[Rule]:
        """Every rule, sorted by id."""
        rules = [rule for level in self.by_level.values() for rule in level.values()]
        return iter(sorted(rules, key=lambda rule: rule.id))

    def __len__(self) -> int:
        return sum(len(rules) for rules in self.by_level.values())
