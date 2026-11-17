"""Thermodynamic test harness: the last release 0.2 item.

Its value is that it exercises the property package with no transport model in
the way, so a disagreement here is unambiguously thermodynamic.
"""

import pytest

from occs.streams import GasStream, solvent_from_spec
from occs.thermo_harness import (
    adiabatic_equilibrium_stage, bubble_point, total_pressure,
)


def _feed(y_co2=0.0358):
    y = {"CO2": y_co2, "H2O": 0.0740, "O2": 0.1440, "N2": 0.0}
    y["N2"] = 1.0 - sum(v for k, v in y.items() if k != "N2")
    return GasStream(n=640.0, y=y, T=313.15, P=100825.0)


# --- E80: total pressure --------------------------------------------------
def test_water_dominates_the_vapour_below_100C():
    """Which term dominates is itself informative: a warm lean solvent is
    essentially water plus a little CO2, and MEA is negligible."""
    p = total_pressure(0.30, 313.15)
    # water is about 9x the CO2 contribution at 40 degC and a loading of 0.30
    assert p["H2O"] > 5.0 * p["CO2"]
    assert p["MEA"] < 0.01 * p["H2O"]
    assert p["total"] == pytest.approx(p["H2O"] + p["MEA"] + p["CO2"], rel=1e-12)


def test_total_pressure_rises_with_temperature_and_loading():
    assert (
        total_pressure(0.30, 313.15)["total"]
        < total_pressure(0.30, 353.15)["total"]
        < total_pressure(0.30, 393.15)["total"]
    )
    assert (
        total_pressure(0.10, 353.15)["total"]
        < total_pressure(0.40, 353.15)["total"]
    )


# --- E81: bubble point ----------------------------------------------------
def test_bubble_point_inverts_total_pressure():
    for loading in (0.10, 0.30, 0.45):
        T = bubble_point(loading, 1.9e5)
        assert total_pressure(loading, T)["total"] == pytest.approx(
            1.9e5, rel=1e-6
        )


def test_bubble_point_falls_as_loading_rises():
    """A richer solvent exerts more CO2, so it reaches a given pressure at a
    lower temperature. This is the same physics that lets a stripper work."""
    temps = [bubble_point(a, 1.9e5) for a in (0.10, 0.30, 0.50)]
    assert temps == sorted(temps, reverse=True)


def test_unreachable_pressure_is_reported():
    with pytest.raises(ValueError, match="does not reach"):
        bubble_point(0.05, 80e5)


# --- E82: adiabatic stage -------------------------------------------------
def test_stage_reaches_equilibrium_exactly():
    liquid = solvent_from_spec(60e3 / 3600, 0.30, 0.20, 313.15, 100825.0)
    r = adiabatic_equilibrium_stage(_feed(), liquid)
    assert r.p_co2_gas_out == pytest.approx(r.p_co2_equilibrium, rel=1e-6)


def test_stage_temperature_rise_is_physical():
    """A transport-free bound on the bulge the rate-based column should give."""
    liquid = solvent_from_spec(100e3 / 3600, 0.30, 0.20, 313.15, 100825.0)
    r = adiabatic_equilibrium_stage(_feed(), liquid)
    assert 3.0 < r.dT_liquid < 25.0
    assert r.loading_out > 0.20
    assert 60e3 < r.dh_absorption < 100e3


def test_more_solvent_absorbs_more_and_ends_leaner():
    """More solvent always absorbs more and ends at a lower loading. The
    temperature rise is NOT monotone once the gas's heat capacity is counted
    (release 0.5): at small L/G the equilibrium limits absorption and the gas
    carries a large share of the heat, so the rise peaks at intermediate flow
    and only falls monotonically beyond it. Through 0.4 this test asserted a
    monotone fall, which was an artefact of leaving the gas out."""
    out = []
    for flow in (30e3, 60e3, 120e3, 240e3):
        liquid = solvent_from_spec(flow / 3600, 0.30, 0.20, 313.15, 100825.0)
        out.append(adiabatic_equilibrium_stage(_feed(), liquid))
    assert [r.n_co2_transferred for r in out] == sorted(
        r.n_co2_transferred for r in out
    )
    assert [r.loading_out for r in out] == sorted(
        (r.loading_out for r in out), reverse=True
    )
    tail = [r.dT_liquid for r in out[1:]]
    assert tail == sorted(tail, reverse=True)


def test_stage_energy_balance_includes_the_gas():
    """E82 closes on BOTH phases, and a hotter gas gives a hotter outlet."""
    from occs.properties import gas

    liquid = solvent_from_spec(60e3 / 3600, 0.30, 0.20, 313.15, 100825.0)
    feed = _feed()
    r = adiabatic_equilibrium_stage(feed, liquid)
    c_gas = feed.n * gas.cp_mol_mix(feed.y, feed.T)
    released = r.n_co2_transferred * r.dh_absorption
    absorbed = (liquid.mass_flow * 3700.0 + c_gas) * (r.T_out - 313.15)
    assert released == pytest.approx(absorbed, rel=1e-9)

    hot = _feed()
    hot.T = 333.15
    assert adiabatic_equilibrium_stage(hot, liquid).T_out > r.T_out


def test_fresh_solvent_has_a_bubble_point():
    """Loading 0 raised 'loading must be positive' through 0.4."""
    assert total_pressure(0.0, 373.15)["CO2"] == 0.0
    assert 370.0 < bubble_point(0.0, 101325.0) < 385.0


def test_stage_co2_balance_closes():
    liquid = solvent_from_spec(60e3 / 3600, 0.30, 0.20, 313.15, 100825.0)
    feed = _feed()
    r = adiabatic_equilibrium_stage(feed, liquid)
    gained = liquid.n_mea * (r.loading_out - liquid.loading)
    assert gained == pytest.approx(r.n_co2_transferred, rel=1e-9)


def test_too_rich_a_solvent_is_rejected():
    liquid = solvent_from_spec(60e3 / 3600, 0.30, 0.56, 313.15, 100825.0)
    with pytest.raises(ValueError, match="too rich"):
        adiabatic_equilibrium_stage(_feed(), liquid)
