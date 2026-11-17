"""Units are a boundary concern; these tests pin the conversions."""

import math

import pytest

from occs.units import UnitError, from_si, quantity, to_si


def test_pressure_and_temperature():
    assert to_si(1.0, "bar") == pytest.approx(1e5)
    assert to_si(30.0, "mbar") == pytest.approx(3000.0)
    assert to_si(0.0, "degC") == pytest.approx(273.15)
    # 1 mm water column = 9.80665 Pa; marine backpressure limits are often
    # quoted in mmWC, so this conversion matters.
    assert to_si(300.0, "mmWC") == pytest.approx(2942.0, rel=1e-3)


def test_specific_quantities():
    # 180 g/kWh -> kg/J
    assert to_si(180.0, "g/kWh") == pytest.approx(180e-3 / 3.6e6)
    # 3.6 GJ/t -> J/kg
    assert to_si(3.6, "GJ/t") == pytest.approx(3.6e6)
    # 226 kWh/t -> J/kg
    assert to_si(226.0, "kWh/t") == pytest.approx(226 * 3.6e6 / 1000.0)


@pytest.mark.parametrize(
    "value,unit",
    [(1.0, "bar"), (350.0, "degC"), (64729.0, "kg/h"), (3.6, "GJ/t")],
)
def test_round_trip(value, unit):
    assert from_si(to_si(value, unit), unit) == pytest.approx(value)


def test_quantity_forms_agree():
    assert quantity([30.0, "mbar"]) == pytest.approx(3000.0)
    assert quantity({"value": 30.0, "unit": "mbar"}) == pytest.approx(3000.0)
    assert quantity(3000.0) == pytest.approx(3000.0)


def test_unknown_unit_raises():
    with pytest.raises(UnitError):
        to_si(1.0, "furlongs/fortnight")
