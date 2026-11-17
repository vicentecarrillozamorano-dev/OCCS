"""The whole chain: engine -> economizer -> quench -> blower -> capture -> ...

Assembling the chain is what makes the model answer the question a shipowner
or a class society actually asks. Each stage is a separate, independently
testable module; this file only wires them together and closes the books.

Order of operations, with the equation references from the modules:
  1. fuel.engine_exhaust                      E1-E4
  2. conditioning.quench                      E21-E23
  3. CaptureUnit.solve (+ loop.solve_loop)    E10-E20, E30-E38, E70-E76
  4. conditioning.blower_power                E24, on the QUENCHED gas
  5. storage.size_storage                     E50-E54
  6. energy.account                           E40-E46, with the waste heat the
                                              exhaust can give (E46); the
                                              economizer duty actually used
                                              is then taken out of the gas
                                              before the quench, which
                                              lowers the quench duty.

Release 0.5 corrections recorded here:
  * the blower was sized on the 340 degC raw exhaust (31 m3/s on the
    reference case) instead of the quenched gas it actually moves (17 m3/s),
    nearly doubling its power;
  * the net-CO2 baseline defaulted to the STATUTORY CO2 (C_F x fuel) while the
    captured CO2 is physical exhaust CO2, so captured/baseline was not the
    capture fraction. The default baseline is now the physical exhaust CO2;
  * the loop's lean-cooler duty (E76) is booked as cooling, replacing the
    absorber "cooling duty" that corresponded to no equipment.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from . import conditioning, energy, loop, storage
from .capture.base import CaptureResult, CaptureUnit
from .capture.absorber_ntu import ScreeningAbsorber
from .capture.membrane_cascade import ScreeningMembraneCascade
from .capture.membrane_ws import ScreeningMembrane
from .case import Case
from .fuel import EngineOperatingPoint, engine_exhaust, measured_operating_point


@dataclass
class ChainResult:
    technology: str
    engine: EngineOperatingPoint
    quench: conditioning.QuenchResult
    blower_power: float
    capture: CaptureResult
    storage: storage.StorageResult
    energy: energy.EnergyResult
    dP_total: float
    dP_allowable: float
    loop: loop.LoopResult | None = None
    loop_iterations: int = 0
    warnings: list[str] = field(default_factory=list)
    provisional: list[str] = field(default_factory=list)
    storage_conditions: tuple[float, float] | None = None
    auxiliaries: object = None          # auxiliaries.AuxiliaryPower [0.6]

    @property
    def dP_feasible(self) -> bool:
        return self.dP_total <= self.dP_allowable


def _run_one(case: Case, unit: CaptureUnit, label: str) -> ChainResult:
    e = case.engine

    # 1. engine and raw exhaust -- from the single operating point if the case
    # gives one, otherwise from the engine map at the design load [0.5]
    if e is not None and e.exhaust is not None:                  # [0.6]
        op = measured_operating_point(
            e.fuel, e.shaft_power, e.exhaust, sfoc=e.sfoc, ambient=e.ambient)
    elif e is not None:
        op = engine_exhaust(
            e.fuel, e.shaft_power, e.sfoc,
            lam=e.lam, m_exhaust=e.exhaust_mass_flow,
            T_exhaust=e.T_exhaust, P_exhaust=e.P_exhaust,
            ambient=e.ambient,
        )
    else:
        load = case.off_design.design_load if case.off_design else 0.75
        op = case.engine_map.operating_point(load)
    return run_operating_point(case, unit, label, op)


def _economizer_outlet(exhaust, q_used: float):
    """The exhaust after an economizer has taken ``q_used`` W from it."""
    from scipy.optimize import brentq

    from .energy import exhaust_waste_heat

    if q_used <= 0.0:
        return exhaust
    T = brentq(
        lambda t: exhaust_waste_heat(exhaust, t) - q_used,
        300.0, exhaust.T, xtol=1e-6,
    )
    return replace(exhaust, T=T)


def run_operating_point(
    case: Case, unit: CaptureUnit, label: str, op: EngineOperatingPoint,
    *, baseline: float | None = None,
) -> ChainResult:
    """Everything downstream of the engine, for one exhaust. [0.5]

    Split out of the single-point runner so that the load-profile evaluator
    can drive it with an exhaust from any source -- a combustion calculation
    or a measured analysis.
    """
    e, c = case.engine, case.conditioning
    e_baseline = e.baseline_co2 if e is not None else None

    # 2. quench / direct-contact cooler. Its OUTLET is saturated at T_out
    # whatever the inlet temperature, so the capture side can be solved on
    # it before the economizer duty is known; the quench DUTY is recomputed
    # below once it is.
    q = conditioning.quench(
        op.exhaust, c.T_quench_out, dP=c.dP_quench, strict=False
    )

    # 4. capture (evaluated before the blower so its dP is known)
    #
    # When a stripper is defined and the absorber's reboiler duty is delegated
    # (q_reboiler_specific = None), absorber and loop are solved together: the
    # lean loading the stripper can actually deliver is fed back into the
    # absorber, which changes the solvent circulation, which changes the duty.
    # Release 0.1 could not do this -- lean loading was a free input and the
    # reboiler duty a specified constant, so the two could disagree silently.
    loop_res = None
    iterations = 0
    if (
        case.stripper is not None
        and isinstance(unit, ScreeningAbsorber)
        and unit.spec.q_reboiler_specific is None
    ):
        cap, loop_res, iterations = _solve_absorber_with_loop(
            case, unit, q.gas_out
        )
    else:
        cap = unit.solve(q.gas_out)

    # 3. blower, downstream of the quench, sized on the gas it moves
    dP_total = c.dP_fixed + cap.gas_side_dP
    w_blower = conditioning.blower_power(
        q.gas_out, dP_total, c.blower_efficiency
    )

    # 5. storage and liquefaction
    st = storage.size_storage(
        case.storage, cap.co2_captured, system_dry_mass=cap.dry_mass
    )

    # 6. ship-level books
    if baseline is None:
        baseline = (e_baseline if e_baseline is not None
                    else op.co2_stoichiometric)
    thermal = cap.thermal_duty
    cooling = cap.cooling_duty
    if loop_res is not None:
        thermal = loop_res.reboiler_duty
        cooling += loop_res.condenser_duty + loop_res.lean_cooler_duty

    from .auxiliaries import auxiliary_power
    from .energy import exhaust_waste_heat

    q_exhaust = exhaust_waste_heat(
        op.exhaust, case.utilities.economizer_T_out_min
    )
    solvent_flow = (cap.detail.get("solvent_mass_flow", 0.0)
                    if loop_res is not None else 0.0)
    P_strip = case.stripper.pressure if case.stripper is not None else q.gas_out.P

    def books(quench_duty: float):
        aux = auxiliary_power(
            case.auxiliaries, cooling_duty=cooling + quench_duty,
            solvent_mass_flow=solvent_flow, absorber_height=cap.height,
            P_absorber=q.gas_out.P, P_stripper=P_strip,
        )                                                            # E47-E48
        en = energy.account(
            utilities=case.utilities,
            electrical_duty=(cap.electrical_duty + w_blower
                             + st.liquefaction_power + aux.total),
            thermal_duty=thermal,
            cooling_duty=cooling,
            co2_captured=cap.co2_captured,
            co2_baseline=baseline,
            propulsion_fuel=op.m_fuel,
            propulsion_lhv=op.fuel.lhv,
            waste_heat_available=q_exhaust,
        )
        return aux, en

    aux, en = books(q.cooling_duty)
    # the economizer duty actually used comes out of the gas before the
    # quench, so the quench rejects correspondingly less; the sea-water pumps
    # are then re-sized on the final cooling duty (one pass is enough: the
    # pump power moves the economizer credit by nothing)
    if en.thermal_from_waste_heat > 0.0:
        q = conditioning.quench(
            _economizer_outlet(op.exhaust, en.thermal_from_waste_heat),
            c.T_quench_out, dP=c.dP_quench, strict=False,
        )
        aux, en = books(q.cooling_duty)
    en.cooling_duty = cooling + q.cooling_duty

    res = ChainResult(
        technology=label,
        engine=op,
        quench=q,
        blower_power=w_blower,
        capture=cap,
        storage=st,
        energy=en,
        dP_total=dP_total,
        dP_allowable=c.dP_total_allowable,
        loop=loop_res,
        loop_iterations=iterations,
        warnings=list(cap.warnings) + list(en.warnings) + list(st.warnings)
        + (list(loop_res.warnings) if loop_res else []),
        provisional=list(cap.provisional),
        storage_conditions=(case.storage.storage_T, case.storage.storage_P),
        auxiliaries=aux,
    )
    if not res.dP_feasible:
        res.warnings.insert(
            0,
            f"TOTAL exhaust pressure drop {dP_total:.0f} Pa exceeds the "
            f"allowable {c.dP_total_allowable:.0f} Pa: the engine backpressure "
            f"limit is violated and this design is not installable as sized",
        )
    return res


def _solve_absorber_with_loop(case: Case, unit, exhaust, tol: float = 1e-4):
    """Coupled absorber-plus-loop solve.

    Fixed point on the lean loading: the stripper's achievable lean loading is
    imposed on the absorber, the absorber returns a rich loading and a solvent
    circulation, and those set the stripper duty.

    Honest note on the coupling. In this short-cut loop model the achievable
    lean loading depends only on the reboiler temperature and stripper pressure
    (E70), NOT on the absorber, so the fixed point converges in a single
    iteration and ``loop_iterations`` will normally read 1. The iteration is
    written as a loop anyway because the coupling becomes real as soon as the
    reboiler duty is limited by the steam the ship can actually raise -- at that
    point lean loading, solvent flow and duty are genuinely simultaneous. That
    constraint is still reported as an infeasibility by
    :func:`occs.energy.account` rather than fed back.
    """
    from .capture.absorber_ntu import AbsorberSpec

    spec = unit.spec
    lean_target, _ = loop.achievable_lean_loading(case.stripper)
    lean = lean_target
    cap = None
    loop_res = None

    for it in range(1, 41):
        trial = replace(spec, lean_loading=lean)
        cap = ScreeningAbsorber(trial).solve(exhaust)
        d = cap.detail
        loop_res = loop.solve_loop(
            case.stripper,
            solvent_mass_flow=d["solvent_mass_flow"],
            n_mea=d["n_mea"],
            rich_loading=d["alpha_rich"],
            T_rich=d["T_liquid_out"],
            lean_loading=None,
        )
        new_lean = loop_res.lean_loading
        if abs(new_lean - lean) < tol:
            lean = new_lean
            break
        lean = 0.5 * (lean + new_lean)
    else:  # pragma: no cover - the damped map converges in a few steps
        raise RuntimeError("absorber-loop coupling failed to converge")

    cap.detail["lean_loading_from_loop"] = lean
    cap.thermal_duty = loop_res.reboiler_duty
    cap.detail["q_reboiler_specific_predicted"] = loop_res.specific_duty
    cap.provisional.append(
        "Reboiler duty and lean loading are PREDICTED by the coupled short-cut "
        "loop model (E70-E76), not specified. The equilibrium model is fitted "
        "over 313-393 K, but to a MODEL target (validation/datasets.md D1), "
        "not to measurement."
    )
    return cap, loop_res, it


def run(case: Case) -> dict[str, ChainResult]:
    """Run every capture technology defined in the case."""
    out: dict[str, ChainResult] = {}
    if case.absorber is not None:
        unit = ScreeningAbsorber(case.absorber)
        out["absorber"] = _run_one(case, unit, unit.kind)
    if case.membrane is not None:
        unit = ScreeningMembrane(case.membrane)
        out["membrane"] = _run_one(case, unit, unit.kind)
    if case.cascade is not None:
        unit = ScreeningMembraneCascade(case.cascade)
        out["cascade"] = _run_one(case, unit, unit.kind)
    return out
