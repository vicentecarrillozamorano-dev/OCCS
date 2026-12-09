"""Tests del parche H2 (V. Carrillo, dic. 2026): src/occs/transport/enhancement_mcft.py.

Qué se verifica:
1. Con las dos piezas apagadas (k2 de Hikita, E_inf de película) el parche
   reproduce EXACTAMENTE el modelo original de occs (DeCourseyEnhancement, E95).
2. P2 tiende a E93 cuando D_A = D_B (límite analítico: penetración = película).
3. P2 aproxima el E_inf exacto de penetración (Danckwerts 1970, M76 del informe
   MCFT) con error < 5 % en el rango de la columna del remolcador.
4. P1 es 3-4,5 veces el k2 de Hikita (E66) entre 40 y 60 °C (el dato que motiva
   el parche) y escala linealmente con el factor f.
5. Límites de DeCoursey con P1-P2: E -> 1 (Ha -> 0) y E -> E_inf (Ha -> inf).
6. En el absorbedor rate-based, sin parche el resultado no cambia, y con parche
   el balance global de CO2 sigue cerrando a precisión de solver.
"""

import math

import pytest
from scipy.optimize import brentq
from scipy.special import erf, erfc

from occs.capture.absorber_rate import RateAbsorberSpec, RateBasedAbsorber
from occs.constants import MW
from occs.properties import mea_speciation
from occs.streams import GasStream
from occs.transport import DeCourseyEnhancement
from occs.transport.enhancement_mcft import (
    K2_FACTOR_MCFT,
    MCFTEnhancement,
    e_infinity_penetration,
    k2_mcft,
)

# estado local representativo del fondo de la columna (orden de magnitud del caso)
STATE = dict(k2=50.0, c_amine_free=1500.0, d_co2=1.5e-9, d_amine=0.75e-9,
             k_l=1.0e-4, c_co2_interface=0.05)


def _e_inf_penetration_exact(d_a, d_b, b_b, a_i, nu=2.0):
    """M76 (informe MCFT): E_inf exacto de penetración, A + nu B instantánea."""
    def f(b):
        lhs = nu * a_i * math.sqrt(d_a) * math.exp(-b * b / d_a) / erf(b / math.sqrt(d_a))
        rhs = b_b * math.sqrt(d_b) * math.exp(-b * b / d_b) / erfc(b / math.sqrt(d_b))
        return math.log(lhs) - math.log(rhs)
    s = math.sqrt(max(d_a, d_b))
    b = brentq(f, 1e-8 * s, 6.0 * s)
    return 1.0 / erf(b / math.sqrt(d_a))


# --- 1. parche apagado == occs original --------------------------------------
@pytest.mark.parametrize("ha_scale", [1e-3, 0.3, 1.0, 10.0, 300.0])
def test_patch_switched_off_reproduces_the_original(ha_scale):
    st = dict(STATE, k_l=STATE["k_l"] / ha_scale)
    ref = DeCourseyEnhancement().evaluate(**st)
    new = MCFTEnhancement(k2_source="hikita", e_inf_theory="film").evaluate(**st)
    assert new.e == pytest.approx(ref.e, rel=1e-12)
    assert new.e_infinity == pytest.approx(ref.e_infinity, rel=1e-12)
    assert new.hatta == pytest.approx(ref.hatta, rel=1e-12)
    assert MCFTEnhancement(k2_source="hikita").k2_of_T(320.0) is None


# --- 2. penetración == película si D_A = D_B ----------------------------------
def test_penetration_equals_film_when_diffusivities_are_equal():
    from occs.transport.enhancement import e_infinity
    for b, a in [(100.0, 0.1), (2000.0, 0.02), (10.0, 1.0)]:
        assert e_infinity_penetration(1e-9, b, 1e-9, a) == pytest.approx(
            e_infinity(1e-9, b, 1e-9, a), rel=1e-12)


# --- 3. P2 frente al E_inf exacto de penetración -----------------------------
@pytest.mark.parametrize("b_over_a", [20.0, 300.0, 5000.0, 50000.0])
def test_penetration_approximation_is_close_to_the_exact_solution(b_over_a):
    d_a, d_b = 1.5e-9, 0.75e-9           # D_MEA/D_CO2 = 0,5 como en occs
    a_i = 0.05
    approx = e_infinity_penetration(d_b, b_over_a * a_i, d_a, a_i)
    exact = _e_inf_penetration_exact(d_a, d_b, b_over_a * a_i, a_i)
    assert approx == pytest.approx(exact, rel=0.05)


def test_penetration_ceiling_is_higher_than_the_film_ceiling_for_slow_amine():
    """Con D_MEA < D_CO2 el techo de penetración supera al de película
    (factor -> sqrt(D_A/D_B) = 1,41 para C_B >> C_A,i)."""
    from occs.transport.enhancement import e_infinity
    pen = e_infinity_penetration(0.75e-9, 2000.0, 1.5e-9, 0.02)
    film = e_infinity(0.75e-9, 2000.0, 1.5e-9, 0.02)
    assert pen / film == pytest.approx(math.sqrt(2.0), rel=0.01)


# --- 4. P1 frente a Hikita -----------------------------------------------------
@pytest.mark.parametrize("T", [313.15, 323.15, 333.15])
def test_intrinsic_k2_is_several_times_hikita(T):
    ratio = k2_mcft(T) / (mea_speciation.k2_mea(T) / 1000.0)
    assert 3.0 < ratio < 4.5


def test_k2_scales_with_the_fitted_factor():
    assert k2_mcft(320.0, 2 * K2_FACTOR_MCFT) == pytest.approx(
        2 * k2_mcft(320.0), rel=1e-12)
    assert MCFTEnhancement().k2_of_T(320.0) == pytest.approx(k2_mcft(320.0))


# --- 5. límites de DeCoursey con el parche -----------------------------------
def test_decoursey_limits_with_the_patch():
    m = MCFTEnhancement()
    slow = m.evaluate(**dict(STATE, k2=1e-12))
    assert slow.e == pytest.approx(1.0, abs=1e-6)
    inst = m.evaluate(**dict(STATE, k2=1e12))
    assert inst.e == pytest.approx(inst.e_infinity, rel=1e-3)
    mid = m.evaluate(**STATE)
    assert 1.0 < mid.e <= mid.e_infinity


def test_invalid_options_are_rejected():
    with pytest.raises(ValueError):
        MCFTEnhancement(k2_source="luo")
    with pytest.raises(ValueError):
        MCFTEnhancement(e_inf_theory="surface")
    with pytest.raises(ValueError):
        MCFTEnhancement(k2_factor=0.0)


# --- 6. dentro del absorbedor -------------------------------------------------
def _feed():
    y = {"CO2": 0.0600, "H2O": 0.0740, "O2": 0.1300, "N2": 0.0}
    y["N2"] = 1.0 - sum(v for k, v in y.items() if k != "N2")
    return GasStream(n=40.0, y=y, T=313.15, P=101325.0)


def _spec(enh=None):
    return RateAbsorberSpec(n_cells=12, packed_height=4.0, diameter=0.9,
                            solvent_mass_flow=2.0, enhancement=enh)


def test_absorber_without_patch_is_unchanged():
    a = RateBasedAbsorber(_spec()).solve(_feed())
    b = RateBasedAbsorber(_spec(DeCourseyEnhancement())).solve(_feed())
    assert a.co2_captured == pytest.approx(b.co2_captured, rel=1e-12)


def test_absorber_with_patch_closes_the_co2_balance_and_captures_more():
    base = RateBasedAbsorber(_spec()).solve(_feed())
    res = RateBasedAbsorber(_spec(MCFTEnhancement())).solve(_feed())
    d = res.detail
    n_in = d["co2_in_mass"] / MW["CO2"]
    n_out = res.treated_gas.species_molar_flow("CO2")
    n_cap = res.co2_captured / MW["CO2"]
    assert n_out + n_cap == pytest.approx(n_in, rel=1e-8)
    gained = d["n_mea"] * (d["alpha_rich"] - d["alpha_lean"])
    assert gained == pytest.approx(n_cap, rel=1e-6)
    # más k2 y más E_inf => más flujo => más captura en la misma columna
    assert res.co2_captured > base.co2_captured
