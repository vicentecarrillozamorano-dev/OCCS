"""Unit handling -- strictly a boundary concern.

Design rule (docs/theory.md section 1.2): units are parsed and converted at
the I/O boundary only. Everything inside the package is plain SI floats. No
unit-bearing object ever enters a residual evaluation or a solver, because
that would break both performance and the flat interface that the Simulink
map generator needs.
"""

from __future__ import annotations

# multiplicative factor to SI, and additive offset applied after scaling
_FACTORS: dict[str, tuple[float, float]] = {
    # pressure -> Pa
    "Pa": (1.0, 0.0), "kPa": (1e3, 0.0), "MPa": (1e6, 0.0),
    "bar": (1e5, 0.0), "mbar": (1e2, 0.0), "atm": (101325.0, 0.0),
    "mmH2O": (9.80665, 0.0), "mmWC": (9.80665, 0.0),
    # temperature -> K
    "K": (1.0, 0.0), "degC": (1.0, 273.15), "C": (1.0, 273.15),
    # mass flow -> kg/s
    "kg/s": (1.0, 0.0), "kg/h": (1.0 / 3600.0, 0.0),
    "t/h": (1000.0 / 3600.0, 0.0), "t/d": (1000.0 / 86400.0, 0.0),
    # power / energy
    "W": (1.0, 0.0), "kW": (1e3, 0.0), "MW": (1e6, 0.0),
    "J": (1.0, 0.0), "kJ": (1e3, 0.0), "MJ": (1e6, 0.0), "GJ": (1e9, 0.0),
    "J/s": (1.0, 0.0), "GJ/h": (1e9 / 3600.0, 0.0),
    # specific
    "g/kWh": (1e-3 / 3.6e6, 0.0),      # -> kg/J
    "kg/kWh": (1.0 / 3.6e6, 0.0),      # -> kg/J
    "GJ/t": (1e9 / 1000.0, 0.0),       # -> J/kg
    "MJ/kg": (1e6, 0.0),               # -> J/kg
    "kWh/t": (3.6e6 / 1000.0, 0.0),    # -> J/kg
    # density, heat capacity, molar flow, composition  [0.5]
    "kg/m3": (1.0, 0.0), "kg/m2": (1.0, 0.0),
    "J/(kg K)": (1.0, 0.0), "kJ/(kg K)": (1e3, 0.0),
    "J/kg/K": (1.0, 0.0), "kJ/kg/K": (1e3, 0.0),
    "mol/s": (1.0, 0.0), "kmol/h": (1000.0 / 3600.0, 0.0),
    "mol%": (0.01, 0.0), "vol%": (0.01, 0.0),
    # geometry / misc
    "m": (1.0, 0.0), "mm": (1e-3, 0.0), "m2": (1.0, 0.0), "m3": (1.0, 0.0),
    "s": (1.0, 0.0), "h": (3600.0, 0.0), "d": (86400.0, 0.0),
    "-": (1.0, 0.0), "": (1.0, 0.0), "frac": (1.0, 0.0),
    "%": (0.01, 0.0), "ppm": (1e-6, 0.0),
    # mass, heat-transfer coefficient, area density  [0.8]
    "kg": (1.0, 0.0), "t": (1000.0, 0.0),
    "W/(m2 K)": (1.0, 0.0), "W/m2/K": (1.0, 0.0), "kW/(m2 K)": (1e3, 0.0),
    "m2/m3": (1.0, 0.0),
}


class UnitError(ValueError):
    """Raised for an unknown or malformed unit string."""


def to_si(value: float, unit: str) -> float:
    """Convert ``value`` expressed in ``unit`` to SI."""
    try:
        factor, offset = _FACTORS[unit]
    except KeyError as exc:
        raise UnitError(
            f"unknown unit {unit!r}; known units: {sorted(_FACTORS)}"
        ) from exc
    return value * factor + offset


def from_si(value: float, unit: str) -> float:
    """Convert an SI ``value`` into ``unit`` (inverse of :func:`to_si`)."""
    try:
        factor, offset = _FACTORS[unit]
    except KeyError as exc:
        raise UnitError(f"unknown unit {unit!r}") from exc
    return (value - offset) / factor


def quantity(spec) -> float:
    """Parse a case-file quantity into SI.

    Accepts a bare number (assumed already SI), ``[value, unit]``, or
    ``{"value": v, "unit": u}``. Bare numbers are permitted so that
    dimensionless inputs stay readable, but every dimensional input in a
    shipped case file carries its unit explicitly.
    """
    if isinstance(spec, (int, float)):
        return float(spec)
    if isinstance(spec, (list, tuple)):
        if len(spec) != 2:
            raise UnitError(f"expected [value, unit], got {spec!r}")
        return to_si(float(spec[0]), str(spec[1]))
    if isinstance(spec, dict):
        if "value" not in spec:
            raise UnitError(f"quantity dict needs a 'value' key: {spec!r}")
        return to_si(float(spec["value"]), str(spec.get("unit", "-")))
    raise UnitError(f"cannot interpret quantity {spec!r}")


#: Units that express no dimension. A bare number is accepted for a field
#: whose natural unit is one of these; for every other field, release 0.5
#: requires ``[value, unit]``. Through 0.4 a bare number was silently taken
#: as SI, so ``"q_reboiler_specific": 3.6`` meant 3.6 J/kg, and the ship
#: appeared to capture CO2 for free.
DIMENSIONLESS = frozenset({"-", "", "frac", "%", "ppm", "mol%", "vol%"})

#: Units allowed for a temperature DIFFERENCE. "degC" is refused there,
#: because to_si would add 273.15 to an approach temperature.
DELTA_T_UNITS = frozenset({"K"})


def unit_of(spec) -> str | None:
    """The unit string of a case-file quantity, or None for a bare number."""
    if isinstance(spec, (list, tuple)) and len(spec) == 2:
        return str(spec[1])
    if isinstance(spec, dict):
        return str(spec.get("unit", "-"))
    return None
