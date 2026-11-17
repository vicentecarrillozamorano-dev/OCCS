"""Quench mass and energy balances, and the direction of water transfer."""

import pytest

from occs import conditioning
from occs.constants import MW
from occs.properties import gas
from occs.streams import GasStream


def _marine_exhaust(y_h2o=0.0273, T=613.15):
    y = {"CO2": 0.0376, "H2O": y_h2o, "O2": 0.1555,
         "SO2": 0.00004, "N2": 0.0}
    y["N2"] = 1.0 - sum(v for k, v in y.items() if k != "N2")
    return GasStream(n=624.0, y=y, T=T, P=101325.0)


def test_dry_marine_exhaust_evaporates_rather_than_condenses():
    """The counter-intuitive marine result (E21).

    At lambda ~ 4 the exhaust dew point is near 23 degC, below a 40 degC quench
    outlet, so a seawater direct-contact cooler ADDS water. Coal-flue-gas
    intuition -- that the quench is a condenser -- is wrong here.
    """
    st = _marine_exhaust()
    res = conditioning.quench(st, 313.15, dP=500.0, strict=False)
    assert res.mode == "evaporative"
    assert res.dew_point_in < 300.0
    assert res.water_makeup_mass > 0.0
    assert res.water_condensed_mass == 0.0


def test_wet_gas_condenses():
    """A saturated feed must condense, i.e. the sign logic works both ways."""
    st = _marine_exhaust(y_h2o=0.15)
    res = conditioning.quench(st, 313.15, dP=0.0, strict=False)
    assert res.mode == "condensing"
    assert res.water_condensed_mass > 0.0


def test_gas_leaves_saturated():
    st = _marine_exhaust()
    res = conditioning.quench(st, 313.15, strict=False)
    assert res.relative_humidity_out == pytest.approx(1.0, rel=1e-9)


def test_dry_component_molar_flows_are_conserved():
    """Only water may change; every other species is untouched by a quench."""
    st = _marine_exhaust()
    res = conditioning.quench(st, 313.15, strict=False)
    for sp in ("CO2", "O2", "N2", "SO2"):
        assert res.gas_out.species_molar_flow(sp) == pytest.approx(
            st.species_molar_flow(sp), rel=1e-10
        )


def test_water_balance_closes():
    st = _marine_exhaust()
    res = conditioning.quench(st, 313.15, strict=False)
    assert (
        res.gas_out.species_molar_flow("H2O") + res.n_water_transferred
    ) == pytest.approx(st.species_molar_flow("H2O"), rel=1e-10)


def test_energy_balance_closes_independently():
    """Recompute the duty from first principles and compare. E22."""
    st = _marine_exhaust()
    res = conditioning.quench(st, 313.15, strict=False)
    h_in = sum(
        st.species_molar_flow(s) * gas.enthalpy_mol(s, st.T, strict=False)
        for s in st.y
    )
    h_out = sum(
        res.gas_out.species_molar_flow(s)
        * gas.enthalpy_mol(s, res.gas_out.T, strict=False)
        for s in res.gas_out.y
    )
    h_liq = res.n_water_transferred * (
        gas.enthalpy_mol("H2O", res.gas_out.T, strict=False)
        - conditioning.dhvap_h2o(res.gas_out.T)
    )
    assert res.cooling_duty == pytest.approx(h_in - h_out - h_liq, rel=1e-12)


def test_evaporation_reduces_the_external_cooling_duty():
    """Evaporative cooling does real work: the duty must be below the purely
    sensible value, because the contact water supplies the latent heat."""
    st = _marine_exhaust()
    res = conditioning.quench(st, 313.15, strict=False)
    sensible = sum(
        st.species_molar_flow(s)
        * (
            gas.enthalpy_mol(s, st.T, strict=False)
            - gas.enthalpy_mol(s, 313.15, strict=False)
        )
        for s in st.y
    )
    assert res.cooling_duty < sensible


def test_watson_dhvap_decreases_and_vanishes_at_tc():
    assert conditioning.dhvap_h2o(300.0) > conditioning.dhvap_h2o(400.0) > 0.0
    assert conditioning.dhvap_h2o(647.096) == 0.0


def test_blower_power():
    st = _marine_exhaust()
    w = conditioning.blower_power(st, 3000.0, 0.70)
    assert w == pytest.approx(st.volumetric_flow * 3000.0 / 0.70)
