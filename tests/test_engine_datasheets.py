"""Engine data sheets in data/engines and the case built from them."""
import csv
from pathlib import Path

import pytest

from occs.case import Case

ROOT = Path(__file__).resolve().parents[1]
ENG = ROOT / "data" / "engines"


def _rows(name):
    return list(csv.DictReader(open(ENG / name, newline="")))


def test_every_engine_row_cites_a_known_source():
    src = {r["source_id"] for r in _rows("sources.csv")}
    for r in _rows("engines_450-500kW.csv") + _rows("engine_prices.csv"):
        for s in r["source_id"].split(";"):
            assert s in src, (r, s)


def test_published_fuel_rate_matches_sfoc_times_power():
    # guards against swapped kW/PS on the MAN sheets (both were mis-read once)
    for r in _rows("engines_450-500kW.csv"):
        if r["sfoc_rated_g_kWh"] and r["fuel_rate_L_h"]:
            kg_h = float(r["sfoc_rated_g_kWh"]) * float(r["rating_kW"]) / 1e3
            assert kg_h / float(r["fuel_rate_L_h"]) == pytest.approx(0.84, rel=0.03), r["engine_id"]


def test_d2676_case_reproduces_the_published_rated_exhaust():
    c = Case.from_json(ROOT / "cases" / "man_d2676_le425_478kW.json")
    op = c.engine_map.operating_point(1.0)
    assert op.shaft_power == pytest.approx(478e3)
    m_exh = op.exhaust.n * sum(op.exhaust.y[k] * {"CO2": 0.04401, "H2O": 0.018015,
                                                   "O2": 0.031999, "N2": 0.028014,
                                                   "Ar": 0.039948, "SO2": 0.064066}.get(k, 0.0)
                                  for k in op.exhaust.y)
    assert m_exh * 3600 == pytest.approx(2540, rel=0.01)
