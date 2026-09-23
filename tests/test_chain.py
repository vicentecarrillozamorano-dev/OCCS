"""End-to-end chain: balances across the whole system, and the headline results."""

import pytest

from conftest import CASE

from occs import Case, run
from occs.constants import MW
from occs.reporting import compare, report


@pytest.fixture(scope="module")
def results():
    return run(Case.from_json(CASE))


def test_all_three_technologies_run(results):
    assert set(results) == {"absorber", "membrane", "cascade"}


def test_exhaust_matches_the_published_reference(results):
    """The case's engine section must still reproduce the published exhaust."""
    op = results["absorber"].engine
    assert op.exhaust.y["CO2"] == pytest.approx(0.038, abs=0.001)
    assert op.co2_statutory * 3600.0 == pytest.approx(3650.0, rel=0.01)


@pytest.mark.parametrize("key", ["absorber", "membrane", "cascade"])
def test_carbon_closes_across_the_whole_chain(key, results):
    """Every carbon atom leaving the engine must end up in the treated gas or
    the product, across four modules and two unit conversions.

    The absorber and single-stage membrane close to machine precision. The
    CASCADE closes only to its recycle convergence tolerance (E39), because the
    reported stage streams come from the last sweep while the recycle estimate
    has moved on by up to that tolerance. That is a property of the iteration,
    not a modelling error, and it is asserted at the level it actually holds
    rather than papered over.
    """
    r = results[key]
    n_in = r.engine.exhaust.species_molar_flow("CO2")
    n_out = r.capture.treated_gas.species_molar_flow("CO2")
    n_cap = r.capture.co2_captured / MW["CO2"]
    tol = 1e-6 if key == "cascade" else 1e-9
    assert n_out + n_cap == pytest.approx(n_in, rel=tol)


@pytest.mark.parametrize("key", ["absorber", "membrane", "cascade"])
def test_quench_preserves_co2(key, results):
    r = results[key]
    assert r.quench.gas_out.species_molar_flow("CO2") == pytest.approx(
        r.engine.exhaust.species_molar_flow("CO2"), rel=1e-10
    )


@pytest.mark.parametrize("key", ["absorber", "membrane", "cascade"])
def test_pressure_drop_budget_is_accounted(key, results):
    r = results[key]
    fixed = (
        r.dP_total - r.capture.gas_side_dP
    )
    assert fixed == pytest.approx(1200.0, rel=1e-9)
    assert r.dP_allowable == pytest.approx(3000.0, rel=1e-9)
    assert r.dP_feasible


def test_marine_quench_is_evaporative(results):
    """Pinning the marine-specific result: at lambda ~ 4 the exhaust dew point
    sits below the quench outlet, so the direct-contact cooler adds water."""
    q = results["absorber"].quench
    assert q.mode == "evaporative"
    assert 290.0 < q.dew_point_in < 305.0
    assert q.water_makeup_mass > 0.0


def test_absorber_net_reduction_is_far_below_its_capture_fraction(results):
    """The central point of the whole chain: 60 % capture does NOT mean 60 %
    reduction. Published assessments of this class of system land near 29 %."""
    r = results["absorber"]
    assert r.capture.capture_fraction == pytest.approx(0.60, rel=1e-6)
    assert 0.20 < r.energy.net_reduction < 0.40
    assert r.energy.net_reduction < 0.6 * r.capture.capture_fraction


def test_absorber_fuel_penalty_is_in_the_published_range(results):
    """Amine OCCS fuel penalties are reported in the range 9-30 %."""
    assert 0.05 < results["absorber"].energy.fuel_penalty < 0.45


def test_single_stage_membrane_is_net_negative_at_marine_co2(results):
    """The headline membrane finding, pinned.

    A single-stage polymeric membrane on ~3.6 vol% CO2 consumes so much
    compression work that the system emits more than it captures. This is a
    screening conclusion, not a bug: it is what motivates the multi-stage
    cascade of release 0.2, and any future change that makes this test pass a
    positive net reduction should be treated as suspect until explained.
    """
    r = results["membrane"]
    assert r.energy.net_co2_avoided < 0.0
    assert r.energy.net_reduction < 0.0
    assert r.capture.co2_product_purity < 0.30


def test_absorber_beats_the_membrane_on_the_ship_terms(results):
    a, m = results["absorber"], results["membrane"]
    assert a.energy.net_reduction > m.energy.net_reduction
    assert m.energy.electrical_duty > 4.0 * a.energy.electrical_duty


def test_making_the_membrane_work_makes_it_worse(results):
    """The central release 0.2 membrane finding, pinned end to end.

    The cascade is the model that can actually deliver a liquefiable product --
    96-98 % CO2 against the single stage's 16 %. Doing so costs interstage
    recompression on top of a feed compressor that works on the whole exhaust,
    of which only 3.6 mole per cent is the target. So the technology's
    ship-level result gets WORSE the more competently it is modelled, and the
    binary single stage flattered it by never reaching a usable product.
    """
    single, cascade = results["membrane"], results["cascade"]
    assert cascade.capture.co2_product_purity > 0.95
    assert single.capture.co2_product_purity < 0.30
    assert cascade.energy.net_reduction < single.energy.net_reduction < 0.0
    assert cascade.energy.electrical_duty > single.energy.electrical_duty


def test_cascade_sees_the_water_the_binary_model_cannot(results):
    """Multicomponent, so the first-stage permeate composition exists at all --
    and it shows the first stage acting largely as a dehydrator."""
    d = results["cascade"].capture.detail
    raw = d["stage1_permeate_composition"]
    assert set(raw) >= {"CO2", "H2O", "N2", "O2"}
    assert raw["H2O"] > 0.05      # after the 0.5 aftercooler knockout (E38)
    assert d["water_condensed_interstage"] > 0.0
    assert "y_permeate" not in d          # that is the binary model's key


def test_steam_demand_exceeds_the_economizer(results):
    """Waste heat is the binding utility constraint, as published assessments
    also find."""
    r = results["absorber"]
    case = Case.from_json(CASE)
    assert r.energy.steam_required > case.utilities.steam_capacity
    assert any("economizer" in w for w in r.warnings)


@pytest.mark.parametrize("key", ["absorber", "membrane", "cascade"])
def test_every_result_declares_its_provisional_elements(key, results):
    assert results[key].provisional


@pytest.mark.parametrize("key", ["absorber", "membrane", "cascade"])
def test_report_renders(key, results):
    txt = report(results[key], "test")
    assert "NET reduction" in txt
    assert "Provisional model elements" in txt
    assert len(txt.splitlines()) > 40


def test_comparison_table_renders(results):
    txt = compare(results)
    assert "absorber" in txt and "membrane" in txt


def test_cli_runs():
    from occs.cli import main
    assert main(["run", str(CASE)]) == 0
