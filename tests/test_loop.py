"""Solvent regeneration loop: the release 0.2 change to the ship-level answer.

In release 0.1 the reboiler duty was an input, so the net CO2 result inherited
whatever the user supplied. These tests establish that it is now predicted, that
the prediction is in the right range and has the right structure, and that an
unachievable lean loading is detected rather than assumed.
"""

import pytest

from occs import loop
from occs.constants import MW
from occs.properties import gas

M_SOLVENT = 101.5e3 / 3600.0            # kg/s, the reference case circulation
N_MEA = M_SOLVENT / 0.0836              # mol/s of amine at 30 wt%, alpha ~ 0.2


def _spec(**kw) -> loop.StripperSpec:
    return loop.StripperSpec(**kw)


def _solve(spec, rich=0.45, lean=None):
    return loop.solve_loop(
        spec, solvent_mass_flow=M_SOLVENT, n_mea=N_MEA,
        rich_loading=rich, T_rich=324.7, lean_loading=lean,
    )


# --- E70: the reboiler sets the lean loading -----------------------------
def test_raoult_not_pure_water_vapour_pressure():
    """The bug this test exists for: a 120 degC reboiler at 1.9 bar is possible
    only because the solution's water partial pressure is below that of pure
    water. Using pure-water p_sat made the case infeasible."""
    spec = _spec()
    p_solution = loop.water_partial_pressure(393.15, 0.25, spec)
    p_pure = gas.psat_h2o(393.15, strict=False)
    assert p_solution < p_pure
    assert p_solution / p_pure == pytest.approx(0.87, abs=0.06)
    assert p_solution < spec.pressure, "otherwise the reboiler raises only steam"


def test_lean_loading_is_predicted_and_falls_with_reboiler_temperature():
    leans = [
        loop.achievable_lean_loading(_spec(T_reboiler=T))[0]
        for T in (373.15, 383.15, 393.15)
    ]
    assert leans == sorted(leans, reverse=True)
    assert all(0.0 < a < 0.60 for a in leans)


def test_regeneration_needs_a_hot_reboiler_and_the_model_says_so():
    """A release 0.4 result, and a change of answer worth recording.

    Through release 0.3 the VLE offsets were fitted at 313.15 K only, and at
    stripper temperatures the model over-predicted p*_CO2 by a factor of about
    23 -- it gave 166 kPa at 120 degC and a loading of 0.2 where the
    recalibrated model gives 7.2 kPa. Stripping therefore looked far easier
    than it is: a 120 degC reboiler at 1.9 bar was predicted to reach a lean
    loading of 0.068, which no MEA plant achieves.

    With the release 0.4 calibration the same reboiler reaches 0.24, which is
    the range real plants operate in, and 100 degC at the same pressure is
    correctly shown to be nearly useless. Both halves are asserted, because the
    first without the second would pass on a model that simply strips badly
    everywhere.
    """
    hot, _ = loop.achievable_lean_loading(_spec(T_reboiler=393.15))
    cool, _ = loop.achievable_lean_loading(_spec(T_reboiler=373.15))
    assert 0.15 <= hot <= 0.32, f"120 degC reboiler gives lean loading {hot:.3f}"
    assert cool > 0.40, (
        f"100 degC at 1.9 bar should barely strip, got {cool:.3f}"
    )


def test_higher_stripper_pressure_strips_less_deeply():
    """At fixed reboiler temperature, raising the pressure leaves a LARGER CO2
    partial pressure in equilibrium with the liquid, so the solvent cannot be
    stripped as far and the lean loading rises. Pressure and temperature must
    move together, which is why real strippers run near 1.8-2.0 bar at 120 degC.
    """
    low = loop.achievable_lean_loading(_spec(pressure=1.9e5))[0]
    high = loop.achievable_lean_loading(_spec(pressure=2.5e5))[0]
    assert high > low


def test_low_pressure_at_high_reboiler_temperature_is_infeasible():
    """1.5 bar cannot support a 120 degC reboiler: the water partial pressure
    over the solvent alone is about 1.74 bar."""
    with pytest.raises(ValueError, match="only steam"):
        loop.achievable_lean_loading(_spec(pressure=1.5e5, T_reboiler=393.15))


def test_reboiler_too_hot_for_the_pressure_is_rejected_clearly():
    with pytest.raises(ValueError, match="raise only steam|only steam"):
        loop.achievable_lean_loading(_spec(pressure=1.5e5, T_reboiler=403.15))


# --- E72-E74: the duty and its structure ---------------------------------
def test_specific_duty_is_in_the_reported_range():
    """30 wt% MEA regeneration is reported at roughly 3.5-4.0 GJ/t CO2. The
    model predicts this rather than being told it."""
    r = _solve(_spec())
    assert 2.5 < r.specific_duty_gj_per_t < 5.5


def test_duty_breakdown_has_the_right_structure():
    """Desorption should be the largest term, stripping steam substantial, and
    sensible heat the smallest when the cross exchanger is good."""
    r = _solve(_spec())
    total = (r.sensible_duty + r.desorption_duty + r.stripping_steam_duty
             + r.reflux_duty)
    assert r.desorption_duty / total > 0.4
    assert 0.15 < r.stripping_steam_duty / total < 0.6
    assert r.sensible_duty / total < 0.25
    assert r.reboiler_duty == pytest.approx(total, rel=1e-12)


def test_overhead_water_ratio_is_physical():
    """Real strippers carry of order 1-2 mol of water per mol of CO2 overhead.
    Evaluating this at the condenser temperature instead of the packing top
    gave 0.04 and understated the duty by a third."""
    r = _solve(_spec())
    assert 0.5 < r.overhead_water_ratio < 3.0


def test_stripping_steam_grows_with_reboiler_temperature():
    # rich 0.52: with the measured VLE (0.7) the lean loading reachable at
    # 100 degC and 1.9 bar is ~0.49 -- Jou et al. (1995) measure 0.48 at
    # 1.1 bar of CO2 there -- so a 0.45 rich solvent has nothing to strip.
    # Through 0.6 the IDAES-fitted VLE let it strip; that was the artefact.
    # The stripper mean loading is then ~0.50, past the calorimetric plateau
    # E68 covers; the ratio (E72) does not involve the heat, so use E63.
    ratios = [
        _solve(_spec(T_reboiler=T, dh_desorption="gibbs_helmholtz"),
               rich=0.52).overhead_water_ratio
        for T in (373.15, 383.15, 393.15)
    ]
    assert ratios == sorted(ratios)


def test_sensible_duty_scales_with_the_cross_exchanger_approach():
    """E71: the net sensible duty is m cp dT_approach, so halving the approach
    halves it. This is the exchanger-area trade-off in one number."""
    a = _solve(_spec(cross_exchanger_approach=5.0))
    b = _solve(_spec(cross_exchanger_approach=10.0))
    assert b.sensible_duty == pytest.approx(2.0 * a.sensible_duty, rel=1e-12)
    assert b.specific_duty > a.specific_duty


def test_specific_duty_is_duty_per_tonne_captured():
    r = _solve(_spec())
    m_co2 = N_MEA * (0.45 - r.lean_loading) * MW["CO2"]
    assert r.specific_duty == pytest.approx(r.reboiler_duty / m_co2, rel=1e-12)


def test_reboiler_efficiency_scales_the_duty():
    a = _solve(_spec(reboiler_efficiency=1.0))
    b = _solve(_spec(reboiler_efficiency=0.9))
    assert b.reboiler_duty == pytest.approx(a.reboiler_duty / 0.9, rel=1e-12)


# --- the achievability check release 0.1 could not do --------------------
def test_unachievable_lean_loading_is_flagged_not_silently_accepted():
    """The failure mode the review identified: release 0.1 let the user specify
    a lean loading no realistic reboiler could deliver, and every downstream
    sizing result inherited that assumption."""
    achievable, _ = loop.achievable_lean_loading(_spec())
    r = _solve(_spec(), lean=max(achievable - 0.05, 0.005))
    assert any("achievable" in w for w in r.warnings)


def test_achievable_lean_loading_is_not_flagged():
    achievable, _ = loop.achievable_lean_loading(_spec())
    r = _solve(_spec(), lean=achievable)
    assert not any("achievable" in w for w in r.warnings)


def test_rich_below_lean_is_rejected():
    with pytest.raises(ValueError, match="nothing to strip"):
        _solve(_spec(), rich=0.02)


# --- release 0.5 ------------------------------------------------------------
def test_reflux_reheating_is_charged_and_small():
    """The refluxed condensate returns at T_cond and must be reheated to the
    packing top. It is a few per cent of the duty, not zero."""
    r = _solve(_spec())
    assert 0.01 < r.reflux_duty / r.reboiler_duty < 0.08


def test_lean_cooler_uses_the_rich_temperature():
    """Through 0.4, T_rich was accepted and ignored. A hotter rich stream from
    the absorber returns a hotter lean stream from the balanced exchanger, so
    the lean cooler must reject more heat."""
    cool = loop.solve_loop(_spec(), solvent_mass_flow=M_SOLVENT, n_mea=N_MEA,
                           rich_loading=0.45, T_rich=320.0)
    hot = loop.solve_loop(_spec(), solvent_mass_flow=M_SOLVENT, n_mea=N_MEA,
                          rich_loading=0.45, T_rich=330.0)
    assert hot.lean_cooler_duty - cool.lean_cooler_duty == pytest.approx(
        M_SOLVENT * _spec().cp_solvent * 10.0, rel=1e-12
    )
    assert hot.reboiler_duty == pytest.approx(cool.reboiler_duty, rel=1e-12)


def test_no_stale_extrapolation_warning():
    r = _solve(_spec())
    assert not any("2-3x" in w for w in r.warnings)
