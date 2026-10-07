"""Loop dynamics E140-E146 (occs.dynamics) and the E114 change. [0.7]

Verification cases I1, I2, I3, I6 and I9 of validation/verification_matrix.md.
"""
import math
from dataclasses import replace
from pathlib import Path

import pytest

from occs import dynamics as D
from occs.case import Case

ROOT = Path(__file__).resolve().parents[1]
SPEC = D.LoopDynamicsSpec(n_loads=4, lean_offsets=(0.0, 0.02, 0.05, 0.09))


@pytest.fixture(scope="module")
def case():
    return Case.from_json(ROOT / "cases" / "small_vessel_500kW.json")


@pytest.fixture(scope="module")
def table(case):
    return D.build_table(case, SPEC)


def test_I1_constant_load_reproduces_the_quasi_steady_point(case, table):
    r = D.simulate(case, [0, 4 * 3600], [0.75, 0.75], spec=SPEC, table=table)
    assert abs(r.totals["error_qs_vs_dynamic"]) < 1e-3
    assert r.totals["peak_capture_difference"] < 1e-3
    q_qs = table.per_load(table.reboiler_qs, 0.75) * 4 * 3600 / 1e9
    assert r.totals["heat_GJ"] == pytest.approx(q_qs, rel=0.03)   # linear duty table


def test_I2_co2_books_close_over_a_transient(case, table):
    H = 2 * 3600
    r = D.simulate(case, [0, H, H, 2 * H, 2 * H, 3 * H],
                   [0.9, 0.9, 0.5, 0.5, 0.9, 0.9], spec=SPEC, table=table)
    t = r.totals
    # absorbed (gas side, column table) vs desorbed + inventory change (liquid side):
    # closes to the table's own gas/liquid consistency, ~2.4 % (recorded, I2)
    assert t["absorbed_t"] - t["desorbed_t"] - t["inventory_change_t"] == pytest.approx(
        0.0, abs=0.03 * t["absorbed_t"])


def test_quasi_steady_error_on_a_load_cycle_is_small(case, table):
    H = 3 * 3600
    r = D.simulate(case, [0, H, H, 2 * H, 2 * H, 3 * H],
                   [0.9, 0.9, 0.5, 0.5, 0.9, 0.9], spec=SPEC, table=table)
    assert 0.0 < r.totals["error_qs_vs_dynamic"] < 0.01
    assert r.totals["peak_capture_difference"] < 0.03


def test_I3_warm_up_heat_is_the_analytic_energy(case, table):
    t_off = 4 * 3600.0
    r = D.simulate(case, [0, 3600, 3600, 3600 + t_off, 3600 + t_off, 2 * 3600 + t_off],
                   [0.75, 0.75, 0.0, 0.0, 0.75, 0.75], spec=SPEC, table=table)
    s = SPEC
    M = table.design.solvent_design * s.tau_inventory
    dT = (case.stripper.T_reboiler - s.T_ambient) * (1 - math.exp(-(t_off + s.dt) / s.tau_cool))
    E = s.hot_fraction * M * case.absorber.cp_solvent * dT
    assert r.totals["starts"] == 1
    assert r.totals["warmup_GJ"] * 1e9 == pytest.approx(E, rel=0.005)
    assert r.totals["co2_lost_warmup_t"] > 0.0


def test_E146_keep_hot_needs_no_warm_up(case, table):
    s = replace(SPEC, keep_hot=True)
    r = D.simulate(case, [0, 3600, 3600, 5 * 3600, 5 * 3600, 6 * 3600],
                   [0.75, 0.75, 0.0, 0.0, 0.75, 0.75], spec=s, table=table)
    assert r.totals["warmup_GJ"] == 0.0 and r.totals["co2_lost_warmup_t"] == 0.0
    assert r.totals["standby_GJ"] > 0.0


def test_I6_step_refinement(case, table):
    H = 2 * 3600
    t, l = [0, H, H, 2 * H], [0.9, 0.9, 0.5, 0.5]
    a = D.simulate(case, t, l, spec=replace(SPEC, dt=20.0), table=table).totals
    b = D.simulate(case, t, l, spec=replace(SPEC, dt=10.0), table=table).totals
    assert a["co2_captured_t"] == pytest.approx(b["co2_captured_t"], rel=2e-3)


def test_I9_E114_lags_the_heat_not_the_capture(case):
    from occs.timeseries import evaluate_series

    rows = [{"time_s": 600.0 * i, "load": 0.75 if i < 3 else 0.5} for i in range(6)]
    r = evaluate_series(case, rows, window=600.0, tau=3000.0)
    assert "reboiler_kW_lagged" in r.series
    assert "co2_captured_kg_h_lagged" not in r.series
    r2 = evaluate_series(case, rows, window=600.0, tau=3000.0, lag_capture=True)
    assert "co2_captured_kg_h_lagged" in r2.series
    assert any("NOT a valid" in w for w in r2.warnings)
