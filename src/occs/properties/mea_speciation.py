"""Speciation-based property package for the MEA-CO2-H2O system.

This replaces the provisional anchor-fitted correlation of release 0.1. The
important difference is not accuracy -- it is that the physics now carries the
structure, so quantities that were INPUTS become PREDICTIONS.

Most importantly, the differential heat of absorption is no longer specified.
It follows from the temperature dependence of the reaction network by
Gibbs-Helmholtz, and the value it predicts (about 83 kJ/mol at low loading,
falling towards 62 kJ/mol as loading approaches 0.5, with the release 0.4
calibration) can be compared against calorimetry. Reproducing both the magnitude and the downward trend, having been
told neither, is real evidence that the reaction network is right. In release
0.1 the same comparison was an identity and told us nothing.

What the model is
-----------------
A pseudo-equilibrium ("Kent-Eisenberg") model: the full reaction network with
published temperature-dependent equilibrium constants on a mole-fraction basis,
IDEAL activities, and exactly two amine-specific constants calibrated against
VLE data to absorb the activity coefficients an ideal model omits.

Reaction network, all on a mole-fraction basis (E60):

    MEACOO- + H2O  <->  MEA + HCO3-       carbamate reversion    [calibrated]
    CO2 + 2H2O     <->  HCO3- + H3O+      CO2 hydration
    HCO3- + H2O    <->  CO3-- + H3O+      bicarbonate dissociation
    MEAH+ + H2O    <->  MEA + H3O+        amine protonation      [calibrated]
    2H2O           <->  H3O+ + OH-        water dissociation

plus three conservation statements -- total amine, total CO2 and
electroneutrality. Eight species, eight equations (E61).

CO2 partial pressure follows from Henry's law on the free molecular CO2 (E62),
and the heat of absorption from Gibbs-Helmholtz (E63).

What the model is NOT
--------------------
Ideal activities. The calibrated carbamate offset is a factor of 4.0 on the
equilibrium constant, and that number is the size of the non-ideality being
swept up. The consequence is that the SPECIATION should be read as approximate
even at loadings where the CO2 partial pressure fits well. Do not present
computed species concentrations as though they were measured.

Exact where it matters most. Since 0.7 the offsets are calibrated against
MEASURED p*_CO2 (Aronu et al. 2011; Jou et al. 1995; datasets D4-D5), but two
offsets on ideal activities leave the lean absorber end about 20 % low in p*
and a bias with solvent strength (-0.36 in ln p* at 15 wt%, +0.25 at 45 wt%);
the fit is for 30 wt%. From 0.4 to 0.6 the target was the IDAES model surface
D1, which turned out to carry the same bias as the model did
(docs/theory.md 6.9).

Release 0.4 changed the calibration
-----------------------------------
Through release 0.3 the offsets were CONSTANTS fitted at 313.15 K to five
order-of-magnitude anchor values invented in release 0.1. The IDAES-oracle
comparison showed that this was the dominant error in the whole simulator:
p*_CO2 was too high by a factor of 25 at a loading of 0.2 and 40 degC, which
made 98 % capture from a marine exhaust THERMODYNAMICALLY IMPOSSIBLE, and too
high by a factor of 23 at 120 degC, which made the stripper reach a lean
loading of 0.068 that no real plant achieves.

Release 0.4 replaces both the form and the target (E67): the offsets are now
``a + b (1000/T - 1000/T_ref)``, fitted over 243 points spanning 313-393 K,
20-40 wt% MEA and loadings 0.10-0.50. The heat of absorption, which is a
PREDICTION and was not part of the objective, moved INTO the calorimetric band
rather than out of it -- see docs/theory.md 4.8.

References -- every constant carries its source in
``src/occs/data/mea_chemistry.json``:

E60  Equilibrium constants, ln K = A + B/T + C ln T + D T, mole-fraction basis.
     Austgen (1989), as tabulated by Freguia (2002), Table 2.1. The
     mole-fraction basis was verified independently against the molarity-basis
     first dissociation constant of carbonic acid and against Kw; see the data
     file's ``_basis_check``.
E61  The eight-equation system and its solution.
E62  p_CO2 = H_CO2(T) x_CO2, H from the same table, verified against the
     measured solubility of CO2 in water at 25 degC.
E63  dH_abs = -R d(ln p*_CO2)/d(1/T) at fixed loading -- a PREDICTION.
E64  Physical solubility of CO2 in the amine solution via the N2O analogy.
     Versteeg & van Swaaij (1988); analogy after Clarke (1964). For release 0.3.
E65  Diffusivity of CO2 in water, Versteeg & van Swaaij (1988), with the
     modified Stokes-Einstein correction to solution viscosity. For release 0.3.
E66  Second-order kinetics of CO2 with MEA, Hikita et al. (1977). For 0.3.
E67  The calibrated ln K offsets and their temperature dependence. [0.4;
     refitted to measured data in 0.7]
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, least_squares, root

from ..constants import MW, R_GAS

_DATA = Path(__file__).resolve().parents[1] / "data" / "mea_chemistry.json"

#: Species carried by the speciation solve, in solver order.
SPECIES = ("CO2", "HCO3", "CO3", "MEA", "MEAH", "MEACOO", "H3O", "OH")

#: Still True after the 0.7 recalibration to MEASURED p*_CO2, for a different
#: reason than in 0.4-0.6 (when the target was the IDAES model surface): two
#: offsets on an ideal-activity network leave p* about 20 % low at the lean
#: absorber end, and the heat of absorption it predicts is ~16 kJ/mol low at
#: 120 degC. See docs/theory.md 6.9 and validation/datasets.md D4-D6.
IS_PROVISIONAL = True


@lru_cache(maxsize=1)
def chemistry() -> dict:
    """The chemistry data file, loaded once."""
    with open(_DATA, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _poly_lnk(c: dict, T: float) -> float:
    return c["A"] + c["B"] / T + c["C"] * math.log(T) + c["D"] * T


def ln_k(reaction: str, T: float, offset: float = 0.0) -> float:
    """ln K for one reaction at temperature T. E60."""
    return _poly_lnk(chemistry()["reactions"][reaction], T) + offset


def henry_co2_water(T: float) -> float:
    """Henry's constant for molecular CO2 in water, Pa per mole fraction. E62."""
    return math.exp(_poly_lnk(chemistry()["henry_co2_water"], T))


def calibration(T: float) -> tuple[float, float]:
    """The two calibrated ln K offsets at temperature T. E67.

    The offsets take the form ``a + b (1000/T - 1000/T_ref)``. The constant
    term is an entropy/activity correction; the 1/T term is an ENTHALPY
    correction, and it is what release 0.4 added. Through release 0.3 the
    offsets were constants fitted at a single temperature, which made every
    stripper-side result an extrapolation.

    Returns ``(carbamate reversion, amine protonation)``.
    """
    c = chemistry()["calibration"]
    u = 1000.0 / T - 1000.0 / float(c["reference_T_K"])
    carb = c["d_ln_K_carbamate_reversion"]
    prot = c["d_ln_K_mea_protonation"]
    return (
        float(carb["a"]) + float(carb["b"]) * u,
        float(prot["a"]) + float(prot["b"]) * u,
    )


def apparent_mole_fractions(
    mea_mass_fraction: float, loading: float
) -> tuple[float, float]:
    """Apparent mole fractions of total amine and total CO2.

    'Apparent' means before speciation: the solution is described as MEA +
    H2O + CO2, which is how solvents are specified and how loading is defined.
    """
    if not 0.0 < mea_mass_fraction < 1.0:
        raise ValueError("mea_mass_fraction must lie in (0, 1)")
    n_mea = mea_mass_fraction / MW["MEA"]
    n_h2o = (1.0 - mea_mass_fraction) / MW["H2O"]
    n_co2 = n_mea * loading
    total = n_mea + n_h2o + n_co2
    return n_mea / total, n_co2 / total


# --------------------------------------------------------------------------
# the speciation solve
# --------------------------------------------------------------------------
@dataclass
class Speciation:
    """Liquid-phase composition, mole fractions."""

    x: dict[str, float]
    T: float
    mea_mass_fraction: float
    loading: float
    residual: float
    converged: bool

    @property
    def x_h2o(self) -> float:
        return 1.0 - sum(self.x[s] for s in SPECIES)

    @property
    def free_mea(self) -> float:
        """Free (unreacted, unprotonated) MEA mole fraction.

        This is the quantity the kinetics of release 0.3 needs, and it is the
        reason a speciation model is worth having at all: an empirical VLE
        correlation cannot supply it.
        """
        return self.x["MEA"]

    @property
    def ph(self) -> float:
        """Approximate pH, for orientation only.

        Converts the H3O+ mole fraction to molarity with the solvent molar
        density of water. Reported because a loaded MEA solution should sit
        near pH 9-10.5, so it is a cheap sanity check on the speciation.
        """
        # molar density of pure water, mol/L, used to turn a mole fraction
        # into an approximate molarity: 1 L of water is 1000 g / 18.015 g/mol.
        c_water = 1000.0 / (MW["H2O"] * 1000.0)          # 55.51 mol/L
        molarity = self.x["H3O"] * c_water / self.x_h2o
        return -math.log10(max(molarity, 1e-30))

    @property
    def carbamate_share(self) -> float:
        """Fraction of bound CO2 held as carbamate."""
        total_co2 = (
            self.x["CO2"] + self.x["HCO3"] + self.x["CO3"] + self.x["MEACOO"]
        )
        return self.x["MEACOO"] / total_co2 if total_co2 > 0.0 else 0.0

    @property
    def bicarbonate_share(self) -> float:
        total_co2 = (
            self.x["CO2"] + self.x["HCO3"] + self.x["CO3"] + self.x["MEACOO"]
        )
        return self.x["HCO3"] / total_co2 if total_co2 > 0.0 else 0.0

    def charge_balance_error(self) -> float:
        """Residual electroneutrality, normalised. Should be ~1e-14."""
        x = self.x
        cations = x["MEAH"] + x["H3O"]
        anions = x["HCO3"] + 2.0 * x["CO3"] + x["MEACOO"] + x["OH"]
        scale = max(cations, anions, 1e-30)
        return abs(cations - anions) / scale


# module-level warm-start cache: the solve is called thousands of times in a
# sweep and a warm start makes it about 15x faster than a cold one.
_WARM: dict[tuple, np.ndarray] = {}


def speciate(
    T: float,
    mea_mass_fraction: float,
    loading: float,
    *,
    offsets: tuple[float, float] | None = None,
    strict: bool = True,
) -> Speciation:
    """Solve the eight-equation speciation system. E61.

    The residuals are written as differences of logarithms for the five
    equilibria and as normalised ratios for the three balances, so every
    residual is O(1) and the system is well scaled without hand-tuning.
    """
    v = chemistry()["validity"]
    if strict:
        lo, hi = v["loading"]
        if not lo <= loading <= hi:
            raise ValueError(
                f"loading {loading:.4f} outside validity [{lo}, {hi}]; pass "
                f"strict=False to extrapolate deliberately"
            )
        wlo, whi = v["mea_mass_fraction"]
        if not wlo <= mea_mass_fraction <= whi:
            raise ValueError(
                f"MEA mass fraction {mea_mass_fraction:.3f} outside validity "
                f"[{wlo}, {whi}]; pass strict=False to extrapolate deliberately"
            )
        tlo, thi = v["T_K"]
        if not tlo <= T <= thi:
            raise ValueError(
                f"T = {T:.2f} K outside validity [{tlo}, {thi}] K"
            )

    d_carb, d_prot = calibration(T) if offsets is None else offsets
    a_tot, c_tot = apparent_mole_fractions(mea_mass_fraction, loading)
    if c_tot <= 0.0:
        raise ValueError("loading must be positive for a speciation solve")

    lkc = ln_k("carbamate_reversion", T, d_carb)
    lk1 = ln_k("co2_hydration", T)
    lk2 = ln_k("bicarbonate_dissociation", T)
    lkp = ln_k("mea_protonation", T, d_prot)
    lkw = ln_k("water_dissociation", T)

    def residual(u: np.ndarray) -> np.ndarray:
        co2, hco3, co3, mea, meah, carb, h3o, oh = np.exp(u)
        xw = 1.0 - (co2 + hco3 + co3 + mea + meah + carb + h3o + oh)
        xw = max(xw, 1e-9)
        lw = math.log(xw)
        return np.array([
            # five equilibria, as log-ratios
            np.log(mea) + np.log(hco3) - (lkc + np.log(carb) + lw),
            np.log(hco3) + np.log(h3o) - (lk1 + np.log(co2) + 2.0 * lw),
            np.log(co3) + np.log(h3o) - (lk2 + np.log(hco3) + lw),
            np.log(mea) + np.log(h3o) - (lkp + np.log(meah) + lw),
            np.log(h3o) + np.log(oh) - (lkw + 2.0 * lw),
            # three conservation statements, normalised
            (mea + meah + carb) / a_tot - 1.0,
            (co2 + hco3 + co3 + carb) / c_tot - 1.0,
            (meah + h3o - hco3 - 2.0 * co3 - carb - oh) / a_tot,
        ])

    # Warm-start key. Since 0.4 the offsets depend on T, so keying on their
    # exact values made one entry per temperature and the cache grew without
    # bound; bucketing them keeps it small, and the residual check below plus
    # the cold-start fallback mean a stale start can only cost time, never
    # accuracy.
    key = (round(mea_mass_fraction, 4), round(d_carb, 2), round(d_prot, 2))
    if len(_WARM) > 512:
        _WARM.clear()
    u0 = _WARM.get(key)
    if u0 is None:
        # cold start: assume the carbamate route dominates, which it does
        # below a loading of about 0.5 -- CO2 + 2 MEA -> MEACOO- + MEAH+
        carb0 = 0.90 * c_tot
        guess = {
            "MEACOO": carb0,
            "MEAH": carb0,
            "MEA": max(a_tot - 2.0 * carb0, 0.02 * a_tot),
            "HCO3": 0.08 * c_tot,
            "CO3": 0.02 * c_tot,
            "H3O": 1e-10,
            "OH": 1e-5,
            "CO2": max(math.exp(lk1) * 1e-3, 1e-14),
        }
        u0 = np.log(np.array([guess[s] for s in SPECIES]))

    sol = root(residual, u0, method="hybr", tol=1e-13)
    res = float(np.max(np.abs(residual(sol.x))))
    if not sol.success or res > 1e-8:
        # fall back to a bounded least-squares solve from a cold start
        carb0 = 0.90 * c_tot
        guess = {
            "MEACOO": carb0, "MEAH": carb0,
            "MEA": max(a_tot - 2.0 * carb0, 0.02 * a_tot),
            "HCO3": 0.08 * c_tot, "CO3": 0.02 * c_tot,
            "H3O": 1e-10, "OH": 1e-5,
            "CO2": max(math.exp(lk1) * 1e-3, 1e-14),
        }
        cold = np.log(np.array([guess[s] for s in SPECIES]))
        ls = least_squares(residual, cold, method="trf",
                           xtol=1e-15, ftol=1e-15, gtol=1e-15, max_nfev=20000)
        sol_x, res = ls.x, float(np.max(np.abs(residual(ls.x))))
        ok = res < 1e-8
    else:
        sol_x, ok = sol.x, True

    if ok:
        _WARM[key] = sol_x
    if not ok:
        raise RuntimeError(
            f"speciation failed to converge at T = {T:.2f} K, loading = "
            f"{loading:.4f}, w_MEA = {mea_mass_fraction:.3f} "
            f"(worst residual {res:.2e})"
        )

    return Speciation(
        x=dict(zip(SPECIES, (float(z) for z in np.exp(sol_x)))),
        T=T,
        mea_mass_fraction=mea_mass_fraction,
        loading=loading,
        residual=res,
        converged=ok,
    )


# --------------------------------------------------------------------------
# the public property interface
# --------------------------------------------------------------------------
def p_co2_equilibrium(
    loading: float,
    T: float,
    mea_mass_fraction: float = 0.30,
    *,
    strict: bool = True,
) -> float:
    """Equilibrium CO2 partial pressure over loaded MEA, Pa. E62."""
    s = speciate(T, mea_mass_fraction, loading, strict=strict)
    return henry_co2_water(T) * s.x["CO2"]


def loading_equilibrium(
    p_co2: float,
    T: float,
    mea_mass_fraction: float = 0.30,
    *,
    strict: bool = True,
) -> float:
    """Loading in equilibrium with a given CO2 partial pressure.

    Inverse of :func:`p_co2_equilibrium`. Monotonicity of the forward function
    is what makes this well posed, and it is asserted in the tests rather than
    assumed.
    """
    v = chemistry()["validity"]
    lo, hi = v["loading"]
    if strict:
        # the forward calls below are non-strict, so check here; through 0.4
        # an out-of-range T was accepted silently by the inverse
        tlo, thi = v["T_K"]
        if not tlo <= T <= thi:
            raise ValueError(f"T = {T:.2f} K outside validity [{tlo}, {thi}] K")
        wlo, whi = v["mea_mass_fraction"]
        if not wlo <= mea_mass_fraction <= whi:
            raise ValueError(
                f"MEA mass fraction {mea_mass_fraction:.3f} outside validity"
            )
    if p_co2 <= 0.0:
        return lo

    def f(a: float) -> float:
        return math.log(
            p_co2_equilibrium(a, T, mea_mass_fraction, strict=False)
        ) - math.log(p_co2)

    if f(lo) > 0.0:
        if strict:
            raise ValueError(
                f"p_CO2 = {p_co2:.3g} Pa at {T:.1f} K is below the equilibrium "
                f"pressure at the lowest valid loading {lo}; the answer would "
                f"be a clamp, not a solution. Pass strict=False to accept {lo}."
            )
        return lo
    if f(hi) < 0.0:
        if strict:
            raise ValueError(
                f"p_CO2 = {p_co2:.1f} Pa at {T:.1f} K needs a loading above "
                f"the validity limit {hi}: the solvent cannot be loaded this "
                f"far in this model"
            )
        return hi
    return float(brentq(f, lo, hi, xtol=1e-12, rtol=1e-13))


def dh_absorption(
    loading: float = 0.30,
    T: float = 313.15,
    mea_mass_fraction: float = 0.30,
    *,
    dT: float = 10.0,
    strict: bool = False,
) -> float:
    """Differential heat of CO2 absorption, J/mol CO2, positive = exothermic.

    A PREDICTION, by Gibbs-Helmholtz (E63):

        dH_abs = -R d(ln p*_CO2) / d(1/T)    at fixed loading

    evaluated by a central difference in 1/T. This is the single most important
    change from release 0.1, where the heat of absorption was an input and the
    Gibbs-Helmholtz test was therefore an identity. Here the comparison against
    calorimetry is a genuine test of the reaction network.
    """
    t1, t2 = T - dT, T + dT
    lp1 = math.log(
        p_co2_equilibrium(loading, t1, mea_mass_fraction, strict=strict)
    )
    lp2 = math.log(
        p_co2_equilibrium(loading, t2, mea_mass_fraction, strict=strict)
    )
    return -R_GAS * (lp2 - lp1) / (1.0 / t2 - 1.0 / t1)


# --------------------------------------------------------------------------
# properties for the rate-based model of release 0.3
# --------------------------------------------------------------------------
def henry_co2_solution(
    T: float,
    mea_mass_fraction: float | None = None,
    *,
    henry_n2o_solution: float | None = None,
) -> float:
    """Physical solubility of CO2 in the amine solution, Pa m3/mol. E64.

    CO2 reacts, so its physical solubility in an amine cannot be measured
    directly. The standard route is the N2O analogy. Three ways to call it:

    * ``mea_mass_fraction`` given: the Jiru et al. (2012) mixing rule for
      aqueous MEA (the form IDAES uses), with the solvent mass fraction on a
      CO2-free basis. This is what the rate-based absorber uses from 0.5.
    * ``henry_n2o_solution`` given: the plain analogy on a measured N2O value.
    * neither: the WATER value, i.e. the dilute limit. Through 0.4 the
      absorber called it this way while documenting the solution value; the
      difference at 30 wt% and 40 degC is about 4 %.
    """
    c = chemistry()["physical_solubility_n2o_analogy"]
    if mea_mass_fraction is not None:
        m = c["mea_solution"]
        h_co2_w = m["h_co2_water"]["a"] * math.exp(m["h_co2_water"]["b"] / T)
        h_n2o_w = m["h_n2o_water"]["a"] * math.exp(m["h_n2o_water"]["b"] / T)
        h_n2o_m = m["h_n2o_mea"]["a"] * math.exp(m["h_n2o_mea"]["b"] / T)
        h_co2_m = h_n2o_m * h_co2_w / h_n2o_w
        w_m = mea_mass_fraction
        w_w = 1.0 - w_m
        t = T - 273.15
        c1, c2, c3, c4 = m["lwm"]
        lwm = c1 + c2 * t + c3 * t * t + c4 * w_w
        return math.exp(
            w_m * math.log(h_co2_m) + w_w * math.log(h_co2_w) + w_m * w_w * lwm
        )
    h_co2_w = c["co2_water"]["a"] * math.exp(c["co2_water"]["b"] / T)
    h_n2o_w = c["n2o_water"]["a"] * math.exp(c["n2o_water"]["b"] / T)
    if henry_n2o_solution is None:
        return h_co2_w
    return henry_n2o_solution * h_co2_w / h_n2o_w


def diffusivity_co2_water(T: float) -> float:
    """Diffusivity of CO2 in water, m2/s. E65."""
    c = chemistry()["diffusivity"]["co2_water"]
    return c["a"] * math.exp(c["b"] / T)


def diffusivity_co2_solution(
    T: float, viscosity_ratio: float = 1.0
) -> float:
    """Diffusivity of CO2 in the solution via modified Stokes-Einstein. E65.

    ``viscosity_ratio`` is mu_water / mu_solution, so a more viscous loaded
    solvent (ratio < 1) diffuses more slowly.
    """
    n = chemistry()["diffusivity"]["_stokes_einstein_exponent"]
    return diffusivity_co2_water(T) * viscosity_ratio ** n


def k2_mea(T: float) -> float:
    """Second-order rate constant for CO2 + MEA, m3/(kmol s). E66."""
    c = chemistry()["kinetics"]
    return 10.0 ** (c["A"] + c["B"] / T)


# --------------------------------------------------------------------------
# calibration utilities
# --------------------------------------------------------------------------
#: The two calibration targets E67 can be fitted to [0.7]. "measured" is the
#: default since 0.7; "idaes" is the model surface D1 used in 0.4-0.6.
CALIBRATION_TARGETS = ("measured", "idaes")


def calibration_target(source: str | None = None) -> list[dict]:
    """The VLE points the offsets are fitted to.

    ``source`` is ``"measured"`` or ``"idaes"``; by default, the target the
    stored calibration was fitted to (``calibration._target`` in the data
    file), so that ``fit_offsets()`` reproduces the stored numbers.

    * ``"measured"`` (0.7): the p*_CO2 MEASUREMENTS of Aronu et al. (2011) and
      Jou et al. (1995), ``validation/data/measured_mea_vle.csv``, restricted by
      ``calibration._target_selection``. Rows whose p_CO2 is the source
      authors' model output are not in that column and cannot be selected.
    * ``"idaes"`` (0.4-0.6): ``validation/data/idaes_mea_vle.json``, produced by
      ``validation/reference/extract_idaes_vle.py`` -- a MODEL surface.

    Both files are committed, so the fit is reproducible offline. Raises if a
    file is missing rather than silently falling back to the other.
    """
    cal = chemistry()["calibration"]
    if source is None:
        source = "measured" if cal["_target"] == "MEASURED_VLE" else "idaes"
    if source not in CALIBRATION_TARGETS:
        raise ValueError(f"calibration target {source!r}; use one of {CALIBRATION_TARGETS}")
    base = Path(__file__).resolve().parents[3] / "validation" / "data"
    if source == "idaes":
        path = base / "idaes_mea_vle.json"
        if not path.exists():
            raise FileNotFoundError(
                f"calibration target not found at {path}; regenerate it with "
                f"validation/reference/extract_idaes_vle.py (needs IDAES)"
            )
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)["points"]

    import csv

    path = base / "measured_mea_vle.csv"
    if not path.exists():
        raise FileNotFoundError(f"calibration target not found at {path}")
    sel = cal["_target_selection"]
    out = []
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["measured"] != "p_co2" or r["source_id"] not in sel["sources"]:
                continue
            w, a = float(r["w_mea"]), float(r["loading"])
            if not (sel["w_mea"][0] - 1e-9 <= w <= sel["w_mea"][1] + 1e-9
                    and sel["loading"][0] <= a <= sel["loading"][1]):
                continue
            out.append({"T_K": float(r["T_C"]) + 273.15, "w_mea": w, "loading": a,
                        "p_co2_Pa": 1e3 * float(r["p_co2_kPa"]),
                        "source": r["source_id"]})
    return out


def _offsets_from_params(p: np.ndarray, T: float, t_ref: float) -> tuple[float, float]:
    u = 1000.0 / T - 1000.0 / t_ref
    return (p[0] + p[1] * u, p[2] + p[3] * u)


def fit_offsets(
    points: list[dict] | None = None,
    t_ref: float | None = None,
) -> dict:
    """Refit the four calibration parameters against the target VLE surface.

    Exposed as a function rather than run at import, so that the stored numbers
    are reviewable, version-controlled constants rather than something that
    changes silently when a dependency updates. ``tests/test_speciation.py``
    calls this and asserts the stored values still reproduce the fit.

    Each point is a dict with ``T_K``, ``w_mea``, ``loading`` and ``p_co2_Pa``.
    Residuals are differences of logarithms, so every point carries equal
    RELATIVE weight -- without that the fit would be dominated by the
    stripper-side points, which are four orders of magnitude larger.
    """
    cal = chemistry()["calibration"]
    points = points if points is not None else calibration_target()
    t_ref = t_ref if t_ref is not None else float(cal["reference_T_K"])

    def obj(p: np.ndarray) -> np.ndarray:
        out = np.empty(len(points))
        for i, row in enumerate(points):
            T = float(row["T_K"])
            try:
                s = speciate(
                    T,
                    float(row["w_mea"]),
                    float(row["loading"]),
                    offsets=_offsets_from_params(p, T, t_ref),
                    strict=False,
                )
                out[i] = math.log(henry_co2_water(T) * s.x["CO2"]) - math.log(
                    float(row["p_co2_Pa"])
                )
            except Exception:  # noqa: BLE001 -- a failed solve is a bad fit
                out[i] = 10.0
        return out

    fit = least_squares(
        obj, np.zeros(4), method="trf", xtol=1e-10, ftol=1e-10, diff_step=1e-4
    )
    r = obj(fit.x)
    return {
        "d_ln_K_carbamate_reversion": {"a": float(fit.x[0]), "b": float(fit.x[1])},
        "d_ln_K_mea_protonation": {"a": float(fit.x[2]), "b": float(fit.x[3])},
        "reference_T_K": t_ref,
        "n_points": len(points),
        "rms_ln_residual": float(np.sqrt(np.mean(r ** 2))),
        "max_rel_error": float(np.max(np.abs(np.exp(r) - 1.0))),
    }


def calibration_residuals(points: list[dict] | None = None) -> dict:
    """Relative error of the STORED calibration against the target, by region.

    Reported rather than asserted, because the useful question is not whether
    the fit is good on average but whether it is good where the column
    operates. The lean-and-cold corner sets the achievable capture rate; the
    hot-and-rich corner sets the reboiler duty.
    """
    points = points if points is not None else calibration_target()
    regions = {
        "absorber (loading 0.10-0.25, 313-343 K)":
            lambda r: r["loading"] <= 0.25 and r["T_K"] <= 343.15,
        "absorber rich (loading 0.30-0.50, 313-343 K)":
            lambda r: r["loading"] >= 0.30 and r["T_K"] <= 343.15,
        "stripper (T > 343 K)": lambda r: r["T_K"] > 343.15,
    }
    out: dict = {"n_points": len(points)}
    allr = []
    for name, sel in regions.items():
        res = []
        for row in points:
            if not sel(row):
                continue
            p = p_co2_equilibrium(
                float(row["loading"]), float(row["T_K"]),
                float(row["w_mea"]), strict=False,
            )
            res.append(math.log(p) - math.log(float(row["p_co2_Pa"])))
        allr.extend(res)
        a = np.array(res)
        out[name] = {
            "n": len(res),
            "rms_rel_error": float(np.sqrt(np.mean((np.exp(a) - 1.0) ** 2))),
            "max_rel_error": float(np.max(np.abs(np.exp(a) - 1.0))),
            "mean_ln_residual": float(np.mean(a)),
        }
    a = np.array(allr)
    out["overall"] = {
        "rms_ln_residual": float(np.sqrt(np.mean(a ** 2))),
        "max_rel_error": float(np.max(np.abs(np.exp(a) - 1.0))),
    }
    return out


def model_info() -> dict:
    """Summary printed in run headers, so the active VLE is never in doubt."""
    cal = chemistry()["calibration"]
    d_carb, d_prot = calibration(float(cal["reference_T_K"]))
    return {
        "model": "speciation (pseudo-equilibrium, ideal activities)",
        "equilibrium_source": "Austgen (1989) via Freguia (2002)",
        "calibration_form": "d_ln_K(T) = a + b (1000/T - 1000/T_ref)",
        "reference_T_K": cal["reference_T_K"],
        "d_ln_K_carbamate_reversion": cal["d_ln_K_carbamate_reversion"],
        "d_ln_K_mea_protonation": cal["d_ln_K_mea_protonation"],
        "d_ln_K_at_reference_T": {"carbamate": d_carb, "protonation": d_prot},
        "calibration_target": cal["_target"],
        "calibration_target_is_experimental": cal["_target"] == "MEASURED_VLE",
        "fit_domain": cal["_fit_domain"],
        "fit_quality": cal["_fit_quality"],
    }
