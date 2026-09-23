"""Exhaust model, verified against published marine engine figures.

The reference is the US MARAD / META on-board capture assessment: a 6.5 MW main
engine at 75 % load producing 64 729 kg/h of exhaust at about 340 degC with
3.8 vol% CO2 and roughly 3 650 kg/h of CO2. Only the exhaust MASS FLOW is used
as an input here; the CO2 mole fraction is a PREDICTION of the stoichiometry
(E4) and is compared against the published value.
"""

import pytest

from occs.constants import MW
from occs.fuel import DRY_AIR, Ambient, Fuel, engine_exhaust, exhaust_composition
from occs.units import to_si

# published figures
P_SHAFT = 6.5e6
M_EXHAUST = 64729.0 / 3600.0
CO2_PUBLISHED = 3650.0 / 3600.0
VOL_CO2_PUBLISHED = 0.038


@pytest.fixture
def op():
    fuel = Fuel.standard("HFO")
    # SFOC back-calculated from the published CO2 rate and the statutory C_F
    sfoc = CO2_PUBLISHED / fuel.carbon_factor / P_SHAFT
    return engine_exhaust(
        fuel, P_SHAFT, sfoc,
        m_exhaust=M_EXHAUST,
        T_exhaust=to_si(340.0, "degC"),
        P_exhaust=101325.0,
    )


def test_co2_rate_matches_published(op):
    assert op.co2_statutory == pytest.approx(CO2_PUBLISHED, rel=1e-6)


def test_predicted_co2_mole_fraction_matches_published(op):
    """3.8 vol% is a prediction here, not an input."""
    assert op.exhaust.y["CO2"] == pytest.approx(VOL_CO2_PUBLISHED, abs=0.001)


def test_excess_air_ratio_is_physical(op):
    """A large turbocharged marine engine runs very lean."""
    assert 3.0 < op.lam < 5.0


def test_exhaust_is_dry_relative_to_coal_flue_gas(op):
    """High excess air dilutes combustion water to a few mole per cent.

    This is why the quench evaporates rather than condenses (E21) -- the single
    most counter-intuitive consequence of marine conditions.
    """
    assert 0.02 < op.exhaust.y["H2O"] < 0.05
    assert op.exhaust.y["O2"] > 0.13


def test_exhaust_mass_balance_closes(op):
    """Products must equal the ACCOUNTED fuel mass plus air, exactly.

    Only C, H and S are followed (E4), so the closure is on
    w_accounted * m_fuel. For HFO the unfollowed remainder is ~1 % of the fuel,
    which is ~0.02 % of the exhaust -- checked below so the size of the
    simplification is pinned rather than assumed small.
    """
    m_air = op.lam * op.fuel.afr_stoich * op.m_fuel * (
        1.0 + op.ambient.humidity_ratio
    )
    m_accounted = op.fuel.w_accounted * op.m_fuel
    assert op.exhaust.mass_flow == pytest.approx(m_accounted + m_air, rel=1e-12)

    shortfall = (M_EXHAUST - op.exhaust.mass_flow) / M_EXHAUST
    assert 0.0 <= shortfall < 1e-3


def test_statutory_and_stoichiometric_carbon_factors_agree(op):
    """The assumed elemental composition must be consistent with the statutory
    C_F, or one of the two is wrong."""
    assert op.fuel.stoichiometric_carbon_factor == pytest.approx(
        op.fuel.carbon_factor, rel=0.02
    )


def test_composition_sums_to_one():
    y = exhaust_composition(Fuel.standard("MGO"), 3.5)
    assert sum(y.values()) == pytest.approx(1.0, abs=1e-12)


def test_carbon_atoms_are_conserved(op):
    """Every carbon atom in the fuel must appear as CO2 in the exhaust."""
    n_c_in = op.m_fuel * op.fuel.n_c
    assert op.exhaust.species_molar_flow("CO2") == pytest.approx(
        n_c_in, rel=1e-12
    )


def test_lambda_must_exceed_one():
    with pytest.raises(ValueError):
        exhaust_composition(Fuel.standard("HFO"), 0.9)


# --- release 0.5 ------------------------------------------------------------
@pytest.mark.parametrize("kind", ["HFO", "LFO", "MGO", "MDO", "LNG", "VLSFO"])
def test_every_standard_fuel_is_self_consistent(kind):
    """Each named fuel must exist, and its elemental analysis must agree with
    its statutory carbon factor. Through 0.4, LNG silently used the MGO
    composition (3.17 vs 2.75 kg/kg) and VLSFO raised KeyError."""
    f = Fuel.standard(kind)
    assert f.stoichiometric_carbon_factor == pytest.approx(
        f.carbon_factor, rel=0.02
    )


def test_unknown_fuel_raises_instead_of_falling_back():
    with pytest.raises(ValueError, match="unknown fuel"):
        Fuel.standard("methanol")


def test_lng_exhaust_is_wetter_and_leaner_in_co2_than_diesel():
    """Methane burns to 2 H2O per CO2; diesel to about 0.9."""
    y_lng = exhaust_composition(Fuel.standard("LNG"), 3.0)
    y_mgo = exhaust_composition(Fuel.standard("MGO"), 3.0)
    assert y_lng["H2O"] / y_lng["CO2"] > 1.9
    assert y_mgo["H2O"] / y_mgo["CO2"] < 1.2
    assert y_lng["CO2"] < y_mgo["CO2"]


def test_humid_intake_air_adds_water_and_nothing_else():
    """ISO 3046-1 intake air (25 degC, 30 % RH) carries ~0.95 mol% water, and
    all of it must appear in the exhaust. Carbon is untouched."""
    fuel = Fuel.standard("MGO")
    dry = exhaust_composition(fuel, 4.0, DRY_AIR)
    wet = exhaust_composition(fuel, 4.0, Ambient())
    assert Ambient().y_h2o == pytest.approx(0.0095, abs=2e-4)
    assert wet["H2O"] > dry["H2O"] + 0.008
    assert wet["CO2"] / wet["N2"] == pytest.approx(dry["CO2"] / dry["N2"], rel=1e-12)
