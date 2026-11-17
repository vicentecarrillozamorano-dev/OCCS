"""Rate-based absorber: the release 0.3 verification gates.

Four things must hold before this model is used for anything, and they are what
this file establishes:

1. it reproduces an ANALYTIC solution in the limit where one exists (E90);
2. the discrete conservation invariant holds exactly at every internal face
   (E91) -- the single strongest structural test available for a counter-current
   code;
3. the discretisation converges at its design order as the grid is refined;
4. it predicts a temperature bulge with an interior POSITION, which the
   transfer-unit model of release 0.1 structurally could not.
"""

import math

import numpy as np
import pytest

from occs.capture.absorber_rate import (
    IG_CO2, IG_H2O, IL_CO2, IL_H2O, LiquidProperties, RateAbsorberSpec,
    RateBasedAbsorber,
)
from occs.constants import MW, R_GAS
from occs.packing import LumpedPacking, OndaPacking
from occs.packing.base import PackingGeometry
from occs.packing.lumped import LumpedCoefficients
from occs.streams import GasStream
from occs.transport import (
    ConstantEnhancement, DeCourseyEnhancement, PseudoFirstOrderEnhancement,
)


def _feed(y_co2=0.0358, y_h2o=0.0740, n=640.0, T=313.15):
    y = {"CO2": y_co2, "H2O": y_h2o, "O2": 0.1440, "N2": 0.0}
    y["N2"] = 1.0 - sum(v for k, v in y.items() if k != "N2")
    return GasStream(n=n, y=y, T=T, P=100825.0)


def _analytic_spec(n_cells: int, kga: float = 3.0e-4) -> RateAbsorberSpec:
    """The configuration in which an exact solution exists.

    Isothermal, no water transfer, enhancement pinned at 1, a very lean solvent
    so the equilibrium back-pressure is negligible, and a large circulation so
    the loading barely moves. The column then reduces to first-order decay of
    CO2 along the packing with a constant overall coefficient.

    The liquid-film coefficient is set enormous ON PURPOSE so that the gas film
    controls and the overall K_G a equals the specified k_G a. Without that, the
    liquid film in series (E96) roughly halves the overall coefficient -- which
    is exactly the error this test caught on its first run, when the reference
    value was computed from k_G a as though it were the overall coefficient.
    """
    return RateAbsorberSpec(
        packed_height=6.0, diameter=3.0, n_cells=n_cells,
        lean_loading=0.02, solvent_mass_flow=400.0,
        packing=LumpedPacking(
            LumpedCoefficients(kga=kga, kla=1.0e6, a_e=200.0)
        ),
        enhancement=ConstantEnhancement(1.0),
        include_water_transfer=False,
        isothermal=True,
        homotopy_steps=(0.3, 1.0),
    )


def _analytic_capture(spec: RateAbsorberSpec, feed: GasStream) -> float:
    """Reference capture fraction for that limit, integrated exactly.

    With p* ~ 0 and a gas-film-controlled constant K_G a,

        d n / dz = -K_G a A_c P n / (n_inert + n)

    which separates and integrates to the implicit relation

        n_inert ln(n/n0) + (n - n0) = -K_G a A_c P H

    solved here for n. The commonly used exponential form is the DILUTE
    approximation of this, obtained by treating the total gas flow as constant.
    At 3.6 mol % CO2 and 87 % capture the total flow falls by about 3 %, and the
    dilute form is then 1.5 % wrong -- more than the discretisation error at
    moderate grids, which is why it cannot be used to measure the scheme's
    order. That measurement is done by Richardson extrapolation instead.

    Even this form still neglects the equilibrium back-pressure, which remains
    a few tenths of a per cent, so the comparison below is a sanity check with a
    stated tolerance rather than an exact identity.
    """
    kga = spec.packing.c.kga
    k = kga * spec.area * feed.P * spec.packed_height
    n0 = feed.species_molar_flow("CO2")
    n_inert = feed.n - n0

    def f(n: float) -> float:
        return n_inert * math.log(n / n0) + (n - n0) + k

    from scipy.optimize import brentq
    n_out = brentq(f, 1e-9 * n0, n0, rtol=1e-14)
    return 1.0 - n_out / n0


# --- GATE 1: the analytic limit -------------------------------------------
@pytest.mark.parametrize("n_cells", [40, 80])
def test_reproduces_the_analytic_first_order_limit(n_cells):
    """E90: in the isothermal, unenhanced, negligible-back-pressure limit the
    model must reproduce the closed-form solution. The reference shares no code
    with the solver, so this checks the transport discretisation end to end."""
    feed = _feed(y_co2=0.0358, y_h2o=0.0)
    spec = _analytic_spec(n_cells)
    res = RateBasedAbsorber(spec).solve(feed)
    assert res.capture_fraction == pytest.approx(
        _analytic_capture(spec, feed), rel=0.01
    )


def test_observed_order_of_accuracy_is_first_order():
    """GATE 3: MEASURE the order of convergence, by Richardson extrapolation.

    The order is obtained from the model's own sequence on three systematically
    refined grids,

        p = ln[ (f_N - f_2N) / (f_2N - f_4N) ] / ln 2

    which needs no exact solution and is therefore the right tool here: the
    closed form above still neglects the equilibrium back-pressure at the few
    tenths of a per cent level, which is larger than the discretisation error on
    fine grids and would corrupt an error-based estimate. Cell-centred upwind
    finite volume is first order, so p must come out near 1. If the scheme were
    implemented inconsistently -- a mis-set face value, a boundary term applied
    twice -- the order would degrade even while each individual answer still
    looked plausible.
    """
    feed = _feed(y_co2=0.0358, y_h2o=0.0)
    f = {}
    for n in (20, 40, 80):
        f[n] = RateBasedAbsorber(_analytic_spec(n)).solve(feed).capture_fraction

    d1, d2 = f[20] - f[40], f[40] - f[80]
    assert d1 * d2 > 0.0, "refinement must approach the limit monotonically"
    order = math.log(abs(d1 / d2)) / math.log(2.0)
    assert 0.85 < order < 1.15, (f, order)

    # Richardson-extrapolated limit, and the fine grid must be close to it
    limit = f[80] + d2 / (2.0 ** order - 1.0)
    assert abs(f[80] - limit) < 0.01


# --- GATE 2: the discrete invariant ---------------------------------------
@pytest.mark.parametrize("species", ["co2", "h2o"])
def test_net_upward_transport_is_constant_across_every_face(species):
    """E91: n^G_j - n^L_{j+1} must be the same at every internal face.

    Steady state stated locally. It catches sign errors, off-by-one indexing and
    boundary-condition mistakes in one assertion, and it holds to solver
    tolerance rather than approximately.
    """
    res = RateBasedAbsorber(RateAbsorberSpec(
        n_cells=14, packed_height=8.0, diameter=3.3, solvent_mass_flow=28.0,
    )).solve(_feed())
    nodes = res.detail["nodes"]
    inlet = res.detail["inlet"]
    g = [getattr(nd, f"n_g_{species}") for nd in nodes]
    l = [getattr(nd, f"n_l_{species}") for nd in nodes]
    l_in = inlet[f"l_{species}"]

    fluxes = []
    for j in range(len(nodes)):
        l_above = l[j + 1] if j + 1 < len(nodes) else l_in
        fluxes.append(g[j] - l_above)
    spread = max(fluxes) - min(fluxes)
    scale = max(abs(f) for f in fluxes) + 1e-30
    assert spread / scale < 1e-6, (spread, fluxes[:4])


def test_global_co2_balance_closes():
    res = RateBasedAbsorber(RateAbsorberSpec(
        n_cells=14, packed_height=8.0, diameter=3.3, solvent_mass_flow=28.0,
    )).solve(_feed())
    d = res.detail
    n_in = d["co2_in_mass"] / MW["CO2"]
    n_out = res.treated_gas.species_molar_flow("CO2")
    n_cap = res.co2_captured / MW["CO2"]
    assert n_out + n_cap == pytest.approx(n_in, rel=1e-8)
    # and the liquid must have gained exactly what the gas lost
    gained = d["n_mea"] * (d["alpha_rich"] - d["alpha_lean"])
    assert gained == pytest.approx(n_cap, rel=1e-6)


# --- GATE 4: the temperature bulge, with a position -----------------------
def test_predicts_an_interior_temperature_bulge():
    """The capability release 0.1 structurally lacked.

    The transfer-unit model could estimate the MAGNITUDE of the liquid
    temperature rise but had no axial coordinate at all, so it could not say
    where the peak sits. Getting the position right is what pilot-plant
    validation actually tests.
    """
    res = RateBasedAbsorber(RateAbsorberSpec(
        n_cells=24, packed_height=8.0, diameter=3.3, solvent_mass_flow=28.0,
    )).solve(_feed())
    d = res.detail
    frac = d["bulge_position_fraction"]
    assert 0.1 < frac < 0.9, f"bulge at {frac:.2f} of the packing, not interior"
    assert d["bulge_temperature"] > d["T_liquid_out"]
    nodes = d["nodes"]
    temps = [nd.T_l for nd in nodes]
    assert max(temps) > temps[0] and max(temps) > temps[-1]


def test_bulge_is_hotter_than_both_inlets():
    res = RateBasedAbsorber(RateAbsorberSpec(
        n_cells=20, packed_height=8.0, diameter=3.3, solvent_mass_flow=28.0,
    )).solve(_feed())
    d = res.detail
    assert d["bulge_temperature"] > 313.15 + 2.0


def test_water_balance_is_closed_and_can_go_either_way():
    """Release 0.1 treated water as inert. Here it transfers, and on marine
    exhaust the sign is informative: the solvent warms above the gas inlet
    temperature, so water EVAPORATES out of the solvent into the gas."""
    res = RateBasedAbsorber(RateAbsorberSpec(
        n_cells=16, packed_height=8.0, diameter=3.3, solvent_mass_flow=28.0,
    )).solve(_feed())
    d = res.detail
    assert d["water_transferred_mass"] != 0.0
    n_h2o_in = res.detail["inlet"]["g_h2o"]
    n_h2o_out = res.treated_gas.species_molar_flow("H2O")
    assert n_h2o_in - n_h2o_out == pytest.approx(
        d["water_transferred"], rel=1e-8
    )


def test_water_transfer_off_conserves_gas_water():
    res = RateBasedAbsorber(RateAbsorberSpec(
        n_cells=10, packed_height=8.0, diameter=3.3, solvent_mass_flow=28.0,
        include_water_transfer=False,
    )).solve(_feed())
    assert res.detail["water_transferred"] == pytest.approx(0.0, abs=1e-6)


# --- behaviour ------------------------------------------------------------
def test_more_packing_captures_more():
    caps = []
    for h in (4.0, 8.0, 12.0):
        caps.append(RateBasedAbsorber(RateAbsorberSpec(
            n_cells=8, packed_height=h, diameter=3.3, solvent_mass_flow=28.0,
            homotopy_steps=(0.2, 0.6, 1.0),
        )).solve(_feed()).capture_fraction)
    assert caps == sorted(caps)


def test_more_solvent_captures_more():
    caps = []
    for m in (14.0, 28.0, 56.0):
        caps.append(RateBasedAbsorber(RateAbsorberSpec(
            n_cells=8, packed_height=8.0, diameter=3.3, solvent_mass_flow=m,
            homotopy_steps=(0.2, 0.6, 1.0),
        )).solve(_feed()).capture_fraction)
    assert caps == sorted(caps)


def test_regime_diagnostics_are_reported_at_every_node():
    res = RateBasedAbsorber(RateAbsorberSpec(
        n_cells=12, packed_height=8.0, diameter=3.3, solvent_mass_flow=28.0,
    )).solve(_feed())
    for nd in res.detail["nodes"]:
        assert nd.hatta > 0.0
        assert nd.e_infinity > 1.0
        assert nd.enhancement >= 1.0
        assert nd.enhancement <= nd.e_infinity * 1.001
        assert nd.regime


def test_pseudo_first_order_overpredicts_where_amine_is_depleted():
    """The review's prediction, now measurable.

    With Onda's much smaller k_L the Hatta number is large and the free-amine
    ceiling binds, so pseudo-first-order exceeds the instantaneous limit and
    overstates the flux. That is why the E_infinity-bounded form is the default.
    """
    geom = PackingGeometry(nominal_size=0.025, area_density=250.0)
    base = dict(n_cells=8, packed_height=8.0, diameter=3.3,
                solvent_mass_flow=28.0, packing=OndaPacking(geom),
                homotopy_steps=(0.2, 0.6, 1.0))
    dec = RateBasedAbsorber(RateAbsorberSpec(
        enhancement=DeCourseyEnhancement(), **base)).solve(_feed())
    pfo = RateBasedAbsorber(RateAbsorberSpec(
        enhancement=PseudoFirstOrderEnhancement(), **base)).solve(_feed())
    assert pfo.detail["enhancement_max"] > dec.detail["enhancement_max"]
    assert pfo.capture_fraction >= dec.capture_fraction


def test_onda_and_lumped_packings_both_run_and_differ():
    geom = PackingGeometry(nominal_size=0.025, area_density=250.0)
    base = dict(n_cells=8, packed_height=8.0, diameter=3.3,
                solvent_mass_flow=28.0, homotopy_steps=(0.2, 0.6, 1.0))
    a = RateBasedAbsorber(RateAbsorberSpec(
        packing=LumpedPacking(), **base)).solve(_feed())
    b = RateBasedAbsorber(RateAbsorberSpec(
        packing=OndaPacking(geom), **base)).solve(_feed())
    assert a.capture_fraction != b.capture_fraction
    assert "Onda" in b.detail["packing"]


def test_homotopy_is_recorded_and_final_residual_is_small():
    res = RateBasedAbsorber(RateAbsorberSpec(
        n_cells=10, packed_height=8.0, diameter=3.3, solvent_mass_flow=28.0,
    )).solve(_feed())
    steps = res.detail["homotopy"]
    assert [s["lambda"] for s in steps] == [0.05, 0.2, 0.5, 0.8, 1.0]
    assert steps[-1]["residual"] < 1e-6


def test_property_table_error_is_reported_and_small():
    res = RateBasedAbsorber(RateAbsorberSpec(
        n_cells=10, packed_height=8.0, diameter=3.3, solvent_mass_flow=28.0,
    )).solve(_feed())
    v = res.detail["property_table"]
    assert v["max_rel_error_p_co2"] < 0.02
    assert v["max_rel_error_dh_abs"] < 1e-3


def test_declares_its_provisional_elements():
    res = RateBasedAbsorber(RateAbsorberSpec(
        n_cells=8, packed_height=8.0, diameter=3.3, solvent_mass_flow=28.0,
    )).solve(_feed())
    assert any("CONSTANT" in p for p in res.provisional)
    assert any("interfacial" in p for p in res.provisional)


# --- release 0.5 ------------------------------------------------------------
def _quick(**kw):
    base = dict(n_cells=10, packed_height=8.0, diameter=3.3,
                solvent_mass_flow=28.0)
    base.update(kw)
    return RateBasedAbsorber(RateAbsorberSpec(**base))


def test_property_table_is_smooth_and_now_far_more_accurate():
    """Bicubic splines replaced bilinear patches in 0.5: the p* error fell
    from about 0.7 % to about 0.01 %, and the table is C2, which the Newton
    solve relies on."""
    v = _quick().solve(_feed()).detail["property_table"]
    assert v["max_rel_error_p_co2"] < 1e-3
    assert v["max_rel_error_free_mea"] < 1e-4


def test_newton_converges_in_few_steps_from_a_warm_start():
    """The coloured-Jacobian Newton of 0.5. Through 0.4 the trust-region solve
    took 200-700 evaluations from a warm start on tall columns."""
    ab = _quick()
    first = ab.solve(_feed())
    again = _quick(solvent_mass_flow=26.0).solve(
        _feed(), warm_start=first.detail["solution"])
    step = again.detail["homotopy"]
    assert len(step) == 1 and step[0]["lambda"] == 1.0
    assert step[0]["method"] == "newton"
    assert step[0]["residual"] < 1e-9
    assert step[0]["nfev"] < 250


def test_warm_start_does_not_change_the_answer():
    ab = _quick()
    cold = ab.solve(_feed())
    warm = _quick().solve(_feed(), warm_start=cold.detail["solution"])
    assert warm.co2_captured == pytest.approx(cold.co2_captured, rel=1e-9)


def test_fresh_solvent_can_be_solved():
    """Lean loading 0: the liquid-CO2 scale was 1e-12 through 0.4, and the
    column could not be solved at all."""
    res = _quick(lean_loading=0.0).solve(_feed())
    assert res.capture_fraction > 0.8


def test_henry_constant_is_the_solution_value():
    """E64: the absorber uses the N2O-analogy SOLUTION value; through 0.4 it
    used water's while documenting the solution's. The correlation matches the
    IDAES values stored in dataset D1 to 1e-4."""
    import json
    from pathlib import Path

    from occs.properties import mea_speciation as sp

    data = json.loads((Path(__file__).resolve().parents[1] / "validation"
                       / "data" / "idaes_mea_vle.json").read_text())["points"]
    worst = max(abs(sp.henry_co2_solution(r["T_K"], r["w_mea"])
                    / r["henry_Pa_m3_per_mol"] - 1.0) for r in data)
    assert worst < 1e-4
    assert sp.henry_co2_solution(313.15, 0.30) != pytest.approx(
        sp.henry_co2_solution(313.15), rel=1e-3)


def test_cooling_duty_is_consistent_with_the_energy_balance():
    """Through 0.4 the absorber reported n_cap dH_abs + max(water, 0) dH_vap,
    1.9x the heat the solvent actually gained. With a loop the adiabatic
    column books none (the loop's lean cooler does); in fixed-duty mode it
    books exactly the solvent's sensible gain."""
    loop_mode = _quick().solve(_feed())
    assert loop_mode.cooling_duty == 0.0
    fixed = _quick(q_reboiler_specific=3.6e6).solve(_feed())
    d = fixed.detail
    assert fixed.cooling_duty == pytest.approx(
        d["heat_to_solvent"], rel=1e-12)
    assert d["heat_to_solvent"] == pytest.approx(
        28.0 * 3700.0 * d["dT_liquid"], rel=1e-9)


def test_screening_vle_is_honoured_by_the_property_table():
    """Through 0.4 a 'screening' run took p* from the speciation model."""
    from occs.properties import vle
    from occs.properties.table import PropertyTable

    t = PropertyTable.build(model="screening", n_loading=40, n_T=8)
    assert t.p_co2_equilibrium(0.45, 330.0) == pytest.approx(
        vle.p_co2_equilibrium(0.45, 330.0, model="screening"), rel=0.01)
