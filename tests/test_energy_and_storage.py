"""Ship energy accounting and storage, verified against published figures.

The reference is the US MARAD / META on-board capture assessment. Its DUTIES
are fed in as inputs here and the resulting parasitic CO2 and net reduction are
compared with its published results, so this is a genuine reproduction of that
study's accounting rather than of its design.

Published figures used:
    electrical load            1 003.1 kW
    heat demand                7.75 GJ/h
    fuel for electricity       210.6 kg/h  -> 675 kg CO2/h
    fuel for heat              182.4 kg/h  -> 584 kg CO2/h   (23.53 kg fuel/GJ)
    total parasitic            1 260 kg CO2/h
    CO2 captured               2.3 t/h
    baseline ship emissions    3 800 kg CO2/h
    net reduction              ~29 %
    liquid CO2                 700 t in 615 m3
"""

import pytest

from occs import energy, storage
from occs.constants import LHV_FUEL
from occs.units import to_si

EL = 1003.1e3
Q = to_si(7.75, "GJ/h")
CAPTURED = to_si(2.3, "t/h")
BASELINE = to_si(3800.0, "kg/h")
PROPULSION_FUEL = to_si(1172.0, "kg/h")

# The published 23.53 kg fuel per GJ of heat implies LHV * eta = 42.5 MJ/kg,
# i.e. a boiler efficiency of 99.5 % on MGO. That is optimistic, and the
# consequence is quantified in test_realistic_boiler_efficiency_matters.
ETA_IMPLIED = 1.0 / (23.53e-9 * LHV_FUEL["MGO"])


@pytest.fixture
def util():
    return energy.ShipUtilities(
        sfoc_generator=to_si(210.0, "g/kWh"),
        aux_fuel="MGO",
        boiler_fuel="MGO",
        boiler_efficiency=ETA_IMPLIED,
        dh_steam=to_si(2.10, "MJ/kg"),
        electrical_margin=to_si(1280.0, "kW"),
        steam_capacity=to_si(1000.0, "kg/h"),
        # the published accounting charges ALL heat to fuel (182.4 kg/h is
        # exactly 7.75 GJ/h x 23.53 kg/GJ), so the reproduction disables E46
        waste_heat_credit=False,
    )


def _run(util):
    return energy.account(
        utilities=util, electrical_duty=EL, thermal_duty=Q, cooling_duty=0.0,
        co2_captured=CAPTURED, co2_baseline=BASELINE,
        propulsion_fuel=PROPULSION_FUEL,
    )


def test_implied_boiler_efficiency_is_near_unity():
    """Recovering the published fuel-per-GJ pins the implicit assumption."""
    assert ETA_IMPLIED == pytest.approx(0.995, abs=0.01)


def test_fuel_for_electricity_matches_published(util):
    res = _run(util)
    assert res.fuel_electrical * 3600.0 == pytest.approx(210.6, rel=0.01)


def test_fuel_for_heat_matches_published(util):
    res = _run(util)
    assert res.fuel_thermal * 3600.0 == pytest.approx(182.4, rel=0.01)


def test_parasitic_co2_matches_published(util):
    res = _run(util)
    assert res.co2_parasitic * 3600.0 == pytest.approx(1260.0, rel=0.01)


def test_net_reduction_matches_published(util):
    """60 % design capture delivering under 30 % net reduction -- the single
    most important reason an absorber-only model is not enough."""
    res = _run(util)
    assert res.net_reduction == pytest.approx(0.274, abs=0.01)
    assert res.net_reduction < 0.5 * (CAPTURED / BASELINE) + 0.05


def test_steam_demand_matches_published(util):
    res = _run(util)
    assert res.steam_required * 3600.0 == pytest.approx(3690.0, rel=0.03)


def test_economizer_shortfall_is_flagged(util):
    res = _run(util)
    assert any("economizer" in w for w in res.warnings)


def test_electrical_margin_is_respected(util):
    """1003 kW against a 1280 kW margin must NOT be flagged; 1400 kW must."""
    assert not any("electrical" in w for w in _run(util).warnings)
    res = energy.account(
        utilities=util, electrical_duty=1400e3, thermal_duty=Q,
        cooling_duty=0.0, co2_captured=CAPTURED, co2_baseline=BASELINE,
        propulsion_fuel=PROPULSION_FUEL,
    )
    assert any("electrical" in w for w in res.warnings)


def test_realistic_boiler_efficiency_matters(util):
    """The published estimate is optimistic, and by a quantifiable amount.

    Re-running with a realistic 85 % boiler efficiency raises the parasitic CO2
    and cuts the net reduction by roughly three percentage points. Worth
    knowing before quoting a published net figure.
    """
    optimistic = _run(util)
    util.boiler_efficiency = 0.85
    realistic = _run(util)
    assert realistic.co2_parasitic > optimistic.co2_parasitic
    drop = optimistic.net_reduction - realistic.net_reduction
    assert 0.01 < drop < 0.05


def test_negative_net_is_flagged(util):
    res = energy.account(
        utilities=util, electrical_duty=6e6, thermal_duty=Q, cooling_duty=0.0,
        co2_captured=CAPTURED, co2_baseline=BASELINE,
        propulsion_fuel=PROPULSION_FUEL,
    )
    assert res.net_co2_avoided < 0.0
    assert any("negative" in w for w in res.warnings)


# --- storage --------------------------------------------------------------
def test_published_tank_volume_is_reproduced():
    """700 t of liquid CO2 in about 615 m3 (E52)."""
    spec = storage.StorageSpec(rho_liquid=1138.0, fill_limit=1.0)
    rate = 700e3 / spec.voyage_duration
    res = storage.size_storage(spec, rate)
    assert res.co2_per_voyage == pytest.approx(700e3, rel=1e-12)
    assert res.liquid_volume == pytest.approx(615.0, rel=0.02)


def test_fill_limit_increases_the_gross_volume():
    spec = storage.StorageSpec(fill_limit=0.95)
    res = storage.size_storage(spec, 0.6)
    assert res.tank_volume == pytest.approx(res.liquid_volume / 0.95, rel=1e-12)


def test_tank_volume_scales_with_voyage_length():
    a = storage.size_storage(storage.StorageSpec(voyage_duration=6 * 86400.0), 0.6)
    b = storage.size_storage(storage.StorageSpec(voyage_duration=12 * 86400.0), 0.6)
    assert b.tank_volume == pytest.approx(2.0 * a.tank_volume, rel=1e-12)


def test_liquefaction_power_is_proportional_to_rate():
    spec = storage.StorageSpec()
    r1 = storage.size_storage(spec, 0.3)
    r2 = storage.size_storage(spec, 0.6)
    assert r2.liquefaction_power == pytest.approx(
        2.0 * r1.liquefaction_power, rel=1e-12
    )


# --- release 0.5: the waste-heat credit (E46) -------------------------------
def test_waste_heat_credit_removes_exactly_the_spare_steam(util):
    """With E46 on, the spare economizer steam is carbon-free and only the
    remainder of the duty burns boiler fuel."""
    off = _run(util)
    util.waste_heat_credit = True
    on = _run(util)
    q_wh = util.steam_capacity * util.dh_steam
    assert on.thermal_from_waste_heat == pytest.approx(q_wh, rel=1e-12)
    assert on.fuel_thermal == pytest.approx(
        (Q - q_wh) / (util.lhv_boiler * util.boiler_efficiency), rel=1e-12
    )
    assert on.net_reduction > off.net_reduction


def test_exhaust_can_limit_the_credit_below_the_economizer_rating(util):
    util.waste_heat_credit = True
    res = energy.account(
        utilities=util, electrical_duty=EL, thermal_duty=Q, cooling_duty=0.0,
        co2_captured=CAPTURED, co2_baseline=BASELINE,
        propulsion_fuel=PROPULSION_FUEL, waste_heat_available=100e3,
    )
    assert res.thermal_from_waste_heat == pytest.approx(100e3, rel=1e-12)
    assert any("exhaust can supply only" in w for w in res.warnings)


def test_exhaust_waste_heat_is_zero_below_the_dew_point_limit():
    from occs.streams import GasStream

    g = GasStream(n=100.0, y={"N2": 0.8, "O2": 0.2}, T=430.0, P=101325.0)
    assert energy.exhaust_waste_heat(g, 443.15) == 0.0
    g.T = 613.15
    q = energy.exhaust_waste_heat(g, 443.15)
    assert q == pytest.approx(100.0 * 29.9 * 170.0, rel=0.03)


def test_fuel_penalty_is_on_an_energy_basis_when_lhv_is_given(util):
    mass = _run(util)
    energy_basis = energy.account(
        utilities=util, electrical_duty=EL, thermal_duty=Q, cooling_duty=0.0,
        co2_captured=CAPTURED, co2_baseline=BASELINE,
        propulsion_fuel=PROPULSION_FUEL, propulsion_lhv=LHV_FUEL["HFO"],
    )
    assert energy_basis.fuel_penalty == pytest.approx(
        mass.fuel_penalty * LHV_FUEL["MGO"] / LHV_FUEL["HFO"], rel=1e-12
    )
