"""Property correlations, checked against their stated anchors.

The VLE tests deliberately check STRUCTURE, not accuracy: the correlation is
provisional and its absolute accuracy is not a property worth asserting. What
must hold is monotonicity, invertibility and thermodynamic consistency,
because the rest of the model relies on those.
"""

import math

import pytest

from occs.constants import R_GAS
from occs.properties import gas, mea_vle_screening as mea_vle


# --- gas -----------------------------------------------------------------
@pytest.mark.parametrize(
    "T,p_ref",
    [
        (273.16, 611.657),      # triple point
        (293.15, 2339.3),
        (313.15, 7384.9),       # 40 degC, the quench outlet
        (333.15, 19946.0),
        (373.124, 101325.0),    # normal boiling point
        (423.15, 476160.0),
    ],
)
def test_water_saturation_pressure(T, p_ref):
    """E8 against IAPWS reference values across the whole working range."""
    assert gas.psat_h2o(T) == pytest.approx(p_ref, rel=2e-3)


def test_saturation_pressure_is_monotone():
    ps = [gas.psat_h2o(T) for T in range(280, 640, 10)]
    assert all(b > a for a, b in zip(ps, ps[1:]))


def test_enthalpy_integral_matches_cp():
    """h(T) must be the exact integral of cp(T), not an approximation of it."""
    T0, T1 = 300.0, 700.0
    for sp in ("CO2", "H2O", "N2", "O2"):
        h = gas.enthalpy_mol(sp, T1, T_ref=T0)
        # 4-point Gauss-Legendre is exact for the cubic integrand
        nodes = [0.069431844, 0.330009478, 0.669990522, 0.930568156]
        wts = [0.173927423, 0.326072577, 0.326072577, 0.173927423]
        num = sum(
            w * gas.cp_mol(sp, T0 + n * (T1 - T0)) for n, w in zip(nodes, wts)
        ) * (T1 - T0)
        assert h == pytest.approx(num, rel=1e-10)


def test_extrapolation_raises_by_default():
    with pytest.raises(gas.RangeWarningError):
        gas.cp_mol("CO2", 2000.0)
    assert gas.cp_mol("CO2", 2000.0, strict=False) > 0.0


# NIST Chemistry WebBook Shomate coefficients (A..E), cp in J/(mol K),
# t = T/1000. Used ONLY as an independent reference in this test.
_SHOMATE = {
    "CO2": ((298.0, 1200.0), (24.99735, 55.18696, -33.69137, 7.948387, -0.136638)),
    "N2": ((500.0, 2000.0), (19.50583, 19.88705, -8.598535, 1.369784, 0.527601)),
    "H2O": ((500.0, 1700.0), (30.09200, 6.832514, 6.793435, -2.534480, 0.082139)),
    "O2": ((700.0, 2000.0), (30.03235, 8.772972, -3.988133, 0.788313, -0.741599)),
}


@pytest.mark.parametrize("species", sorted(_SHOMATE))
def test_cp_agrees_with_nist_shomate_to_one_percent(species):
    """Release 0.5: the cubic term of the Kobe polynomial had been dropped,
    which put CO2 7 % low and N2 4 % high at 800 K. With it restored, every
    species is within 1 % of NIST over the exhaust range."""
    (lo, hi), (A, B, C, D, E) = _SHOMATE[species]
    for T in (500.0, 600.0, 700.0, 800.0, 900.0, 1000.0):
        if not lo <= T <= hi:
            continue
        t = T / 1000.0
        ref = A + B * t + C * t * t + D * t ** 3 + E / t / t
        assert gas.cp_mol(species, T) == pytest.approx(ref, rel=0.01)


# --- MEA VLE -------------------------------------------------------------
def test_vle_reproduces_its_anchors():
    """The screening correlation has three free parameters; release 0.4 gave
    it nine anchors spanning four decades of partial pressure instead of five
    spanning two.

    Worst residual therefore rose from 7.5 % to 12 %, and that is the right
    trade: the old five were placeholder values, so fitting them closely
    measured nothing. The tolerance is set just above the current value rather
    than at a round number, so that a change in the target shows up as a
    failing test rather than being absorbed into slack.

    Release 0.7 replaced the nine smooth IDAES anchors with the 22 MEASURED
    points at 40 degC (Aronu 2011, Jou 1995). The worst residual is now a
    factor of 2.1, at a loading of 0.46 where the two data sets themselves
    disagree by 75 %; it measures the scatter of the data, not the fit.
    """
    info = mea_vle.anchor_fit_info()
    assert info["residual_rel"] < 1.15


def test_vle_is_monotone_in_loading():
    lo, hi = mea_vle.anchor_fit_info()["loading_valid"]
    xs = [lo + (hi - lo) * i / 400.0 for i in range(401)]
    ps = [mea_vle.p_co2_equilibrium(a, 313.15) for a in xs]
    assert all(b > a for a, b in zip(ps, ps[1:])), "VLE must be monotone"
    assert mea_vle.anchor_fit_info()["min_dg_dalpha"] > 0.0


def test_vle_is_monotone_in_temperature():
    """Higher temperature must raise the equilibrium back-pressure."""
    ps = [mea_vle.p_co2_equilibrium(0.35, T) for T in (303.15, 313.15, 333.15)]
    assert ps[0] < ps[1] < ps[2]


def test_gibbs_helmholtz_consistency():
    """d(ln p*)/d(1/T) must equal -dH_abs/R.

    This is the test that matters most in this file. The heat of absorption
    drives the absorber temperature bulge, so a VLE whose implied dH_abs
    disagrees with the value used in the energy balance is internally
    inconsistent -- and that inconsistency is invisible until the rate-based
    model produces a bulge in the wrong place.
    """
    alpha = 0.35
    T1, T2 = 308.15, 328.15
    lnp1 = math.log(mea_vle.p_co2_equilibrium(alpha, T1))
    lnp2 = math.log(mea_vle.p_co2_equilibrium(alpha, T2))
    slope = (lnp2 - lnp1) / (1.0 / T2 - 1.0 / T1)
    assert slope == pytest.approx(
        -mea_vle.dh_absorption() / R_GAS, rel=1e-10
    )


@pytest.mark.parametrize("alpha", [0.05, 0.15, 0.25, 0.35, 0.45, 0.55])
def test_vle_inverse_round_trip(alpha):
    T = 318.15
    p = mea_vle.p_co2_equilibrium(alpha, T)
    assert mea_vle.loading_equilibrium(p, T) == pytest.approx(alpha, rel=1e-8)


def test_loading_outside_validity_raises():
    with pytest.raises(ValueError):
        mea_vle.p_co2_equilibrium(0.90, 313.15)
