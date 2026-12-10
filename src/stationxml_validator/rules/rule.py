"""A numbered rule bound to the condition that implements it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..conditions.base import Condition
    from ..restrictions import Restriction
    from .violation import Severity


@dataclass(frozen=True)
class Rule:
    id: int
    condition: Condition

    @property
    def description(self) -> str:
        return self.condition.description

    @property
    def severities(self) -> tuple[Severity, ...]:
        return self.condition.severities

    @property
    def restrictions(self) -> tuple[Restriction, ...]:
        return self.condition.restrictions
