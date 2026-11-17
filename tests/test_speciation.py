"""The release 0.2 property package: structure, predictions and consistency.

The tests are grouped by what they actually establish:

* that the published constants were transcribed onto the right BASIS,
* that the eight-equation system is solved, not merely approached,
* that the speciation is physically sensible,
* and that the heat of absorption -- now a PREDICTION -- agrees with calorimetry.

The last group is the gate for release 0.2. In release 0.1 the equivalent test
was an identity, because the heat of absorption was an input.
"""

import math

import pytest

from occs.constants import R_GAS
from occs.properties import mea_speciation as sp
from occs.properties import vle

W = 0.30          # 30 wt% MEA throughout
T40 = 313.15


# --- the constants are on the basis we think they are ---------------------
def test_henry_matches_measured_co2_solubility_in_water():
    """H at 25 degC must match the measured solubility of CO2 in water.

    CO2 dissolves to 0.0339 mol/L at 25 degC and 1 bar, i.e. a mole fraction of
    6.1e-4, giving H = 1.64e8 Pa. This is the check that the Henry coefficients
    were transcribed correctly and are per MOLE FRACTION.
    """
    assert sp.henry_co2_water(298.15) == pytest.approx(1.64e8, rel=0.05)


def test_equilibrium_constants_are_on_a_mole_fraction_basis():
    """Independently confirm the basis rather than trusting the citation.

    The molarity-basis constants are Ka1 = 4.45e-7 for CO2 hydration and
    Kw = 1e-14. Dividing by the molar density of water (55.5 mol/L) raised to
    the change in the number of dissolved species converts them to a
    mole-fraction basis, and the tabulated values must then match.
    """
    c_water = 55.5
    k_co2 = math.exp(sp.ln_k("co2_hydration", 298.15))
    assert k_co2 == pytest.approx(4.45e-7 / c_water, rel=0.25)

    k_w = math.exp(sp.ln_k("water_dissociation", 298.15))
    assert k_w == pytest.approx(1e-14 / c_water ** 2, rel=0.25)


def test_kinetics_and_diffusivity_reproduce_accepted_values():
    """Both are for release 0.3, so pin them now while the sources are fresh."""
    # Hikita et al. (1977): k2 ~ 5.9e3 m3/kmol/s at 25 degC
    assert sp.k2_mea(298.15) == pytest.approx(5.9e3, rel=0.05)
    # Versteeg & van Swaaij (1988): D_CO2 in water = 1.92e-9 m2/s at 25 degC.
    # A positive exponent -- as one secondary source prints it -- would give
    # 2.9e-3 m2/s, so this test also guards the SIGN.
    assert sp.diffusivity_co2_water(298.15) == pytest.approx(1.92e-9, rel=0.05)
    assert sp.diffusivity_co2_water(333.15) > sp.diffusivity_co2_water(298.15)


def test_n2o_analogy_scales_as_documented():
    h_water = sp.henry_co2_solution(313.15)
    h_sol = sp.henry_co2_solution(313.15, henry_n2o_solution=5.0e6)
    assert h_sol == pytest.approx(5.0e6 * h_water / (
        8.547e6 * math.exp(-2284.0 / 313.15)
    ), rel=1e-12)


# --- the system is solved, not approached --------------------------------
@pytest.mark.parametrize("loading", [0.05, 0.15, 0.25, 0.35, 0.45, 0.55])
@pytest.mark.parametrize("T", [303.15, 333.15, 373.15])
def test_speciation_residuals_are_at_solver_tolerance(loading, T):
    s = sp.speciate(T, W, loading)
    assert s.residual < 1e-8
    assert s.converged


@pytest.mark.parametrize("loading", [0.10, 0.30, 0.50])
def test_electroneutrality_holds(loading):
    assert sp.speciate(T40, W, loading).charge_balance_error() < 1e-9


@pytest.mark.parametrize("loading", [0.10, 0.30, 0.50])
def test_element_balances_close(loading):
    s = sp.speciate(T40, W, loading)
    a_tot, c_tot = sp.apparent_mole_fractions(W, loading)
    amine = s.x["MEA"] + s.x["MEAH"] + s.x["MEACOO"]
    carbon = s.x["CO2"] + s.x["HCO3"] + s.x["CO3"] + s.x["MEACOO"]
    assert amine == pytest.approx(a_tot, rel=1e-10)
    assert carbon == pytest.approx(c_tot, rel=1e-10)
    assert s.x_h2o == pytest.approx(1.0 - sum(s.x[k] for k in sp.SPECIES),
                                    rel=1e-12)


# --- the speciation is physically sensible -------------------------------
def test_carbamate_dominates_at_moderate_loading():
    """Below a loading of ~0.5 most bound CO2 is carbamate, not bicarbonate."""
    s = sp.speciate(T40, W, 0.25)
    assert s.carbamate_share > 0.6
    assert s.carbamate_share > s.bicarbonate_share


def test_bicarbonate_takes_over_as_loading_rises():
    shares = [
        (sp.speciate(T40, W, a).carbamate_share,
         sp.speciate(T40, W, a).bicarbonate_share)
        for a in (0.2, 0.35, 0.5, 0.55)
    ]
    carb = [c for c, _ in shares]
    bic = [b for _, b in shares]
    assert carb == sorted(carb, reverse=True), "carbamate share must fall"
    assert bic == sorted(bic), "bicarbonate share must rise"


def test_ph_is_in_the_right_range_and_falls_with_loading():
    """A loaded 30 wt% MEA solution sits near pH 9-10.5. This caught a factor
    of 1000 in the mole-fraction-to-molarity conversion."""
    phs = [sp.speciate(T40, W, a).ph for a in (0.1, 0.2, 0.3, 0.4, 0.5)]
    assert all(8.5 < p < 11.0 for p in phs), phs
    assert phs == sorted(phs, reverse=True)


def test_free_amine_is_depleted_as_loading_approaches_half():
    """The physics behind the pinch: carbamate stoichiometry consumes two
    amines per CO2, so free MEA runs out near a loading of 0.5. Free amine is
    also what the kinetics of release 0.3 needs, and no empirical VLE
    correlation can supply it."""
    free = [sp.speciate(T40, W, a).free_mea for a in (0.1, 0.3, 0.5)]
    assert free == sorted(free, reverse=True)
    assert free[-1] < 0.5 * free[0]


# --- VLE behaviour --------------------------------------------------------
def test_p_co2_is_monotone_in_loading_and_temperature():
    ps = [sp.p_co2_equilibrium(a, T40) for a in
          [0.05 + 0.05 * i for i in range(11)]]
    assert ps == sorted(ps)
    pt = [sp.p_co2_equilibrium(0.35, T) for T in (303.15, 323.15, 343.15)]
    assert pt == sorted(pt)


@pytest.mark.parametrize("loading", [0.05, 0.20, 0.40, 0.55])
def test_inverse_round_trip(loading):
    p = sp.p_co2_equilibrium(loading, T40)
    assert sp.loading_equilibrium(p, T40) == pytest.approx(loading, rel=1e-6)


@pytest.mark.slow
def test_stored_calibration_still_reproduces_the_fit():
    """The offsets are stored, not fitted at import, so that they are a
    reviewable number. This test refits and checks the stored values.

    Marked slow because it refits rather than merely evaluates: it is a
    4-parameter least-squares fit over the target's speciation solves (243
    through 0.6; 51 measured points since 0.7). It is the test
    that would catch a silent change in the calibration target or in the
    speciation solve.
    """
    fit = sp.fit_offsets()
    cal = sp.chemistry()["calibration"]
    for key in ("d_ln_K_carbamate_reversion", "d_ln_K_mea_protonation"):
        for term in ("a", "b"):
            assert fit[key][term] == pytest.approx(cal[key][term], abs=2e-3), (
                f"{key}.{term} refits to {fit[key][term]:.4f}, stored "
                f"{cal[key][term]:.4f}"
            )
    # 0.7: the target is 51 MEASURED points (Aronu 2011, Jou 1995, 30 wt%);
    # through 0.6 it was 243 points of the IDAES surface, fitted to rms 0.056.
    # The larger residual is the scatter of real data: the two sets differ by
    # ~0.25 in ln p*, and one Jou/Aronu pair near loading 0.46 by 75 %.
    assert fit["n_points"] == 51
    assert fit["rms_ln_residual"] < 0.30
    assert fit["max_rel_error"] < 1.4


def test_calibration_target_is_reproduced_where_the_column_operates():
    """The useful question is not the average error but the error in the
    corner that sets the answer.

    The lean-and-cold corner sets the achievable capture rate -- it is where
    release 0.3 pinched at 66 % capture against the oracle's 98 % -- and the
    hot-and-rich corner sets the reboiler duty. Both are asserted separately,
    because a fit can trade one against the other and an overall RMS hides it.

    Since 0.7 the target is measurement (datasets D4-D5), so the tolerances
    are the size of the data scatter, not of a model-to-model fit. The lean
    corner is also asserted to be BIASED LOW, because that is a known,
    structural limit of two offsets on ideal activities (theory.md 6.9); if it
    ever disappears, the reason should be understood rather than enjoyed.
    """
    r = sp.calibration_residuals()
    lean = r["absorber (loading 0.10-0.25, 313-343 K)"]
    assert r["n_points"] == 51
    assert lean["rms_rel_error"] < 0.30
    assert -0.30 < lean["mean_ln_residual"] < -0.15
    assert r["absorber rich (loading 0.30-0.50, 313-343 K)"]["rms_rel_error"] < 0.45
    assert abs(r["absorber rich (loading 0.30-0.50, 313-343 K)"]["mean_ln_residual"]) < 0.15
    assert r["stripper (T > 343 K)"]["rms_rel_error"] < 0.25
    assert abs(r["stripper (T > 343 K)"]["mean_ln_residual"]) < 0.10
    assert r["overall"]["rms_ln_residual"] < 0.30


def test_calibration_offsets_are_small_enough_to_be_credible():
    """An ideal-activity model needs a correction; it should not need two
    orders of magnitude of one.

    Release 0.3 carried a carbamate offset of 4.33 in ln K -- a factor of 76 --
    which the data file flagged as the size of the non-ideality being absorbed.
    After recalibration it is 1.39, a factor of 4.0. That the number fell by
    that much when the target was replaced is itself evidence that the old
    target, not the model structure, was the problem.
    """
    import math as _m

    carb, prot = sp.calibration(313.15)
    assert abs(carb) < 2.5, f"carbamate offset {carb:.3f} is implausibly large"
    assert abs(prot) < 2.5, f"protonation offset {prot:.3f} is implausibly large"
    assert _m.exp(carb) < 12.0


def test_the_legacy_anchors_are_kept_but_not_used():
    """The refuted placeholder anchors stay in the data file as a record.

    They must not be reachable as a calibration input, and the model must NOT
    reproduce them -- if it did, the recalibration would not have happened.
    """
    cal = sp.chemistry()["calibration"]
    assert "anchors" not in cal, "the legacy anchors must not be a live key"
    legacy = cal["_legacy_anchors_do_not_use"]
    ratios = [
        sp.p_co2_equilibrium(row["loading"], 313.15) / row["p_co2_Pa"]
        for row in legacy
    ]
    assert min(ratios) < 0.2, (
        "the model still reproduces the refuted placeholder anchors"
    )


# --- THE RELEASE 0.2 GATE -------------------------------------------------
def test_predicted_heat_of_absorption_matches_calorimetry():
    """dH_abs is a PREDICTION here, and this is the gate for release 0.2.

    Nothing in the model is told the heat of absorption. It follows from the
    temperature dependence of the reaction network by Gibbs-Helmholtz, and it
    must land in the 82-90 kJ/mol band that calorimetry reports at low loading.
    In release 0.1 the same comparison was an identity and established nothing.
    """
    ref = sp.chemistry()["calorimetric_reference"]
    lo, hi = ref["dh_abs_low_loading_kJ_per_mol"]
    predicted = sp.dh_absorption(0.20, T40) / 1e3
    assert lo - 5.0 <= predicted <= hi + 5.0, (
        f"predicted dH_abs {predicted:.1f} kJ/mol is outside the calorimetric "
        f"band {lo}-{hi} kJ/mol"
    )


def test_predicted_heat_of_absorption_against_kim_svendsen():
    """The loading dependence, against real calorimetry (dataset D6).

    Through 0.6 this test asserted that the prediction FALLS with loading
    towards a 65-80 kJ/mol band at 0.5, and called that the stronger evidence.
    The measurements of Kim & Svendsen (2007) do not support it: at 40 degC
    the differential heat is flat at 83 +/- 3 kJ/mol up to a loading of about
    0.5 and only then drops, at carbamate saturation. What the prediction gets
    right is the plateau below 0.45; what it gets wrong is that it starts to
    fall early (57 kJ/mol at 0.50) -- pinned here as a known limitation, which
    is one reason the stripper uses the measured E68 instead (theory.md 6.9).
    """
    from occs.properties import mea_calorimetry as mc

    plateau = mc.dh_absorption(0.30, T40) / 1e3          # the measured mean
    # the prediction is 4-6 kJ/mol HIGH below a loading of 0.3 (89 vs 83);
    # 7 kJ/mol is about twice the run-to-run scatter of the calorimetry
    for a in (0.10, 0.20, 0.30, 0.40):
        assert sp.dh_absorption(a, T40) / 1e3 == pytest.approx(plateau, abs=7.0), a
    assert sp.dh_absorption(0.50, T40) / 1e3 < plateau - 15.0


def test_gibbs_helmholtz_is_self_consistent():
    """The finite-difference dH_abs must be step-size independent, i.e. the
    derivative is resolved rather than being an artefact of the step."""
    a = 0.30
    coarse = sp.dh_absorption(a, T40, dT=20.0)
    fine = sp.dh_absorption(a, T40, dT=5.0)
    assert coarse == pytest.approx(fine, rel=0.02)


# --- the two models are kept comparable ----------------------------------
def test_speciation_and_screening_models_agree_within_a_factor():
    """Both models are calibrated to the same target by different routes.

    Release 0.4 recalibrated the screening correlation against the same
    surface as the speciation model, and 0.7 moved both to the same measured
    points (D4-D5), so the tolerance here is now 35 % rather
    than the factor of 2.5 that was appropriate when both were fitted to
    placeholder anchors. A divergence beyond that is now a coding error, not a
    data disagreement, which is what makes this test worth keeping.
    """
    for a in (0.15, 0.25, 0.35, 0.45):
        p_new = vle.p_co2_equilibrium(a, T40, W, model="speciation")
        p_old = vle.p_co2_equilibrium(a, T40, W, model="screening")
        assert 0.75 < p_new / p_old < 1.35, (a, p_new, p_old)


def test_the_two_models_agree_at_stripper_temperature_too():
    """The harder half of the same check.

    The screening correlation holds dH_abs constant, so it must drift from the
    speciation model as temperature rises; 120 degC is 80 K from the anchor
    temperature. A factor of two there is the documented cost of that
    simplification, and it is the reason the screening model is not the
    default. If this ever tightened to the 35 % of the test above, the
    screening model would have quietly stopped being a simplification.
    """
    for a in (0.20, 0.35):
        p_new = vle.p_co2_equilibrium(a, 393.15, W, model="speciation",
                                      strict=False)
        p_old = vle.p_co2_equilibrium(a, 393.15, model="screening",
                                      strict=False)
        assert 0.4 < p_new / p_old < 2.5, (a, p_new, p_old)


def test_default_model_is_the_speciation_one():
    assert vle.DEFAULT == "speciation"
    assert "speciation" in vle.model_info()["model"]


def test_screening_model_reports_that_dh_is_an_input():
    info = vle.model_info("screening")
    assert info["dh_abs_is_an_input"] is True
