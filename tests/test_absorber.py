"""Screening absorber: analytic limits, monotonicity and pinch diagnosis."""

import math

import pytest

from occs.capture.absorber_ntu import AbsorberSpec, ScreeningAbsorber
from occs.constants import MW
from occs.streams import GasStream, solvent_from_spec


def _feed(y_co2=0.036, T=313.15):
    y = {"CO2": y_co2, "H2O": 0.072, "O2": 0.150, "N2": 0.0}
    y["N2"] = 1.0 - sum(v for k, v in y.items() if k != "N2")
    return GasStream(n=640.0, y=y, T=T, P=100825.0)


# --- the analytic verification case --------------------------------------
@pytest.mark.parametrize(
    "A_target,y_out",
    [
        (0.6, 0.024),   # A < 1 -- feasible only at modest capture, see below
        (0.9, 0.018),
        (1.0, 0.016),   # the Kremser singularity; both forms take the limit
        (1.4, 0.016),
        (2.5, 0.010),
        (6.0, 0.004),
    ],
)
def test_logmean_matches_colburn_for_linear_equilibrium(A_target, y_out):
    """E12: the log-mean form must reduce EXACTLY to Colburn when y* = m x.

    This is the analytic verification case for this module. It is the strongest
    test available at this level, because Colburn is a closed-form solution of
    the same integral and the two derivations share no code path.

    It also documents why the general form is needed: Colburn implicitly places
    the equilibrium line through the origin, which is false for CO2 over loaded
    MEA.
    """
    m = 0.8
    G, y_in = 1.0, 0.040
    L = A_target * m * G
    x_top = 0.004
    # mass balance closes the bottom liquid composition
    x_bot = x_top + G * (y_in - y_out) / L

    n_lm = ScreeningAbsorber.n_og_logmean(
        y_in, y_out, m * x_bot, m * x_top
    )
    n_cb = ScreeningAbsorber.n_og_colburn(y_in, y_out, x_top, m, L, G)
    assert n_lm == pytest.approx(n_cb, rel=1e-9)


def test_absorption_factor_below_one_is_feasible_at_modest_capture():
    """A > 1 is the Kremser criterion and applies only to y* = m x.

    With an affine equilibrium line the driving force is linear in x, so
    positivity at both ends is the whole feasibility condition. A < 1 simply
    means the driving force narrows towards the bottom -- workable, but
    sensitive. The code therefore warns on low A instead of refusing it, and
    this test pins that behaviour.
    """
    m, G, y_in, y_out = 0.8, 1.0, 0.040, 0.026
    L = 0.6 * m * G
    x_top = 0.004
    x_bot = x_top + G * (y_in - y_out) / L
    assert m * x_bot < y_in, "test case must not be bottom-pinched"
    n = ScreeningAbsorber.n_og_logmean(y_in, y_out, m * x_bot, m * x_top)
    assert n > 0.0


def test_logmean_reduces_to_log_ratio_with_no_back_pressure():
    """With zero equilibrium back-pressure, N_OG = ln(y_in/y_out)."""
    n = ScreeningAbsorber.n_og_logmean(0.04, 0.004, 0.0, 0.0)
    assert n == pytest.approx(math.log(10.0), rel=1e-12)


def test_pinch_at_the_top_is_diagnosed():
    with pytest.raises(ValueError, match="pinch at the column TOP"):
        ScreeningAbsorber.n_og_logmean(0.04, 0.010, 0.002, 0.012)


def test_pinch_at_the_bottom_is_diagnosed():
    with pytest.raises(ValueError, match="pinch at the column BOTTOM"):
        ScreeningAbsorber.n_og_logmean(0.04, 0.010, 0.045, 0.002)


# --- behaviour of the assembled unit -------------------------------------
def test_solves_and_closes_the_co2_balance():
    res = ScreeningAbsorber(AbsorberSpec(capture_fraction=0.60)).solve(_feed())
    d = res.detail
    n_in = d["co2_in_mass"] / MW["CO2"]
    n_out = res.treated_gas.species_molar_flow("CO2")
    n_cap = res.co2_captured / MW["CO2"]
    assert n_out + n_cap == pytest.approx(n_in, rel=1e-10)
    assert res.capture_fraction == pytest.approx(0.60, rel=1e-9)


@pytest.mark.parametrize("eps", [0.40, 0.50, 0.60, 0.70, 0.80])
def test_height_increases_with_capture_fraction(eps):
    """Physically required, and a real regression guard on the driving-force
    algebra: raising the target must never make the column shorter."""
    base = ScreeningAbsorber(AbsorberSpec(capture_fraction=eps)).solve(_feed())
    more = ScreeningAbsorber(
        AbsorberSpec(capture_fraction=eps + 0.05)
    ).solve(_feed())
    assert more.detail["N_OG"] > base.detail["N_OG"]
    assert more.detail["packed_height"] > base.detail["packed_height"]


def test_solvent_circulation_matches_the_loading_balance():
    """E11 must hold exactly: n_MEA (alpha_rich - alpha_lean) = n_CO2."""
    res = ScreeningAbsorber(AbsorberSpec()).solve(_feed())
    d = res.detail
    n_cap = res.co2_captured / MW["CO2"]
    assert d["n_mea"] * (d["alpha_rich"] - d["alpha_lean"]) == pytest.approx(
        n_cap, rel=1e-10
    )


def test_circulation_exceeds_the_thermodynamic_minimum():
    res = ScreeningAbsorber(AbsorberSpec(approach_to_pinch=0.75)).solve(_feed())
    d = res.detail
    assert d["n_mea"] > d["n_mea_min"]
    assert d["n_mea"] / d["n_mea_min"] == pytest.approx(1.0 / 0.75, rel=1e-9)
    assert d["alpha_rich"] < d["alpha_pinch"]


def test_temperature_rise_matches_the_energy_balance():
    """E15 recomputed independently."""
    spec = AbsorberSpec()
    res = ScreeningAbsorber(spec).solve(_feed())
    d = res.detail
    n_cap = res.co2_captured / MW["CO2"]
    dT = n_cap * d["dh_absorption"] / (
        d["solvent_mass_flow"] * spec.cp_solvent
    )
    assert d["dT_liquid"] == pytest.approx(dT, rel=1e-9)


def test_diameter_honours_both_constraints():
    """E18: the chosen diameter must satisfy the pressure-drop budget AND the
    hydraulic capacity limit, and must equal the larger of the two."""
    spec = AbsorberSpec(dP_allowable=1800.0, design_flood_fraction=0.75)
    res = ScreeningAbsorber(spec).solve(_feed())
    d = res.detail
    assert d["diameter"] == pytest.approx(
        max(d["diameter_dP_limited"], d["diameter_flood_limited"])
    )
    assert res.gas_side_dP <= spec.dP_allowable * (1.0 + 1e-9)
    assert d["flood_fraction"] <= spec.design_flood_fraction * (1.0 + 1e-9)


def test_tighter_pressure_budget_forces_a_wider_column():
    wide = ScreeningAbsorber(AbsorberSpec(dP_allowable=50.0)).solve(_feed())
    loose = ScreeningAbsorber(AbsorberSpec(dP_allowable=5000.0)).solve(_feed())
    assert wide.detail["diameter"] > loose.detail["diameter"]
    assert wide.detail["binding_constraint"] == "pressure drop"


def test_reboiler_duty_is_the_specified_specific_duty():
    spec = AbsorberSpec(q_reboiler_specific=3.6e6)
    res = ScreeningAbsorber(spec).solve(_feed())
    assert res.thermal_duty == pytest.approx(3.6e6 * res.co2_captured, rel=1e-12)


def test_lean_loading_too_high_is_rejected_with_a_useful_message():
    with pytest.raises(ValueError, match="pinch at the column TOP|no driving force"):
        ScreeningAbsorber(
            AbsorberSpec(lean_loading=0.45, capture_fraction=0.9)
        ).solve(_feed())


def test_results_declare_their_provisional_elements():
    res = ScreeningAbsorber(AbsorberSpec()).solve(_feed())
    assert res.provisional, "the absorber must declare its simplifications"
    assert any("VLE" in p for p in res.provisional)
