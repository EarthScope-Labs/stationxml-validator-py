"""Numerical conditions on channel responses (rules 430-437).

Each condition runs one check of :mod:`seismic_response.checks` on the channel's response
in the evaluation model (``Channel.evaluation``), which holds the coefficients,
normalization and delays as stated.
"""

from __future__ import annotations

from seismic_response import checks

from ..model import Channel, Response
from ..rules.violation import Severity, Violation
from .base import Condition

_SEVERITY = {checks.ERROR: Violation.error, checks.WARNING: Violation.warning}


class NumericCondition(Condition):
    """A check of the channel's evaluation model; channels without one pass.

    Responses with a stage numbered 0 (rule 401) pass, as stage 0 is the sensitivity in
    the evaluation model. Subclasses set ``rule``, the :data:`seismic_response.checks.CHECKS` id.
    """

    rule: int
    severities = (Severity.WARNING,)

    def evaluate_response(self, channel: Channel, response: Response) -> list[Violation]:
        if channel.evaluation is None or any(s.number == 0 for s in response.stages):
            return []
        return [
            _SEVERITY[f.severity](f.message)
            for f in checks.check_response(
                channel.evaluation, rules=(self.rule,), defer=(411, 412, 413)
            )
        ]


class SensitivityResponseCondition(NumericCondition):
    """Rule 430: the stage gains, carried to the sensitivity frequency, give the sensitivity.

    Also reports channels whose response could not be read for the numerical rules.
    """

    rule = 430

    def evaluate_response(self, channel: Channel, response: Response) -> list[Violation]:
        if channel.evaluation_error is not None:
            return [Violation.warning(f"Response not checked: {channel.evaluation_error}")]
        return super().evaluate_response(channel, response)


class NormalizationCondition(NumericCondition):
    """Rule 431: a Laplace PolesZeros stage has unity gain at its normalization frequency."""

    rule = 431


class FirSumCondition(NumericCondition):
    """Rule 432: FIR coefficients sum to 1 (unity gain at 0 Hz)."""

    rule = 432


class GainFrequencyCondition(NumericCondition):
    """Rule 433: the gain frequency is below the stage's output Nyquist frequency and in the passband."""

    rule = 433


class ConjugateCondition(NumericCondition):
    """Rule 434: complex poles and zeros come in conjugate pairs, counting multiplicity."""

    rule = 434


class StabilityCondition(NumericCondition):
    """Rule 435: poles lie in the left half-plane (Laplace) or inside the unit circle (Z-transform)."""

    rule = 435
    severities = (Severity.ERROR, Severity.WARNING)


class FirDelayCondition(NumericCondition):
    """Rule 436: the delay of a symmetric FIR is half its length, within one input sample."""

    rule = 436


class ResponseListValuesCondition(NumericCondition):
    """Rule 437: ResponseList frequencies are positive and increase; amplitudes and phases are valid."""

    rule = 437
