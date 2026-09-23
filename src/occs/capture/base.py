"""The CaptureUnit interface and its result type."""

from __future__ import annotations

import abc
from dataclasses import dataclass, field

from ..streams import GasStream


@dataclass
class CaptureResult:
    """What every capture technology must report.

    Uniform across technologies so that a solvent absorber and a membrane
    cascade can be compared on the ship's terms rather than on their own.
    Every duty is a positive requirement.
    """

    # --- streams ----------------------------------------------------------
    treated_gas: GasStream
    co2_captured: float              # kg/s
    co2_product_purity: float        # mole fraction CO2 in the product
    co2_product_pressure: float      # Pa

    # --- duties -----------------------------------------------------------
    electrical_duty: float = 0.0     # W
    thermal_duty: float = 0.0        # W
    cooling_duty: float = 0.0        # W
    gas_side_dP: float = 0.0         # Pa

    # --- physical envelope -------------------------------------------------
    footprint: float = 0.0           # m2
    height: float = 0.0              # m
    dry_mass: float = 0.0            # kg

    # --- transparency ------------------------------------------------------
    detail: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    provisional: list[str] = field(default_factory=list)

    @property
    def capture_fraction(self) -> float:
        inlet = self.detail.get("co2_in_mass")
        return self.co2_captured / inlet if inlet else float("nan")

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


class CaptureUnit(abc.ABC):
    """A capture technology sized and evaluated at one operating point."""

    #: Short technology label used in reports.
    kind: str = "abstract"

    @abc.abstractmethod
    def solve(self, exhaust: GasStream) -> CaptureResult:
        """Evaluate the unit for the given conditioned exhaust stream."""

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<{type(self).__name__} kind={self.kind!r}>"
