"""Multicomponent multi-stage membrane cascade with interstage drying.

This supersedes the binary single-stage permeator of release 0.1
(:mod:`occs.capture.membrane_ws`) for anything quantitative. That model is kept
as an analytic reference, but it cannot answer the question the project needs
answered, for two reasons that this module fixes.

Why binary was not good enough
------------------------------
**Water.** Marine exhaust leaving a quench is saturated -- about 7 mole per cent
water -- and water is the most permeable species in most polymeric membranes,
typically an order of magnitude faster than CO2, so water competes with CO2 for
the first stage's flux and a binary CO2/N2 treatment describes a different
device. How much water reaches the membrane depends on the feed conditioning:
compressing the saturated quench gas to 3 bar and cooling it back to 40 degC
condenses about two thirds of its water before stage 1 (release 0.5 models
this aftercooler knockout; through 0.4 the stage-1 feed was 3x supersaturated,
and the first-stage permeate came out mostly water).

**One stage cannot reach liquefaction purity.** Once the water is knocked out
between stages, the CO2 that remains is genuinely enriched and later stages
lift it towards liquefaction purity. Interstage water removal is what makes
the cascade work. Condensing to saturation at the cooling-water temperature is
nearly free, because the gas is being recompressed anyway; drying BELOW that
needs a chiller or an adsorption dryer, and release 0.5 charges it (E38).

Model
-----
Each stage is a **cross-flow** module: the retentate side flows along the
membrane while permeate is withdrawn locally without mixing. Cross-flow is the
standard step up from complete mixing and is much closer to a real module; it is
also strictly better than the complete-mixing lower bound of release 0.1.

References
----------
E36  Local permeate composition. With J_i = Q_i (p_h x_i - p_l y_i) and
     y_i = J_i / sum_j J_j, eliminating the flux sum gives

         y_i = Q_i p_h x_i / (theta + Q_i p_l)

     and closure sum_i y_i = 1 yields ONE scalar equation in theta:

         sum_i  Q_i p_h x_i / (theta + Q_i p_l)  =  1

     This form is monotone decreasing in theta with a unique positive root.
     Solving the flux-sum residual instead also admits the trivial root
     theta = 0, which makes bracketing fail as the retentate depletes -- a real
     trap, encountered while building this.
E37  Cross-flow integration along membrane area, for each species:

         d n_i / dA = -J_i

     integrated from 0 to the stage area. Reference: the cross-flow permeator
     treatment of Shindo et al. (1985), generalised to multicomponent.
E38  Water knockout, after compression [0.5]. Each stream entering a stage has
     been compressed to p_h and is cooled back to the cooling-water
     temperature T_cw, which condenses water down to saturation,
         y_sat = p_sat(T_cw) / p_h
     at no cost beyond the cooling water. A specified residual BELOW y_sat
     needs chilling to the dew point T_dp where p_sat(T_dp) = y p_h; that is
     charged as electrical power Q_chill / COP, with
         Q_chill = n cp (T_cw - T_dp) + n_removed,chilled dH_vap(T_dp).
     Below 0 degC a condenser freezes and an adsorption dryer is needed; the
     chiller figure is then only an order-of-magnitude stand-in, and a
     warning says so. Recompression is charged on the WET permeate flow,
     since the knockout follows the compressor.

     Through 0.4 the knockout was placed at the permeate pressure (0.2 bar),
     where residuals of 1 % and 0.1 % mean dew points of -14 and -40 degC,
     with no energy charged, and recompression was charged on the dried flow.
E39  Cascade with retentate recycle: stage n's retentate returns to stage n-1's
     feed, solved as a damped fixed point on the recycle streams at FIXED AREA.
E39b [0.6] The fixed point x = G(x) on the flattened recycle vector is
     accelerated by Anderson mixing of depth m (default 5):
         x_{k+1} = x_k + b f_k - (dX_k + b dF_k) gamma_k,
         gamma_k = argmin || f_k - dF_k gamma ||_2,   f = G(x) - x,
     with plain damped Picard, x_{k+1} = x_k + b f_k, as the fallback and as
     the 0.5 behaviour (recycle_accelerator = "picard"). Flows are clipped at
     zero. The converged answer is the same fixed point; only the path to it
     changes, which a test asserts.

     Note on closure: this is the one balance in the package that does NOT close
     to machine precision. The overall cascade balance
     feed = stage-1 retentate + product + condensate holds only to the recycle
     convergence tolerance, because the reported stage streams come from the
     last sweep while the recycle estimate has moved on by up to that tolerance.
     With the default 1e-9 of the feed molar flow the residual is of order
     1e-6 mol/s on a 640 mol/s feed. Tests assert closure at that level rather
     than pretending it is exact.

Compression uses E34 from :mod:`occs.capture.membrane_ws`.

Permeance data
--------------
Permeances are specified as a CO2 permeance plus selectivity ratios, all case
inputs with representative defaults. They are NOT measured values for a named
product, and the defaults must not be presented as such. Membrane ageing and
CO2-induced plasticisation are still not modelled.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

from ..constants import MW
from ..properties import gas
from ..streams import GasStream
from .base import CaptureResult, CaptureUnit
from .membrane_ws import GPU, compression_work


@dataclass
class PermeanceSet:
    """Permeances, given as a CO2 value plus selectivities relative to CO2.

    Defaults are representative of a CO2-selective polymeric thin-film
    composite. Ranges quoted are what the literature spans; a real study must
    substitute measured values for the membrane it intends to use.
    """

    co2: float = 2000.0 * GPU        # mol/(m2 s Pa); typical 500-3000 GPU
    sel_co2_n2: float = 30.0         # typical 20-50
    sel_co2_o2: float = 10.0         # typical 8-12
    sel_h2o_co2: float = 10.0        # water is FASTER; typical 5-20
    sel_co2_so2: float = 0.5         # SO2 typically 1-3x CO2, so ratio < 1

    def as_dict(self, species: list[str]) -> dict[str, float]:
        table = {
            "CO2": self.co2,
            "N2": self.co2 / self.sel_co2_n2,
            "O2": self.co2 / self.sel_co2_o2,
            "H2O": self.co2 * self.sel_h2o_co2,
            "SO2": self.co2 / self.sel_co2_so2,
        }
        missing = [s for s in species if s not in table]
        if missing:
            raise ValueError(f"no permeance defined for {missing}")
        return {s: table[s] for s in species}


def local_permeate(
    x: np.ndarray, p_h: float, p_l: float, q: np.ndarray
) -> tuple[np.ndarray, np.ndarray, float]:
    """Local permeate composition and fluxes at one point on the membrane. E36.

    Solves  sum_i q_i p_h x_i / (theta + q_i p_l) = 1  for theta > 0.

    A safeguarded Newton iteration rather than bisection, because this is the
    innermost loop: it is evaluated at every step of every module integration,
    of every stage, of every recycle sweep. The closure function is smooth,
    strictly decreasing and has an analytic derivative

        g'(theta) = -sum_i q_i p_h x_i / (theta + q_i p_l)**2

    so Newton converges in a handful of steps where bisection needs forty.
    Replacing bisection here made the cascade roughly an order of magnitude
    faster, which is what makes a recycle sweep affordable at all.

    Returns ``(y, J, theta)``.
    """
    x = np.asarray(x, dtype=float)
    q = np.asarray(q, dtype=float)
    if np.any(x < 0.0):
        raise ValueError("negative retentate composition")

    a = q * p_h * x          # numerators
    b = q * p_l              # shifts

    def g(theta: float) -> float:
        return float(np.sum(a / (theta + b)) - 1.0)

    def dg(theta: float) -> float:
        return float(-np.sum(a / (theta + b) ** 2))

    # A bracket. g is decreasing; at theta -> 0+ it tends to p_h/p_l - 1 > 0
    # provided there is any driving force at all.
    lo = 1e-16 * (float(a.sum()) + float(b.max()))
    if g(lo) <= 0.0:
        raise ValueError(
            "no permeation driving force: the pressure ratio is too low for "
            "this retentate composition"
        )
    hi = float(a.sum()) + float(b.max())
    guard = 0
    while g(hi) > 0.0 and guard < 200:
        hi *= 4.0
        guard += 1

    theta = 0.5 * (lo + hi)
    for _ in range(100):
        gv = g(theta)
        if gv > 0.0:
            lo = theta
        else:
            hi = theta
        step = gv / dg(theta)
        nxt = theta - step
        if not (lo < nxt < hi):          # Newton left the bracket: bisect
            nxt = 0.5 * (lo + hi)
        if abs(nxt - theta) <= 1e-13 * max(abs(nxt), 1e-300):
            theta = nxt
            break
        theta = nxt

    y = a / (theta + b)
    y = y / y.sum()
    j = q * (p_h * x - p_l * y)
    return y, j, theta


@dataclass
class StageResult:
    area: float
    stage_cut: float
    retentate: GasStream
    permeate: GasStream
    feed_pressure: float
    permeate_pressure: float
    water_condensed: float = 0.0     # mol/s removed after this stage (E38)
    permeate_raw: dict[str, float] = field(default_factory=dict)  # before drying
    permeate_raw_n: float = 0.0      # mol/s, before drying (what is compressed)
    chill_power: float = 0.0         # W electrical, drying below saturation
    chill_heat: float = 0.0          # W removed by the chiller
    dew_point: float = float("nan")  # K, dew point dried to
    compressor_power: float = 0.0    # W
    vacuum_power: float = 0.0        # W
    cooling_duty: float = 0.0        # W


def crossflow_stage(
    feed: GasStream,
    species: list[str],
    q: np.ndarray,
    p_h: float,
    p_l: float,
    area: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Integrate one cross-flow module. E37. Returns (retentate_n_i, permeate_n_i)."""
    n0 = np.array([feed.n * feed.y.get(s, 0.0) for s in species], dtype=float)

    def rhs(_a: float, v: np.ndarray) -> np.ndarray:
        n_i = np.maximum(v, 1e-300)
        _, j, _ = local_permeate(n_i / n_i.sum(), p_h, p_l, q)
        return -j

    sol = solve_ivp(
        rhs, (0.0, area), n0, method="LSODA", rtol=1e-7, atol=1e-14
    )
    if not sol.success:      # pragma: no cover - LSODA is robust here
        raise RuntimeError(f"cross-flow integration failed: {sol.message}")
    ret = np.maximum(sol.y[:, -1], 0.0)
    return ret, n0 - ret


def _stream(n_i: np.ndarray, species: list[str], T: float, P: float) -> GasStream:
    total = float(n_i.sum())
    if total <= 0.0:
        raise ValueError("empty stream")
    y = {s: float(v) / total for s, v in zip(species, n_i)}
    tot = sum(y.values())
    return GasStream(n=total, y={s: v / tot for s, v in y.items()}, T=T, P=P)


def knock_out_water(
    n_i: np.ndarray, species: list[str], residual_y_h2o: float
) -> tuple[np.ndarray, float]:
    """Condense water down to a residual mole fraction. E38.

    Returns ``(n_i after drying, mol/s condensed)``.
    """
    if "H2O" not in species:
        return n_i, 0.0
    i = species.index("H2O")
    n_dry = float(n_i.sum() - n_i[i])
    target = residual_y_h2o / (1.0 - residual_y_h2o) * n_dry
    removed = max(float(n_i[i]) - target, 0.0)
    out = n_i.copy()
    out[i] -= removed
    return out, removed


@dataclass
class DryingResult:
    n_out: np.ndarray
    removed: float          # mol/s, total condensate
    removed_chilled: float  # mol/s, of which below T_cw
    q_chill: float          # W, heat the chiller removes
    T_dew: float            # K, dew point of the dried stream


def dry_after_compression(
    n_i: np.ndarray, species: list[str], residual_y_h2o: float,
    T_cw: float, p_h: float,
) -> DryingResult:
    """E38: condense at T_cw to saturation, chill further only if asked."""
    if "H2O" not in species:
        return DryingResult(n_i, 0.0, 0.0, 0.0, float("nan"))
    i = species.index("H2O")
    y_sat = gas.saturation_mole_fraction(T_cw, p_h, strict=False)
    after_cw, removed_cw = knock_out_water(n_i, species, y_sat)
    target = min(residual_y_h2o, y_sat)
    out, removed_ch = knock_out_water(after_cw, species, target)
    q_chill, T_dew = 0.0, T_cw
    if removed_ch > 0.0:
        p_w = target * p_h
        T_dew = brentq(lambda t: gas.psat_h2o(t, strict=False) - p_w,
                       180.0, T_cw)
        y = out / out.sum()
        cp = gas.cp_mol_mix(dict(zip(species, y)), 0.5 * (T_cw + T_dew),
                            strict=False)
        q_chill = float(out.sum()) * cp * (T_cw - T_dew) + removed_ch * (
            _dhvap(max(T_dew, 273.16))
        )
    return DryingResult(out, removed_cw + removed_ch, removed_ch, q_chill,
                        T_dew)


def _dhvap(T: float) -> float:
    from ..conditioning import dhvap_h2o

    return dhvap_h2o(T)


@dataclass
class CascadeSpec:
    """A multi-stage cascade specification, all SI."""

    stage_cuts: tuple[float, ...] = (0.12, 0.20, 0.30)
    permeance: PermeanceSet = None
    feed_pressure: float = 3.0e5
    permeate_pressure: float = 0.2e5
    interstage_residual_h2o: tuple[float, ...] = (0.01, 0.001)
    recycle_retentate: bool = True
    compressor_efficiency: float = 0.75
    vacuum_efficiency: float = 0.70
    gamma_feed: float = 1.38
    gamma_permeate: float = 1.28
    deliver_product_at: float = 1.013e5
    purity_required: float = 0.95
    target_recovery: float | None = 0.60
    packing_density: float = 500.0
    module_mass_per_area: float = 0.9
    module_height: float = 2.5
    max_recycle_iterations: int = 600
    recycle_damping: float = 1.0
    recycle_tolerance: float = 1e-9   # relative to total feed molar flow
    recycle_accelerator: str = "anderson"   # E39b [0.6]; "picard" = 0.5 behaviour
    anderson_depth: int = 5
    chiller_cop: float = 3.0          # E38, drying below cooling-water saturation

    def __post_init__(self) -> None:
        if self.permeance is None:
            self.permeance = PermeanceSet()
        if not self.stage_cuts:
            raise ValueError("a cascade needs at least one stage")
        if any(not 0.0 < c < 1.0 for c in self.stage_cuts):
            raise ValueError("every stage cut must lie in (0, 1)")
        if self.permeate_pressure >= self.feed_pressure:
            raise ValueError("permeate pressure must be below the feed pressure")

    @property
    def n_stages(self) -> int:
        return len(self.stage_cuts)


class ScreeningMembraneCascade(CaptureUnit):
    """Multicomponent cross-flow cascade with interstage water knockout."""

    kind = "gas-separation membrane cascade (multicomponent cross-flow)"

    def __init__(self, spec: CascadeSpec | None = None):
        self.spec = spec or CascadeSpec()

    # --- one stage, sized to a stage cut -----------------------------------
    def _stage(
        self, feed: GasStream, species: list[str], q: np.ndarray, cut: float
    ) -> tuple[np.ndarray, np.ndarray, float]:
        s = self.spec
        p_h, p_l = s.feed_pressure, s.permeate_pressure

        def cut_error(area: float) -> float:
            _, perm = crossflow_stage(feed, species, q, p_h, p_l, area)
            return float(perm.sum()) / feed.n - cut

        lo, hi = 1e-3, 1.0
        guard = 0
        while cut_error(hi) < 0.0 and guard < 60:
            hi *= 4.0
            guard += 1
        if cut_error(hi) < 0.0:      # pragma: no cover
            raise ValueError(
                f"stage cut {cut} unreachable even at {hi:.3g} m2 of membrane"
            )
        area = float(brentq(cut_error, lo, hi, rtol=1e-8, maxiter=100))
        ret, perm = crossflow_stage(feed, species, q, p_h, p_l, area)
        return ret, perm, area

    # --- the cascade -------------------------------------------------------
    def _run_cascade(
        self, exhaust: GasStream, species: list[str], q: np.ndarray,
        cuts: tuple[float, ...] | None = None,
    ) -> tuple[list[StageResult], np.ndarray, int, float]:
        """Size the stages, then converge the recycle at FIXED AREA. E39.

        Two passes, and the order matters. The first sizes each stage's area
        from its specified stage cut with no recycle. The second holds those
        areas fixed and iterates the recycle, so the stage cuts become outputs.

        Sizing and recycling cannot be done together. Holding the stage CUT
        fixed while recycling makes the loop non-contracting: recycled retentate
        enlarges stage 1's feed, a fixed cut enlarges its permeate in
        proportion, which enlarges the next stage's feed and hence the
        retentate coming back. Fixed area is also what a real cascade has.
        """
        s = self.spec
        cuts = tuple(s.stage_cuts if cuts is None else cuts)
        T = exhaust.T
        n_raw = np.array(
            [exhaust.n * exhaust.y.get(sp, 0.0) for sp in species], dtype=float
        )
        # E38 applied to the FEED: the compressed exhaust is cooled back to T
        # and condenses down to saturation at p_h (the aftercooler knockout)
        n_feed, feed_condensate = knock_out_water(
            n_raw, species,
            gas.saturation_mole_fraction(T, s.feed_pressure, strict=False),
        )

        def residual_h2o(k: int) -> float:
            return (
                s.interstage_residual_h2o[k]
                if k < len(s.interstage_residual_h2o)
                else s.interstage_residual_h2o[-1]
            )

        # --- pass 1: size the areas from the specified cuts, no recycle -----
        areas: list[float] = []
        current = n_feed.copy()
        for k, cut in enumerate(cuts):
            feed_stream = _stream(current, species, T, s.feed_pressure)
            _, perm, area = self._stage(feed_stream, species, q, cut)
            areas.append(area)
            if k + 1 < s.n_stages:
                current = dry_after_compression(
                    perm, species, residual_h2o(k), T, s.feed_pressure
                ).n_out
            else:
                current = perm

        # --- pass 2: fixed areas, converge the recycle ----------------------
        n_st = s.n_stages
        n_sp = len(species)

        def sweep(recycle: list[np.ndarray]):
            """One pass through the cascade for a given recycle estimate."""
            stages: list[StageResult] = []
            new_recycle = [np.zeros_like(n_feed) for _ in range(n_st)]
            current = n_feed + recycle[0]
            for k in range(n_st):
                feed_stream = _stream(current, species, T, s.feed_pressure)
                ret, perm = crossflow_stage(
                    feed_stream, species, q,
                    s.feed_pressure, s.permeate_pressure, areas[k],
                )
                dried, removed = perm, 0.0
                q_ch, t_dew = 0.0, float("nan")
                if k + 1 < n_st:
                    dr = dry_after_compression(
                        perm, species, residual_h2o(k), T, s.feed_pressure
                    )
                    dried, removed = dr.n_out, dr.removed
                    q_ch, t_dew = dr.q_chill, dr.T_dew
                raw_total = float(perm.sum())
                stages.append(StageResult(
                    area=areas[k],
                    stage_cut=raw_total / feed_stream.n,
                    retentate=_stream(ret, species, T, s.feed_pressure),
                    permeate=_stream(dried, species, T, s.permeate_pressure),
                    feed_pressure=s.feed_pressure,
                    permeate_pressure=s.permeate_pressure,
                    water_condensed=removed,
                    permeate_raw={
                        sp: float(v) / raw_total
                        for sp, v in zip(species, perm)
                    },
                    permeate_raw_n=raw_total,
                    chill_heat=q_ch,
                    chill_power=q_ch / s.chiller_cop,
                    dew_point=t_dew,
                ))
                if s.recycle_retentate and k > 0:
                    new_recycle[k - 1] = ret.copy()
                current = dried
                if k + 1 < n_st:
                    current = current + recycle[k + 1]
            return stages, current, new_recycle

        def flat(rs):
            return np.concatenate(rs)

        def unflat(v):
            v = np.maximum(v, 0.0)          # molar flows cannot go negative
            return [v[i * n_sp:(i + 1) * n_sp].copy() for i in range(n_st)]

        scale = max(float(n_feed.sum()), 1e-30)
        recycle = [np.zeros_like(n_feed) for _ in range(n_st)]
        x = flat(recycle)
        # E39b [0.6]: Anderson acceleration of the recycle fixed point (the
        # tear-stream method of flowsheet simulators), with a plain damped
        # Picard step as fallback. Through 0.5 only Picard was available, and
        # at higher selectivities its contraction rate approached 1: 600
        # iterations did not converge at CO2/N2 selectivity 100.
        hist_x: list[np.ndarray] = []
        hist_f: list[np.ndarray] = []
        stages: list[StageResult] = []
        product = n_feed
        delta = float("inf")
        iterations = 0
        for iterations in range(1, s.max_recycle_iterations + 1):
            stages, product, new_recycle = sweep(unflat(x))
            gx = flat(new_recycle)
            f = gx - x
            delta = float(np.max(np.abs(f))) / scale
            if delta < s.recycle_tolerance:
                break
            if s.recycle_accelerator == "anderson" and s.anderson_depth > 0:
                hist_x.append(x.copy())
                hist_f.append(f.copy())
                if len(hist_x) > s.anderson_depth + 1:
                    hist_x.pop(0)
                    hist_f.pop(0)
                if len(hist_f) >= 2:
                    dF = np.array([hist_f[i + 1] - hist_f[i]
                                   for i in range(len(hist_f) - 1)]).T
                    dX = np.array([hist_x[i + 1] - hist_x[i]
                                   for i in range(len(hist_x) - 1)]).T
                    gamma, *_ = np.linalg.lstsq(dF, f, rcond=None)
                    x_new = x + s.recycle_damping * f - (
                        dX + s.recycle_damping * dF) @ gamma
                    if np.all(np.isfinite(x_new)):
                        x = np.maximum(x_new, 0.0)
                        continue
                    hist_x.clear()
                    hist_f.clear()
            x = x + s.recycle_damping * f
        else:   # pragma: no cover
            raise RuntimeError(
                f"cascade recycle did not converge after "
                f"{s.max_recycle_iterations} iterations; the last change was "
                f"{delta:.2e} of the feed molar flow, i.e. "
                f"{delta * float(n_feed.sum()):.3e} mol/s. Raise "
                f"recycle_tolerance if that is small enough for the purpose, "
                f"or reduce the stage cuts."
            )

        return stages, product, iterations, feed_condensate

    def solve(self, exhaust: GasStream) -> CaptureResult:
        s = self.spec
        species = [k for k, v in exhaust.y.items() if v > 0.0]
        if "CO2" not in species:
            raise ValueError("exhaust contains no CO2")
        q = np.array(
            [s.permeance.as_dict(species)[sp] for sp in species], dtype=float
        )
        i_co2 = species.index("CO2")
        n_co2_in = exhaust.species_molar_flow("CO2")

        # optionally tune the FIRST stage cut to hit an overall recovery
        # target. Works on a local copy of the cuts: through 0.4 this wrote
        # into self.spec, so a second solve started from the first one's
        # answer, and an unreachable target was dropped without a word.
        cuts = list(s.stage_cuts)
        recovery_note = None
        if s.target_recovery is not None:
            def recovery(first_cut: float) -> float:
                _, product, _, _ = self._run_cascade(
                    exhaust, species, q, tuple([first_cut] + cuts[1:]))
                return float(product[i_co2]) / n_co2_in

            lo, hi = 0.02, 0.85
            r_lo, r_hi = recovery(lo), recovery(hi)
            if r_lo <= s.target_recovery <= r_hi:
                cuts[0] = float(brentq(
                    lambda c: recovery(c) - s.target_recovery, lo, hi,
                    rtol=1e-6, maxiter=60))
            elif s.target_recovery > r_hi:
                cuts[0] = hi
                recovery_note = (
                    f"target recovery {100 * s.target_recovery:.1f} % is not "
                    f"reachable by adjusting the first stage cut (maximum "
                    f"{100 * r_hi:.1f} % at a cut of {hi}); the result is at "
                    f"that maximum"
                )
            else:
                cuts[0] = lo
                recovery_note = (
                    f"target recovery {100 * s.target_recovery:.1f} % is below "
                    f"the {100 * r_lo:.1f} % reached at the smallest first "
                    f"stage cut ({lo}); the result is at that minimum"
                )

        stages, product, iterations, feed_condensate = self._run_cascade(
            exhaust, species, q, tuple(cuts))

        n_product = float(product.sum())
        y_product = {sp: float(v) / n_product for sp, v in zip(species, product)}
        purity = y_product["CO2"]
        y_h2o = y_product.get("H2O", 0.0)
        purity_dry = purity / (1.0 - y_h2o) if y_h2o < 1.0 else purity
        m_co2 = float(product[i_co2]) * MW["CO2"]

        # --- compression duties ------------------------------------------
        w_feed = compression_work(
            exhaust.n, exhaust.T, exhaust.P, s.feed_pressure,
            s.gamma_feed, s.compressor_efficiency,
        )
        w_inter = 0.0
        w_vac = 0.0
        for st in stages[:-1]:
            # each interstage permeate is recompressed from p_l to p_h WET:
            # the knockout follows the compressor (E38)
            w_inter += compression_work(
                st.permeate_raw_n, exhaust.T, s.permeate_pressure,
                s.feed_pressure, s.gamma_permeate, s.compressor_efficiency,
            )
        w_chill = sum(st.chill_power for st in stages)
        q_chill = sum(st.chill_heat for st in stages)
        w_vac = compression_work(
            stages[-1].permeate.n, exhaust.T, s.permeate_pressure,
            s.deliver_product_at, s.gamma_permeate, s.vacuum_efficiency,
        )
        w_total = w_feed + w_inter + w_vac + w_chill

        area_total = sum(st.area for st in stages)
        water_removed = sum(st.water_condensed for st in stages)
        from ..conditioning import dhvap_h2o
        condensate_heat = (water_removed + feed_condensate) * dhvap_h2o(
            exhaust.T)
        module_volume = area_total / s.packing_density

        residue = stages[0].retentate
        res = CaptureResult(
            treated_gas=residue,
            co2_captured=m_co2,
            co2_product_purity=purity,
            co2_product_pressure=s.deliver_product_at,
            electrical_duty=w_total,
            thermal_duty=0.0,
            # compression heat, condensation heat, and the chiller's
            # rejected heat (its duty plus its own power)
            cooling_duty=(w_feed + w_inter + w_vac) + condensate_heat
            + q_chill + w_chill,
            gas_side_dP=0.0,
            footprint=module_volume / max(s.module_height, 1e-6),
            height=s.module_height,
            dry_mass=area_total * s.module_mass_per_area,
            detail={
                "co2_in_mass": n_co2_in * MW["CO2"],
                "n_stages": s.n_stages,
                # the CONVERGED cuts, after recycle; the design cuts that
                # sized the areas are reported separately
                "stage_cuts": tuple(st.stage_cut for st in stages),
                "stage_cuts_design": tuple(cuts),
                "feed_condensate": feed_condensate,
                "w_chillers": w_chill,
                "interstage_dew_points": tuple(st.dew_point for st in stages[:-1]),
                "stage_areas": tuple(st.area for st in stages),
                "membrane_area": area_total,
                "specific_area": area_total / max(m_co2, 1e-30),
                "recovery": float(product[i_co2]) / n_co2_in,
                "product_composition": y_product,
                "purity_wet": purity,
                "purity_dry": purity_dry,
                "water_condensed_interstage": water_removed,
                # BEFORE interstage drying -- this is where the "stage 1 is a
                # dehydrator" result is visible; the dried composition hides it
                "stage1_permeate_composition": dict(stages[0].permeate_raw),
                "stage1_permeate_dried": dict(stages[0].permeate.y),
                "w_feed_compressor": w_feed,
                "w_interstage_compressors": w_inter,
                "w_vacuum_pump": w_vac,
                "specific_energy_J_per_kg": w_total / max(m_co2, 1e-30),
                "specific_energy_kWh_per_t": (
                    w_total / max(m_co2, 1e-30) / 3.6e6 * 1000.0
                ),
                "recycle_iterations": iterations,
                "module_volume": module_volume,
            },
            provisional=[
                "Cross-flow, isothermal, constant permeance. Membrane ageing "
                "and CO2-induced plasticisation are not modelled.",
                "Permeances are a CO2 value plus selectivity ratios, supplied "
                "per case. The defaults are representative of a CO2-selective "
                "polymeric film, NOT measured values for a named product.",
                "Retentate-side pressure drop along the module is neglected.",
                "Water knockout (E38) follows each compressor; drying below "
                "cooling-water saturation is charged as a chiller at a fixed "
                "COP, which below 0 degC stands in for an adsorption dryer.",
            ],
        )
        if recovery_note:
            res.warn(recovery_note)
        cold = [t for t in res.detail["interstage_dew_points"]
                if t == t and t < 273.15]
        if cold:
            res.warn(
                f"interstage drying to the specified residual needs dew points "
                f"down to {min(cold) - 273.15:.0f} degC: below freezing a "
                f"condenser ices up and an adsorption dryer is needed; the "
                f"chiller duty charged is only a stand-in for it"
            )

        if purity < s.purity_required:
            res.warn(
                f"product purity {100 * purity:.1f} % CO2 "
                f"({100 * purity_dry:.1f} % dry) is still below the "
                f"{100 * s.purity_required:.0f} % needed for liquefaction. Add "
                f"a stage, raise the pressure ratio, or use a more selective "
                f"membrane."
            )
        first = stages[0].permeate_raw.get("H2O", 0.0)
        if first > 0.3:
            res.warn(
                f"the first stage permeate is {100 * first:.0f} mole per cent "
                f"water: stage 1 is acting mainly as a dehydrator, which is why "
                f"interstage water knockout (E38) is what makes the cascade "
                f"work at all"
            )
        return res
