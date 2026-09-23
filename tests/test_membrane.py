"""Gas-separation membrane: the Weller-Steiner analytic limit and balances."""

import pytest

from occs.capture.membrane_ws import (
    GPU, MembraneSpec, ScreeningMembrane, compression_work,
    permeate_composition,
)
from occs.constants import MW, R_GAS
from occs.streams import GasStream


def _feed(y_co2=0.036):
    y = {"CO2": y_co2, "H2O": 0.072, "O2": 0.150, "N2": 0.0}
    y["N2"] = 1.0 - sum(v for k, v in y.items() if k != "N2")
    return GasStream(n=640.0, y=y, T=313.15, P=100825.0)


# --- the analytic verification case --------------------------------------
@pytest.mark.parametrize("x", [0.01, 0.036, 0.10, 0.40])
@pytest.mark.parametrize("alpha", [5.0, 30.0, 200.0])
def test_infinite_pressure_ratio_limit(x, alpha):
    """E30 must reduce to y = alpha x / ((1-x) + alpha x) as r -> infinity.

    This is the analytic verification case for the permeator: a closed-form
    limit of the same equation, reached by a different code path (the quadratic
    degenerates).
    """
    expected = alpha * x / ((1.0 - x) + alpha * x)
    assert permeate_composition(x, alpha, 1e12) == pytest.approx(
        expected, rel=1e-6
    )


def test_permeate_is_enriched_and_driving_force_positive():
    x, alpha, r = 0.02, 30.0, 15.0
    y = permeate_composition(x, alpha, r)
    assert y > x
    assert x - y / r > 0.0


def test_weller_steiner_relation_is_satisfied():
    """Substitute the root back into the defining flux-ratio relation."""
    x, alpha, r = 0.025, 30.0, 15.0
    y = permeate_composition(x, alpha, r)
    lhs = y / (1.0 - y)
    rhs = alpha * (x - y / r) / ((1.0 - x) - (1.0 - y) / r)
    assert lhs == pytest.approx(rhs, rel=1e-10)


def test_higher_selectivity_gives_purer_permeate():
    ys = [permeate_composition(0.03, a, 15.0) for a in (10.0, 30.0, 100.0)]
    assert ys[0] < ys[1] < ys[2]


def test_separation_collapses_as_the_pressure_ratio_approaches_one():
    """With r -> 1 the driving force vanishes and enrichment goes to unity.

    The degradation is continuous -- there is no error to raise -- so the
    correct assertion is that the enrichment ratio tends to 1 and the driving
    force tends to 0. A membrane model that still reported useful separation at
    r ~ 1 would be badly wrong, and selectivity alone cannot save it: this is
    the pressure-ratio limitation that makes a low-partial-pressure feed such a
    poor membrane duty.
    """
    x, alpha = 0.036, 30.0
    enrich = [
        permeate_composition(x, alpha, r) / x
        for r in (1.0005, 1.01, 1.2, 2.0, 15.0)
    ]
    assert enrich == sorted(enrich), "enrichment must grow with r"
    assert enrich[0] == pytest.approx(1.0, abs=1e-3)
    assert enrich[-1] > 8.0
    # the selectivity-limited ceiling is never exceeded
    ceiling = alpha / ((1.0 - x) + alpha * x)
    assert all(e <= ceiling * (1.0 + 1e-9) for e in enrich)


def test_driving_force_vanishes_with_the_pressure_ratio():
    x, alpha = 0.036, 30.0
    dfs = [
        x - permeate_composition(x, alpha, r) / r
        for r in (1.0005, 1.01, 1.2, 2.0, 15.0)
    ]
    assert dfs == sorted(dfs)
    assert dfs[0] < 1e-5


# --- compression ----------------------------------------------------------
def test_compression_work_matches_the_closed_form():
    n, T, p1, p2, g, eta = 100.0, 313.15, 1e5, 3e5, 1.38, 0.75
    k = (g - 1.0) / g
    expected = (n * R_GAS * T / eta) * (1.0 / k) * ((p2 / p1) ** k - 1.0)
    assert compression_work(n, T, p1, p2, g, eta) == pytest.approx(expected)


def test_no_work_without_a_pressure_rise():
    assert compression_work(100.0, 300.0, 2e5, 1e5, 1.3, 0.8) == 0.0


# --- the assembled unit ---------------------------------------------------
def test_recovery_target_is_met_and_balances_close():
    spec = MembraneSpec(recovery=0.60)
    res = ScreeningMembrane(spec).solve(_feed())
    d = res.detail
    assert res.capture_fraction == pytest.approx(0.60, rel=1e-6)
    # overall balance, E31
    assert d["stage_cut"] * d["y_permeate"] + (
        1.0 - d["stage_cut"]
    ) * d["x_residue"] == pytest.approx(d["x_feed"], rel=1e-9)
    # CO2 balance
    n_in = d["co2_in_mass"] / MW["CO2"]
    assert (
        res.treated_gas.species_molar_flow("CO2")
        + res.co2_captured / MW["CO2"]
    ) == pytest.approx(n_in, rel=1e-9)


def test_single_stage_purity_is_poor_at_marine_co2_levels():
    """The headline screening finding, pinned as a test.

    At ~3.6 vol% CO2 a single polymeric stage cannot approach the ~95 % purity
    liquefaction needs, however the pressures are set. If a future change makes
    this test pass a high purity, something is wrong with the physics rather
    than the membrane having improved.
    """
    res = ScreeningMembrane(MembraneSpec(recovery=0.60)).solve(_feed())
    assert res.co2_product_purity < 0.30
    assert any("purity" in w for w in res.warnings)


def test_specific_energy_is_large_at_marine_co2_levels():
    res = ScreeningMembrane(MembraneSpec(recovery=0.60)).solve(_feed())
    assert res.detail["specific_energy_kWh_per_t"] > 500.0


def test_richer_feed_is_easier():
    """Separation work must fall steeply as the feed CO2 fraction rises.

    This is the quantitative reason marine exhaust is a hard membrane duty:
    the same module on a 12 vol% coal flue gas performs far better.
    """
    lean = ScreeningMembrane(MembraneSpec()).solve(_feed(0.036))
    rich = ScreeningMembrane(MembraneSpec()).solve(_feed(0.12))
    assert rich.co2_product_purity > lean.co2_product_purity
    assert (
        rich.detail["specific_energy_kWh_per_t"]
        < lean.detail["specific_energy_kWh_per_t"]
    )
    assert rich.detail["specific_area"] < lean.detail["specific_area"]


def test_area_matches_the_permeation_rate():
    """E33 recomputed independently."""
    spec = MembraneSpec()
    res = ScreeningMembrane(spec).solve(_feed())
    d = res.detail
    n_co2_perm = res.co2_captured / MW["CO2"]
    area = n_co2_perm / (spec.permeance_co2 * d["driving_force"])
    assert d["membrane_area"] == pytest.approx(area, rel=1e-12)


def test_area_grows_monotonically_with_recovery():
    """High recovery in a single stage is bought by driving the residue towards
    zero CO2, and the area per tonne captured must grow monotonically as it
    does. Pushing from 60 % to 98 % recovery costs several times the area."""
    rec = (0.30, 0.60, 0.80, 0.90, 0.95, 0.98)
    out = [
        ScreeningMembrane(MembraneSpec(recovery=r)).solve(_feed()).detail
        for r in rec
    ]
    areas = [o["specific_area"] for o in out]
    residues = [o["x_residue"] for o in out]
    assert areas == sorted(areas), "specific area must grow with recovery"
    assert residues == sorted(residues, reverse=True)
    assert areas[-1] > 3.0 * areas[1]


def test_recovery_must_be_a_fraction():
    with pytest.raises(ValueError, match="recovery must lie"):
        MembraneSpec(recovery=1.0)


def test_permeate_pressure_must_be_below_feed():
    with pytest.raises(ValueError, match="permeate pressure"):
        MembraneSpec(feed_pressure=1e5, permeate_pressure=2e5)


def test_gpu_conversion():
    assert 1000.0 * GPU == pytest.approx(3.348e-7, rel=1e-12)
