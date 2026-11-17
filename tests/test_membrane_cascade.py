"""Multicomponent membrane cascade -- the second release 0.2 gate.

The gate is that a cascade can reach liquefaction purity, which the binary
single-stage model of release 0.1 could not. It does. The tests also pin the
finding that matters more: reaching that purity makes the technology's ship-level
result WORSE, not better, because the compression work scales with the whole
exhaust flow while only 3.6 mole per cent of it is the target.
"""

import math

import numpy as np
import pytest

from occs.capture.membrane_cascade import (
    CascadeSpec, PermeanceSet, ScreeningMembraneCascade, crossflow_stage,
    knock_out_water, local_permeate,
)
from occs.capture.membrane_ws import GPU, permeate_composition
from occs.constants import MW
from occs.streams import GasStream

SPECIES = ["CO2", "H2O", "O2", "N2"]


def _feed(y_co2=0.0358, y_h2o=0.0740, n=640.0):
    y = {"CO2": y_co2, "H2O": y_h2o, "O2": 0.1440, "N2": 0.0}
    y["N2"] = 1.0 - sum(v for k, v in y.items() if k != "N2")
    return GasStream(n=n, y=y, T=313.15, P=100825.0)


def _q(perm=None):
    perm = perm or PermeanceSet()
    return np.array([perm.as_dict(SPECIES)[s] for s in SPECIES])


# --- E36: the local permeate solve ---------------------------------------
def test_local_permeate_composition_sums_to_one():
    x = np.array([0.0358, 0.0740, 0.1440, 0.7462])
    y, _, _ = local_permeate(x, 3.0e5, 0.2e5, _q())
    assert y.sum() == pytest.approx(1.0, abs=1e-12)
    assert all(v >= 0.0 for v in y)


def test_local_permeate_satisfies_the_defining_flux_ratio():
    """Substitute the solution back into y_i = J_i / sum J."""
    x = np.array([0.0358, 0.0740, 0.1440, 0.7462])
    q = _q()
    y, j, _ = local_permeate(x, 3.0e5, 0.2e5, q)
    assert np.allclose(y, j / j.sum(), rtol=1e-10)


def test_fast_species_are_enriched():
    """Water is the fastest species here, so it must be enriched most."""
    x = np.array([0.0358, 0.0740, 0.1440, 0.7462])
    y, _, _ = local_permeate(x, 3.0e5, 0.2e5, _q())
    enrich = y / x
    assert enrich[SPECIES.index("H2O")] > enrich[SPECIES.index("CO2")]
    assert enrich[SPECIES.index("CO2")] > enrich[SPECIES.index("N2")]


def test_reduces_to_the_binary_weller_steiner_result():
    """With two species and complete mixing, the multicomponent local solve must
    agree with the binary Weller-Steiner root -- a cross-check between two
    independent derivations (E30 and E36)."""
    alpha, r = 30.0, 15.0
    p_h, p_l = 3.0e5, 3.0e5 / r
    for x_co2 in (0.01, 0.036, 0.10, 0.40):
        x = np.array([x_co2, 1.0 - x_co2])
        q = np.array([alpha, 1.0]) * 1e-10
        y, _, _ = local_permeate(x, p_h, p_l, q)
        assert y[0] == pytest.approx(
            permeate_composition(x_co2, alpha, r), rel=1e-8
        )


def test_no_driving_force_is_rejected():
    x = np.array([0.0358, 0.0740, 0.1440, 0.7462])
    with pytest.raises(ValueError, match="driving force"):
        local_permeate(x, 1.0e5, 1.0e5, _q())


# --- E37: the cross-flow module ------------------------------------------
def test_crossflow_conserves_every_species():
    feed = _feed()
    ret, perm = crossflow_stage(feed, SPECIES, _q(), 3.0e5, 0.2e5, 5000.0)
    n0 = np.array([feed.n * feed.y[s] for s in SPECIES])
    assert np.allclose(ret + perm, n0, rtol=1e-9)
    assert all(v >= 0.0 for v in ret)
    assert all(v >= 0.0 for v in perm)


def test_more_area_permeates_more():
    feed = _feed()
    cuts = [
        crossflow_stage(feed, SPECIES, _q(), 3.0e5, 0.2e5, a)[1].sum() / feed.n
        for a in (1e3, 3e3, 1e4, 3e4)
    ]
    assert cuts == sorted(cuts)
    assert cuts[-1] < 1.0


# --- E38: interstage water knockout --------------------------------------
def test_water_knockout_hits_the_target_and_conserves_the_rest():
    n = np.array([10.0, 40.0, 20.0, 30.0])
    out, removed = knock_out_water(n, SPECIES, 0.01)
    i = SPECIES.index("H2O")
    assert out[i] / out.sum() == pytest.approx(0.01, rel=1e-9)
    assert removed == pytest.approx(n[i] - out[i], rel=1e-12)
    for k in range(len(SPECIES)):
        if k != i:
            assert out[k] == n[k]


def test_water_knockout_never_adds_water():
    n = np.array([10.0, 0.05, 20.0, 30.0])
    out, removed = knock_out_water(n, SPECIES, 0.50)
    assert removed == 0.0
    assert np.allclose(out, n)


# --- the multicomponent finding the binary model could not see -----------
def test_first_stage_enriches_water_over_its_feed():
    """The result that justifies going multicomponent.

    Water is the fastest species, so the first stage permeate is several times
    richer in water than the gas fed to it. A binary CO2/N2 model cannot
    represent this at all.

    Release 0.5 changed the numbers, not the finding: the compressed feed is
    now cooled back to 40 degC and knocked out to saturation at 3 bar (E38)
    before stage 1. Through 0.4 the stage-1 feed was 3x supersaturated and the
    permeate came out 15-45 % water; it is now about 9 %, still 3-4x its feed.
    """
    from occs.properties import gas

    res = ScreeningMembraneCascade(
        CascadeSpec(stage_cuts=(0.25, 0.25, 0.35), target_recovery=None)
    ).solve(_feed())
    raw = res.detail["stage1_permeate_composition"]
    y_feed = gas.saturation_mole_fraction(313.15, 3.0e5)
    assert raw["H2O"] > 3.0 * y_feed
    assert res.detail["water_condensed_interstage"] > 0.0


def test_compressed_feed_is_knocked_out_to_saturation():
    """E38 applied to the feed: the aftercooler removes the water the
    compressed exhaust cannot hold, so stage 1 never sees a supersaturated
    gas. Through 0.4 it did, at about 3x saturation."""
    res = ScreeningMembraneCascade(
        CascadeSpec(target_recovery=None)
    ).solve(_feed())
    assert res.detail["feed_condensate"] > 0.0


def test_recovery_target_does_not_mutate_the_spec_and_warns_when_unreachable():
    """Through 0.4 solve() wrote the tuned cut into the caller's spec, so a
    second solve started from the first one's answer, and an unreachable
    target fell back to the design cut silently."""
    spec = CascadeSpec(target_recovery=0.60)
    before = spec.stage_cuts
    ScreeningMembraneCascade(spec).solve(_feed())
    assert spec.stage_cuts == before
    far = ScreeningMembraneCascade(
        CascadeSpec(target_recovery=0.9995)).solve(_feed())
    assert any("not reachable" in w for w in far.warnings)


def test_drying_below_cooling_water_saturation_is_charged():
    res = ScreeningMembraneCascade(CascadeSpec(target_recovery=None)).solve(_feed())
    d = res.detail
    assert d["w_chillers"] > 0.0
    dews = d["interstage_dew_points"]
    assert all(t < 313.15 for t in dews)
    if min(dews) < 273.15:
        assert any("adsorption dryer" in w for w in res.warnings)


def test_interstage_drying_is_what_makes_the_cascade_work():
    """Without water knockout the later stages enrich water instead of CO2, so
    the achievable purity collapses."""
    dry = ScreeningMembraneCascade(CascadeSpec(
        stage_cuts=(0.25, 0.25, 0.35), target_recovery=None,
        interstage_residual_h2o=(0.01, 0.001),
    )).solve(_feed())
    wet = ScreeningMembraneCascade(CascadeSpec(
        stage_cuts=(0.25, 0.25, 0.35), target_recovery=None,
        interstage_residual_h2o=(0.99, 0.99),
    )).solve(_feed())
    assert dry.co2_product_purity > wet.co2_product_purity


# --- THE GATE -------------------------------------------------------------
def test_cascade_reaches_liquefaction_purity():
    """Release 0.2 gate: a cascade must reach the ~95 % CO2 that liquefaction
    needs. The binary single stage of release 0.1 managed 16 %."""
    res = ScreeningMembraneCascade(
        CascadeSpec(stage_cuts=(0.25, 0.25, 0.35), target_recovery=None)
    ).solve(_feed())
    assert res.co2_product_purity > 0.95
    assert res.detail["purity_dry"] > 0.95
    assert not any("purity" in w for w in res.warnings)


def test_purity_improves_with_stage_count():
    purities = []
    for cuts in ((0.25,), (0.25, 0.25), (0.25, 0.25, 0.35)):
        r = ScreeningMembraneCascade(
            CascadeSpec(stage_cuts=cuts, target_recovery=None)
        ).solve(_feed())
        purities.append(r.co2_product_purity)
    assert purities == sorted(purities)
    assert purities[0] < 0.30 < purities[-1]


def test_recovery_and_purity_trade_off():
    """Pushing the first stage harder raises recovery and lowers purity. This is
    the fundamental cascade trade-off and it must be visible."""
    out = []
    for c1 in (0.25, 0.40, 0.55):
        d = ScreeningMembraneCascade(CascadeSpec(
            stage_cuts=(c1, 0.25, 0.35), target_recovery=None
        )).solve(_feed()).detail
        out.append((d["recovery"], d["purity_wet"], d["membrane_area"]))
    rec = [o[0] for o in out]
    pur = [o[1] for o in out]
    area = [o[2] for o in out]
    assert rec == sorted(rec)
    assert pur == sorted(pur, reverse=True)
    assert area == sorted(area)


# --- E39: the recycle ------------------------------------------------------
def test_recycle_fixed_point_is_damping_independent():
    """A unique fixed point: different damping must reach the same answer. If it
    did not, the 'converged' result would be an artefact of the iteration."""
    results = []
    for damp in (0.4, 0.7, 1.0):
        d = ScreeningMembraneCascade(CascadeSpec(
            stage_cuts=(0.25, 0.25), target_recovery=None,
            recycle_damping=damp,
        )).solve(_feed()).detail
        results.append((d["recovery"], d["purity_wet"]))
    for rec, pur in results[1:]:
        assert rec == pytest.approx(results[0][0], rel=1e-5)
        assert pur == pytest.approx(results[0][1], rel=1e-5)


def test_recycle_raises_recovery():
    with_rec = ScreeningMembraneCascade(CascadeSpec(
        stage_cuts=(0.25, 0.25), target_recovery=None, recycle_retentate=True
    )).solve(_feed())
    without = ScreeningMembraneCascade(CascadeSpec(
        stage_cuts=(0.25, 0.25), target_recovery=None, recycle_retentate=False
    )).solve(_feed())
    assert with_rec.detail["recovery"] > without.detail["recovery"]


# --- energy: the point of the whole exercise ------------------------------
def test_compression_work_dominates_and_scales_with_the_whole_feed():
    """The feed compressor works on the entire exhaust, of which only ~3.6 mole
    per cent is CO2. That is the structural reason the technology struggles at
    marine concentrations, and it must show up in the numbers."""
    d = ScreeningMembraneCascade(CascadeSpec(
        stage_cuts=(0.25, 0.25, 0.35), target_recovery=None
    )).solve(_feed()).detail
    assert d["w_feed_compressor"] > d["w_vacuum_pump"]
    assert d["specific_energy_kWh_per_t"] > 1000.0


def test_richer_feed_is_dramatically_easier_at_equal_recovery():
    """Feed concentration is the controlling variable, and this isolates it.

    The comparison must be made at EQUAL RECOVERY. Comparing at equal stage
    cuts instead measures something else entirely and reverses the apparent
    conclusion -- see the next test.
    """
    out = {}
    for y_co2 in (0.0358, 0.12):
        out[y_co2] = ScreeningMembraneCascade(CascadeSpec(
            stage_cuts=(0.25, 0.25), target_recovery=0.60
        )).solve(_feed(y_co2=y_co2)).detail
    lean, rich = out[0.0358], out[0.12]
    assert rich["specific_energy_kWh_per_t"] < 0.7 * lean[
        "specific_energy_kWh_per_t"
    ]
    assert rich["specific_area"] < lean["specific_area"]
    assert rich["purity_wet"] > lean["purity_wet"]


def test_fixed_stage_cuts_bleed_recovery_on_a_rich_feed():
    """A structural feature of fixed-cut cascades, worth knowing before tuning.

    Once a stage's feed is already nearly pure CO2 there is nothing left to
    enrich, so that stage's recovery collapses towards its stage cut. Holding
    the cuts fixed while enriching the feed therefore LOWERS overall recovery,
    even though each stage reaches higher purity. Cascades must be specified by
    recovery, not by cut, whenever feeds of different strength are compared.
    """
    lean = ScreeningMembraneCascade(CascadeSpec(
        stage_cuts=(0.25, 0.25, 0.35), target_recovery=None
    )).solve(_feed(y_co2=0.0358)).detail
    rich = ScreeningMembraneCascade(CascadeSpec(
        stage_cuts=(0.25, 0.25, 0.35), target_recovery=None
    )).solve(_feed(y_co2=0.12)).detail
    assert rich["recovery"] < lean["recovery"]
    assert rich["purity_wet"] > lean["purity_wet"]


def test_co2_balance_closes():
    feed = _feed()
    res = ScreeningMembraneCascade(CascadeSpec(
        stage_cuts=(0.25, 0.25, 0.35), target_recovery=None
    )).solve(feed)
    n_in = res.detail["co2_in_mass"] / MW["CO2"]
    assert res.detail["recovery"] == pytest.approx(
        res.co2_captured / MW["CO2"] / n_in, rel=1e-9
    )
    assert 0.0 < res.detail["recovery"] < 1.0


def test_recovery_target_is_met_when_reachable():
    """Two stages here rather than three: the target search re-solves the whole
    cascade at every bracketing step, so this is the expensive test in the file.
    """
    res = ScreeningMembraneCascade(CascadeSpec(
        stage_cuts=(0.25, 0.25), target_recovery=0.70
    )).solve(_feed())
    assert res.detail["recovery"] == pytest.approx(0.70, abs=0.02)


def test_declares_its_provisional_elements():
    res = ScreeningMembraneCascade(CascadeSpec(
        stage_cuts=(0.25, 0.25), target_recovery=None
    )).solve(_feed())
    assert res.provisional
    assert any("permeance" in p.lower() for p in res.provisional)
