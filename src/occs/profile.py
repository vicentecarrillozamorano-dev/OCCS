"""Load-profile evaluation: design at one engine load, operate at all of them.

Why this exists
---------------
Every result before release 0.5 was a single operating point, and the reference
case put it at 75 % load. That is the convention of most published on-board
capture studies and it is the wrong question for the vessels this project is
for. Small craft with engines below about 750 kW spend much of their time at low
load -- manoeuvring, idling, loitering -- and Oh et al. (2024) showed for a
container ship that a capture plant designed at a high load captures far less
over a real voyage than its design-point figure suggests, because at low load
the fixed column cannot turn its solvent flow down far enough.

What it does
------------
The method follows Oh, Kim, Roussanaly, Anantharaman & Lim (2024), "Optimal
capacity design of amine-based onboard CO2 capture systems under variable marine
engine loads", Chem. Eng. J. 483, 149136:

1. **Design (E110).** The absorber is sized at a chosen DESIGN LOAD: the
   screening model (E10-E18, with the loop of E70-E76) fixes the diameter from
   hydraulic capacity or pressure drop and the design solvent circulation; the
   rate-based model (E90-E101) then fixes the packed height that reaches the
   target capture at that circulation.

2. **Off-design operation (E111).** At every other load the column GEOMETRY is
   fixed and only the lean-solvent flow changes, to hold the target capture.
   - Above the design load the exhaust exceeds what the column was sized for;
     the excess is bypassed to the funnel and only the design gas flow is
     treated.
   - The liquid distributor sets a TURNDOWN RATIO, L_max / L_min, with L_max the
     largest solvent flow the profile demands. Oh et al. use 2.5:1, the typical
     2:1-3:1 of a single-stage distributor, because a multi-stage distributor
     does not fit the height available on a ship.
   - Below the turndown limit the required solvent flow is less than the
     distributor can deliver. ``below_turndown = "min_solvent"`` (default)
     runs at L_min and over-captures; ``"shutdown"`` treats those loads as
     outside the operating range, which is how Oh et al. report them.

3. **Cumulative performance (E112).** Each load bin is weighted by the hours
   the vessel spends there. Totals are sums of MASSES, so the profile net
   reduction is  sum(net avoided) / sum(baseline), not an average of
   percentages.

What is new relative to Oh et al.
---------------------------------
Their study used an 18.2 MW two-stroke LNG engine with a fixed exhaust
condition per load from the maker's software. Here the exhaust at each load can
come either from the combustion model (E1-E4, with SFOC, excess-air ratio or
exhaust flow, and temperature per load) or from a measured analysis, and the
waste heat the exhaust can give (E46) is evaluated at every load, since the
exhaust cools and shrinks at low load and the carbon-free share of the reboiler
duty falls with it.

References
----------
E110 Design: D from the screening sizing at the design load; packed height H
     from  capture_rate(H; D, L_design, lean) = target  (rate-based model).
E111 Off-design: at load l with treated gas G_l = min(G_quench,l, G_design),
         capture_rate(L; D, H, G_l) = target   ->  L_req,l
         L_max = max_l L_req,l,   L_min = L_max / turndown,
         L_l = max(L_req,l, L_min)            (min_solvent)
     and the fixed pressure drops of the exhaust train scaled with
     (V_l / V_design)^2.
E112 Profile totals:  M_x = sum_l h_l m_x,l  for x in {baseline, captured,
     parasitic, net};  eta_net,profile = M_net / M_baseline.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from scipy.optimize import brentq

from . import conditioning, energy, loop, storage
from .capture.absorber_ntu import ScreeningAbsorber
from .capture.absorber_rate import (
    LiquidProperties,
    RateAbsorberSpec,
    RateBasedAbsorber,
)
from .fuel import (
    Ambient, EngineOperatingPoint, Fuel, engine_exhaust, measured_operating_point,
)
from .auxiliaries import auxiliary_power
from .packing import LumpedPacking, OndaPacking
from .packing.base import PackingGeometry
from .streams import GasStream


# --------------------------------------------------------------------------
# engine map
# --------------------------------------------------------------------------
@dataclass
class EngineMapPoint:
    """The engine at one load. Give EITHER the combustion inputs OR a measured
    exhaust.

    Combustion mode: ``sfoc`` plus exactly one of ``lam`` or
    ``exhaust_mass_flow``, and ``T_exhaust``.
    Measured mode: ``exhaust`` (a GasStream after the turbocharger); ``sfoc``
    is optional and, if absent, the fuel flow is inferred from the exhaust CO2
    and the fuel's carbon content.
    """

    load: float
    T_exhaust: float | None = None
    sfoc: float | None = None                 # kg/J
    lam: float | None = None
    exhaust_mass_flow: float | None = None    # kg/s
    exhaust: GasStream | None = None

    @property
    def measured(self) -> bool:
        return self.exhaust is not None


@dataclass
class EngineMap:
    """Engine behaviour across load, interpolated linearly between points."""

    mcr: float                               # W, shaft power at load 1.0
    points: list[EngineMapPoint]
    fuel: Fuel
    P_exhaust: float = 101325.0
    ambient: Ambient = field(default_factory=Ambient)
    source: str = ""

    def __post_init__(self) -> None:
        if len(self.points) < 1:
            raise ValueError("an engine map needs at least one point")
        self.points = sorted(self.points, key=lambda p: p.load)
        modes = {p.measured for p in self.points}
        if len(modes) != 1:
            raise ValueError("engine map points must all be measured or all "
                             "be combustion-model points")
        if not self.points[0].measured:
            has_lam = {p.lam is not None for p in self.points}
            if len(has_lam) != 1:
                raise ValueError("engine map points must all give lam, or all "
                                 "give exhaust_mass_flow")

    @property
    def load_range(self) -> tuple[float, float]:
        return self.points[0].load, self.points[-1].load

    def _bracket(self, load: float) -> tuple[EngineMapPoint, EngineMapPoint, float]:
        lo, hi = self.load_range
        if not lo - 1e-9 <= load <= hi + 1e-9:
            raise ValueError(
                f"load {load:.3f} is outside the engine map [{lo}, {hi}]; the "
                f"map is interpolated, never extrapolated"
            )
        pts = self.points
        if len(pts) == 1:
            return pts[0], pts[0], 0.0
        for a, b in zip(pts, pts[1:]):
            if a.load <= load <= b.load:
                f = 0.0 if b.load == a.load else (load - a.load) / (b.load - a.load)
                return a, b, f
        return pts[-1], pts[-1], 0.0      # pragma: no cover

    def operating_point(self, load: float) -> EngineOperatingPoint:
        a, b, f = self._bracket(load)

        def lerp(x, y):
            return x + f * (y - x)

        shaft = load * self.mcr
        if a.measured:
            ea, eb = a.exhaust, b.exhaust
            species = sorted(set(ea.y) | set(eb.y))
            n = lerp(ea.n, eb.n)
            # interpolate species MOLAR FLOWS, which keeps the mixture exact
            flows = {s: lerp(ea.n * ea.y.get(s, 0.0), eb.n * eb.y.get(s, 0.0))
                     for s in species}
            tot = sum(flows.values())
            ex = GasStream(n=n, y={s: v / tot for s, v in flows.items()},
                           T=lerp(ea.T, eb.T), P=lerp(ea.P, eb.P))
            sfoc = (lerp(a.sfoc, b.sfoc)
                    if a.sfoc is not None and b.sfoc is not None else None)
            return measured_operating_point(
                self.fuel, shaft, ex, sfoc=sfoc, ambient=self.ambient)
        sfoc = lerp(a.sfoc, b.sfoc)
        T = lerp(a.T_exhaust, b.T_exhaust)
        if a.lam is not None:
            return engine_exhaust(
                self.fuel, shaft, sfoc, lam=lerp(a.lam, b.lam), T_exhaust=T,
                P_exhaust=self.P_exhaust, ambient=self.ambient,
            )
        return engine_exhaust(
            self.fuel, shaft, sfoc,
            m_exhaust=lerp(a.exhaust_mass_flow, b.exhaust_mass_flow),
            T_exhaust=T, P_exhaust=self.P_exhaust, ambient=self.ambient,
        )


# --------------------------------------------------------------------------
# profile and off-design specification
# --------------------------------------------------------------------------
@dataclass
class ProfileBin:
    load: float
    hours: float


@dataclass
class OperatingProfile:
    bins: list[ProfileBin]
    source: str = ""

    def __post_init__(self) -> None:
        if not self.bins:
            raise ValueError("an operating profile needs at least one bin")
        if any(b.hours < 0.0 for b in self.bins):
            raise ValueError("profile hours must be non-negative")
        if sum(b.hours for b in self.bins) <= 0.0:
            raise ValueError("profile has no hours")

    @property
    def total_hours(self) -> float:
        return sum(b.hours for b in self.bins)

    @property
    def mean_load(self) -> float:
        return sum(b.load * b.hours for b in self.bins) / self.total_hours


@dataclass
class OffDesignSpec:
    design_load: float = 0.75
    target_capture: float = 0.90
    turndown: float = 2.5
    below_turndown: str = "min_solvent"      # or "shutdown"
    n_cells: int = 16
    rate_packing: str = "onda"               # or "lumped"
    nominal_size: float = 0.025              # m, for Onda
    critical_surface_tension: float = 0.061  # N/m, ceramic
    liquid: LiquidProperties = field(default_factory=LiquidProperties)
    max_height: float = 20.0                 # m
    min_height: float = 0.5                  # m
    # [parche H2, V. Carrillo, dic. 2026] modelo de mejora del absorbedor
    # rate-based; None = el de occs (DeCoursey E95). Ver docs/parche_H2.md.
    enhancement: object = None

    def __post_init__(self) -> None:
        if self.below_turndown not in ("min_solvent", "shutdown"):
            raise ValueError("below_turndown must be 'min_solvent' or 'shutdown'")
        if self.turndown < 1.0:
            raise ValueError("turndown ratio must be at least 1")
        if not 0.0 < self.target_capture < 1.0:
            raise ValueError("target_capture must lie in (0, 1)")


# --------------------------------------------------------------------------
# results
# --------------------------------------------------------------------------
@dataclass
class ColumnDesign:
    design_load: float
    diameter: float
    packed_height: float
    solvent_design: float                 # kg/s at the design load
    lean_loading: float
    gas_design: float                     # mol/s treated at the design load
    volumetric_design: float              # m3/s of quenched gas
    binding_constraint: str
    capture_design: float


@dataclass
class LoadPointResult:
    load: float
    hours: float
    shaft_power: float                    # W
    co2_engine: float                     # kg/s, physical exhaust CO2
    bypass_fraction: float                # of the quenched gas, vented untreated
    mode: str                             # normal | min_solvent | shutdown
    solvent_flow: float                   # kg/s
    capture_of_treated: float
    capture_of_engine: float              # captured / engine CO2
    co2_captured: float                   # kg/s
    reboiler_duty: float                  # W
    specific_duty: float                  # J/kg CO2
    thermal_from_waste_heat: float        # W
    waste_heat_available: float           # W
    electrical_duty: float                # W
    co2_parasitic: float                  # kg/s
    net_avoided: float                    # kg/s
    net_reduction: float                  # -
    rich_loading: float = float("nan")
    bulge_temperature: float = float("nan")
    warnings: list[str] = field(default_factory=list)


@dataclass
class ProfileResult:
    design: ColumnDesign
    points: list[LoadPointResult]
    solvent_max: float
    solvent_min: float
    totals: dict
    storage: storage.StorageResult
    warnings: list[str] = field(default_factory=list)


@dataclass
class ColumnProfile:
    """Axial profiles of a solved rate-based column, as plain lists. [0.6]

    ``z`` is measured upward from the bottom, where the gas enters. Temperatures
    in K, pressures in Pa, fluxes in mol/(m2 s).
    """

    load: float
    capture: float
    z: list[float]
    y_co2: list[float]
    p_co2: list[float]
    p_co2_eq: list[float]
    loading: list[float]
    T_gas: list[float]
    T_liquid: list[float]
    co2_flux: list[float]
    h2o_flux: list[float]
    hatta: list[float]
    enhancement: list[float]
    e_infinity: list[float]
    kg_overall: list[float]
    a_e: list[float]
    regime: list[str]
    detail: dict = field(default_factory=dict)

    @classmethod
    def from_result(cls, res, *, load: float, capture: float) -> "ColumnProfile":
        nodes = res.detail["nodes"]

        def col(k):
            return [float(getattr(n, k)) for n in nodes]

        return cls(
            load=load, capture=capture, z=col("z"), y_co2=col("y_co2"),
            p_co2=col("p_co2"), p_co2_eq=col("p_co2_eq"),
            loading=col("loading"), T_gas=col("T_g"), T_liquid=col("T_l"),
            co2_flux=col("n_co2_flux"), h2o_flux=col("n_h2o_flux"),
            hatta=col("hatta"), enhancement=col("enhancement"),
            e_infinity=col("e_infinity"), kg_overall=col("kg_overall"),
            a_e=col("a_e"), regime=[n.regime for n in nodes],
            detail={k: v for k, v in res.detail.items()
                    if k not in ("nodes", "solution", "property_table")},
        )

    def as_columns(self) -> dict[str, list]:
        keys = ("z", "y_co2", "p_co2", "p_co2_eq", "loading", "T_gas",
                "T_liquid", "co2_flux", "h2o_flux", "hatta", "enhancement",
                "e_infinity", "kg_overall", "a_e")
        return {k: getattr(self, k) for k in keys}


# --------------------------------------------------------------------------
# the evaluator
# --------------------------------------------------------------------------
def _rate_packing(case, spec: OffDesignSpec):
    pk = case.absorber.packing
    if spec.rate_packing == "lumped":
        return LumpedPacking()
    geo = PackingGeometry(
        name=pk.name, area_density=pk.area_density,
        void_fraction=pk.void_fraction, nominal_size=spec.nominal_size,
        critical_surface_tension=spec.critical_surface_tension,
        dp_c1=pk.dp_c1, dp_c2=pk.dp_c2, f_max=pk.f_max,
    )
    return OndaPacking(geo)


def _scale_gas(gas: GasStream, n_new: float) -> GasStream:
    return replace(gas, n=n_new)


class ProfileEvaluator:
    """Design a column at one load, then run it across a profile. E110-E112."""

    def __init__(self, case, engine_map: EngineMap, profile: OperatingProfile,
                 spec: OffDesignSpec):
        if case.absorber is None or case.stripper is None:
            raise ValueError("the load-profile evaluation needs an 'absorber' "
                             "and a 'stripper' section")
        self.case = case
        self.map = engine_map
        self.profile = profile
        self.spec = spec
        self._table = None
        self._warm = None
        lo, hi = engine_map.load_range
        loads = [b.load for b in profile.bins] + [spec.design_load]
        bad = [x for x in loads if not lo - 1e-9 <= x <= hi + 1e-9]
        if bad:
            raise ValueError(f"loads {bad} lie outside the engine map [{lo}, {hi}]")

    # --- helpers ------------------------------------------------------------
    def _quenched(self, load: float):
        op = self.map.operating_point(load)
        q = conditioning.quench(
            op.exhaust, self.case.conditioning.T_quench_out,
            dP=self.case.conditioning.dP_quench, strict=False,
        )
        return op, q

    def _rate_spec(self, design: ColumnDesign, solvent: float,
                   height: float | None = None) -> RateAbsorberSpec:
        a, s = self.case.absorber, self.spec
        return RateAbsorberSpec(
            packed_height=design.packed_height if height is None else height,
            diameter=design.diameter,
            n_cells=s.n_cells,
            lean_loading=design.lean_loading,
            mea_mass_fraction=a.mea_mass_fraction,
            solvent_mass_flow=solvent,
            T_solvent_in=a.T_solvent_in,
            liquid=replace(s.liquid, cp_mass=a.cp_solvent),
            packing=_rate_packing(self.case, s),
            vle_model=a.vle_model,
            verify_table=False,
            enhancement=s.enhancement,  # [parche H2] None -> default de occs
        )

    def _capture(self, spec: RateAbsorberSpec, gas: GasStream):
        ab = RateBasedAbsorber(spec)
        if self._table is None:
            self._table = ab.table_for(gas.T)
        res = ab.solve(gas, table=self._table, warm_start=self._warm)
        self._warm = res.detail["solution"]
        return res.co2_captured / res.detail["co2_in_mass"], res

    # --- public API [0.6] -----------------------------------------------------
    # Through 0.5 the notebook had to reach into _quenched/_rate_spec/_capture
    # to look inside the design column. These are the supported entry points.
    def quenched_gas(self, load: float):
        """``(EngineOperatingPoint, QuenchResult)`` at an engine load."""
        return self._quenched(load)

    def rate_spec(self, design: ColumnDesign, solvent: float | None = None, *,
                  height: float | None = None,
                  n_cells: int | None = None) -> RateAbsorberSpec:
        """The rate-based column of ``design`` at a solvent flow (kg/s;
        default the design flow), optionally re-gridded."""
        spec = self._rate_spec(
            design, design.solvent_design if solvent is None else solvent,
            height)
        return spec if n_cells is None else replace(spec, n_cells=n_cells)

    def solve_column(self, spec: RateAbsorberSpec, gas: GasStream):
        """``(capture fraction of the treated gas, CaptureResult)``."""
        return self._capture(spec, gas)

    def column_profile(self, design: ColumnDesign | None = None, *,
                       load: float | None = None,
                       solvent: float | None = None,
                       n_cells: int = 40) -> "ColumnProfile":
        """Axial profiles of the design column at a load (default: the design
        load) and solvent flow (default: the design flow). E90-E101 nodes."""
        design = design or self.design()
        load = design.design_load if load is None else load
        _, q = self._quenched(load)
        treated = min(q.gas_out.n, design.gas_design)
        gas = _scale_gas(q.gas_out, treated)
        spec = self.rate_spec(design, solvent, n_cells=n_cells)
        cap, res = self._capture(spec, gas)
        return ColumnProfile.from_result(res, load=load, capture=cap)

    # --- E110 ---------------------------------------------------------------
    def design(self) -> ColumnDesign:
        s, case = self.spec, self.case
        _, q = self._quenched(s.design_load)
        gas = q.gas_out
        a = replace(case.absorber, capture_fraction=s.target_capture,
                    q_reboiler_specific=None)
        from .chain import _solve_absorber_with_loop

        cap, _, _ = _solve_absorber_with_loop(case, ScreeningAbsorber(a), gas)
        d = cap.detail
        design = ColumnDesign(
            design_load=s.design_load, diameter=d["diameter"],
            packed_height=float("nan"),
            solvent_design=d["solvent_mass_flow"],
            lean_loading=d["lean_loading_from_loop"],
            gas_design=gas.n, volumetric_design=gas.volumetric_flow,
            binding_constraint=d["binding_constraint"],
            capture_design=s.target_capture,
        )

        memo: dict[float, float] = {}

        def err(h: float) -> float:
            if h not in memo:
                c, _ = self._capture(
                    self._rate_spec(design, design.solvent_design, h), gas)
                memo[h] = c - s.target_capture
            return memo[h]

        e_hi = err(s.max_height)
        if e_hi < 0.0:
            raise RuntimeError(
                f"the rate-based column cannot reach {100 * s.target_capture:.0f} "
                f"% capture at the design solvent flow "
                f"({3.6 * design.solvent_design:.1f} t/h) even at "
                f"{s.max_height:.1f} m of packing: it reaches "
                f"{100 * (e_hi + s.target_capture):.1f} %. Raise "
                f"off_design.max_height, or lower absorber.approach_to_pinch "
                f"to design with more solvent"
            )
        e_lo = err(s.min_height)
        if e_lo >= 0.0:
            h = s.min_height
        else:
            h = float(brentq(err, s.min_height, s.max_height, xtol=1e-3,
                             rtol=1e-4))
        design.packed_height = h
        return design

    # --- E111, pass 1: the solvent each load needs ----------------------------
    def _required_solvent(self, design: ColumnDesign, gas: GasStream) -> float:
        s = self.spec

        memo: dict[float, float] = {}

        def err(L: float) -> float:
            if L not in memo:
                c, _ = self._capture(self._rate_spec(design, L), gas)
                memo[L] = c - s.target_capture
            return memo[L]

        L0 = design.solvent_design * gas.n / design.gas_design
        lo, hi = 0.25 * L0, 2.0 * L0
        e_lo, e_hi = err(lo), err(hi)
        k = 0
        while e_hi < 0.0 and k < 4:
            lo, e_lo = hi, e_hi
            hi *= 2.0
            e_hi = err(hi)
            k += 1
        if e_hi < 0.0:
            raise RuntimeError(
                f"the fixed column cannot reach {100 * s.target_capture:.0f} % "
                f"capture on this gas even at {hi:.1f} kg/s of solvent"
            )
        # [0.8] Below design flow / turndown the plant runs at the minimum
        # solvent flow anyway (E111), so the search need not go lower: the
        # mode and L_max come out the same, and the solver is spared columns
        # that are starved of solvent (they fell back to least squares for
        # minutes on the constant-excess-air tug case).
        L_floor = design.solvent_design / s.turndown
        k = 0
        while e_lo > 0.0 and k < 6 and lo > L_floor:
            hi, e_hi = lo, e_lo
            lo = max(0.5 * lo, L_floor)
            e_lo = err(lo)
            k += 1
        if e_lo > 0.0:
            return lo
        return float(brentq(err, lo, hi, xtol=1e-4, rtol=1e-4))

    # --- the whole evaluation ------------------------------------------------
    def run(self, design: ColumnDesign | None = None) -> ProfileResult:
        design = design or self.design()
        pts = [(b, self.map.operating_point(b.load)) for b in self.profile.bins]
        return self.run_operating_points(design, pts)

    def run_operating_points(self, design: ColumnDesign, points) -> ProfileResult:
        """E111-E112 over arbitrary ``(ProfileBin, EngineOperatingPoint)``
        pairs -- engine-map loads (``run``) or measured time-series rows
        (``occs.timeseries``). [0.6]"""
        s = self.spec
        prepared = []
        for b, op in points:
            q = conditioning.quench(
                op.exhaust, self.case.conditioning.T_quench_out,
                dP=self.case.conditioning.dP_quench, strict=False,
            )
            n_q = q.gas_out.n
            treated_n = min(n_q, design.gas_design)
            bypass = 1.0 - treated_n / n_q
            gas = _scale_gas(q.gas_out, treated_n)
            L_req = self._required_solvent(design, gas)
            prepared.append((b, op, q, gas, bypass, L_req))

        L_max = max([p[5] for p in prepared] + [design.solvent_design])
        L_min = L_max / s.turndown

        out = []
        for b, op, q, gas, bypass, L_req in prepared:
            out.append(self._rate_point(design, b, op, q, gas, bypass,
                                        L_req, L_min))

        return self._aggregate(design, out, L_max, L_min)

    def _rate_point(self, design, b, op, q, gas, bypass, L_req, L_min):
        case, s = self.case, self.spec
        warnings: list[str] = []
        co2_engine = op.co2_stoichiometric
        mode = "normal"
        L = L_req
        if L_req < L_min:
            if s.below_turndown == "shutdown":
                mode = "shutdown"
            else:
                mode = "min_solvent"
                L = L_min
        if bypass > 1e-9:
            warnings.append(
                f"{100 * bypass:.1f} % of the exhaust bypasses the column: the "
                f"load exceeds the design load"
            )

        base = dict(
            load=b.load, hours=b.hours, shaft_power=op.shaft_power,
            co2_engine=co2_engine, bypass_fraction=bypass,
        )
        q_exh = energy.exhaust_waste_heat(
            op.exhaust, case.utilities.economizer_T_out_min
        )
        if mode == "shutdown":
            return LoadPointResult(
                **base, mode=mode, solvent_flow=0.0, capture_of_treated=0.0,
                capture_of_engine=0.0, co2_captured=0.0, reboiler_duty=0.0,
                specific_duty=float("nan"), thermal_from_waste_heat=0.0,
                waste_heat_available=q_exh, electrical_duty=0.0,
                co2_parasitic=0.0, net_avoided=0.0, net_reduction=0.0,
                warnings=warnings + [
                    "below the distributor turndown: outside the operating "
                    "range, no capture"
                ],
            )

        c_treated, res = self._capture(self._rate_spec(design, L), gas)
        d = res.detail
        lp = loop.solve_loop(
            case.stripper, solvent_mass_flow=L, n_mea=d["n_mea"],
            rich_loading=d["alpha_rich"], T_rich=d["T_liquid_out"],
            lean_loading=design.lean_loading,
        )
        # exhaust-train pressure drop: fixed parts scale with (V/V_design)^2
        v_ratio = gas.volumetric_flow / design.volumetric_design
        dP = case.conditioning.dP_fixed * v_ratio ** 2 + res.gas_side_dP
        w_blower = conditioning.blower_power(
            gas, dP, case.conditioning.blower_efficiency
        )
        st = storage.size_storage(case.storage, res.co2_captured)
        aux = auxiliary_power(                                    # E47-E48
            case.auxiliaries,
            cooling_duty=lp.condenser_duty + lp.lean_cooler_duty + q.cooling_duty,
            solvent_mass_flow=L,
            absorber_height=design.packed_height + case.absorber.freeboard,
            P_absorber=gas.P, P_stripper=case.stripper.pressure,
        )
        en = energy.account(
            utilities=case.utilities,
            electrical_duty=w_blower + st.liquefaction_power + aux.total,
            thermal_duty=lp.reboiler_duty,
            cooling_duty=lp.condenser_duty + lp.lean_cooler_duty,
            co2_captured=res.co2_captured,
            co2_baseline=co2_engine,
            propulsion_fuel=op.m_fuel,
            propulsion_lhv=op.fuel.lhv,
            waste_heat_available=q_exh,
        )
        return LoadPointResult(
            **base, mode=mode, solvent_flow=L,
            capture_of_treated=c_treated,
            capture_of_engine=res.co2_captured / co2_engine,
            co2_captured=res.co2_captured,
            reboiler_duty=lp.reboiler_duty,
            specific_duty=lp.specific_duty,
            thermal_from_waste_heat=en.thermal_from_waste_heat,
            waste_heat_available=q_exh,
            electrical_duty=en.electrical_duty,
            co2_parasitic=en.co2_parasitic,
            net_avoided=en.net_co2_avoided,
            net_reduction=en.net_reduction,
            rich_loading=d["alpha_rich"],
            bulge_temperature=d["bulge_temperature"],
            warnings=warnings + [w for w in lp.warnings],
        )

    def _aggregate(self, design, points, L_max, L_min) -> ProfileResult:
        H = 3600.0
        tot = {
            "hours": sum(p.hours for p in points),
            "co2_baseline_t": sum(p.co2_engine * p.hours * H for p in points) / 1e3,
            "co2_captured_t": sum(p.co2_captured * p.hours * H for p in points) / 1e3,
            "co2_parasitic_t": sum(p.co2_parasitic * p.hours * H for p in points) / 1e3,
            "net_avoided_t": sum(p.net_avoided * p.hours * H for p in points) / 1e3,
            "reboiler_heat_GJ": sum(p.reboiler_duty * p.hours * H for p in points) / 1e9,
            "waste_heat_used_GJ": sum(
                p.thermal_from_waste_heat * p.hours * H for p in points) / 1e9,
            "hours_in_range": sum(p.hours for p in points if p.mode == "normal"),
            "hours_at_min_solvent": sum(
                p.hours for p in points if p.mode == "min_solvent"),
            "hours_shutdown": sum(p.hours for p in points if p.mode == "shutdown"),
            "hours_bypassing": sum(p.hours for p in points if p.bypass_fraction > 1e-9),
        }
        base = tot["co2_baseline_t"]
        tot["capture_profile"] = tot["co2_captured_t"] / base if base > 0 else float("nan")
        tot["net_reduction_profile"] = tot["net_avoided_t"] / base if base > 0 else float("nan")
        design_pt = [p for p in points if abs(p.load - design.design_load) < 1e-9]
        tot["net_reduction_at_design"] = (
            design_pt[0].net_reduction if design_pt else float("nan")
        )
        mean_rate = tot["co2_captured_t"] * 1e3 / (tot["hours"] * H)
        st = storage.size_storage(self.case.storage, mean_rate)
        warnings = []
        if tot["hours_shutdown"] > 0:
            warnings.append(
                f"{tot['hours_shutdown']:.0f} h of the profile lie below the "
                f"{self.spec.turndown:g}:1 distributor turndown and capture "
                f"nothing"
            )
        return ProfileResult(design=design, points=points, solvent_max=L_max,
                             solvent_min=L_min, totals=tot, storage=st,
                             warnings=warnings)


def evaluate(case, engine_map, profile, spec, design=None) -> ProfileResult:
    """Convenience wrapper: design (unless given) and run the profile."""
    return ProfileEvaluator(case, engine_map, profile, spec).run(design)


def sweep_design_load(case, engine_map, profile, spec,
                      design_loads) -> list[ProfileResult]:
    """Oh et al.'s capacity question: which design load is best over a
    profile? One full design-and-run per design load."""
    out = []
    for dl in design_loads:
        out.append(evaluate(case, engine_map, profile,
                            replace(spec, design_load=dl)))
    return out


def report_profile(res: ProfileResult, title: str = "") -> str:
    d, t = res.design, res.totals
    L = []
    L.append("=" * 78)
    L.append(f"OCCS load-profile evaluation  --  {title}")
    L.append("=" * 78)
    L.append("")
    L.append("Design  (E110)")
    L.append("------")
    L.append(f"  design load               {100 * d.design_load:8.0f} % MCR")
    L.append(f"  column diameter           {d.diameter:8.2f} m   (set by "
             f"{d.binding_constraint})")
    L.append(f"  packed height             {d.packed_height:8.2f} m   "
             f"(rate-based, for {100 * d.capture_design:.0f} % capture)")
    L.append(f"  design solvent flow       {d.solvent_design * 3.6:8.1f} t/h")
    L.append(f"  lean loading              {d.lean_loading:8.3f}   (from the "
             f"stripper)")
    L.append(f"  solvent max / min         {res.solvent_max * 3.6:8.1f} / "
             f"{res.solvent_min * 3.6:.1f} t/h  (turndown "
             f"{res.solvent_max / res.solvent_min:.1f}:1)")
    L.append("")
    L.append("Off-design operation  (E111)")
    L.append("--------------------")
    hdr = (f"  {'load':>5} {'hours':>6} {'mode':>11} {'bypass':>6} "
           f"{'L t/h':>7} {'cap%':>5} {'GJ/t':>5} {'WH MW':>6} {'net%':>6}")
    L.append(hdr)
    for p in res.points:
        L.append(
            f"  {100 * p.load:5.0f} {p.hours:6.0f} {p.mode:>11} "
            f"{100 * p.bypass_fraction:5.1f}% {p.solvent_flow * 3.6:7.1f} "
            f"{100 * p.capture_of_engine:5.1f} "
            f"{(p.specific_duty / 1e6 if p.specific_duty == p.specific_duty else float('nan')):5.2f} "
            f"{p.thermal_from_waste_heat / 1e6:6.2f} "
            f"{100 * p.net_reduction:6.1f}"
        )
    L.append("  (cap% = captured / engine CO2; WH = carbon-free exhaust heat "
             "used, E46)")
    L.append("")
    L.append("Over the profile  (E112)")
    L.append("----------------")
    L.append(f"  hours                     {t['hours']:8.0f}   "
             f"(mean load {100 * sum(p.load * p.hours for p in res.points) / t['hours']:.0f} %)")
    L.append(f"  CO2 emitted, unabated     {t['co2_baseline_t']:8.1f} t")
    L.append(f"  CO2 captured              {t['co2_captured_t']:8.1f} t   "
             f"({100 * t['capture_profile']:.1f} % of emitted)")
    L.append(f"  CO2 parasitic             {t['co2_parasitic_t']:8.1f} t")
    L.append(f"  NET CO2 avoided           {t['net_avoided_t']:8.1f} t")
    L.append(f"  NET reduction, profile    {100 * t['net_reduction_profile']:8.1f} %")
    L.append(f"  NET reduction, design pt  "
             f"{100 * t['net_reduction_at_design']:8.1f} %"
             if t["net_reduction_at_design"] == t["net_reduction_at_design"]
             else "  NET reduction, design pt       n/a (design load not a bin)")
    L.append(f"  reboiler heat             {t['reboiler_heat_GJ']:8.0f} GJ   "
             f"({t['waste_heat_used_GJ']:.0f} GJ from exhaust heat)")
    L.append(f"  hours normal / at min L / shut down / bypassing: "
             f"{t['hours_in_range']:.0f} / {t['hours_at_min_solvent']:.0f} / "
             f"{t['hours_shutdown']:.0f} / {t['hours_bypassing']:.0f}")
    L.append(f"  CO2 per voyage            {res.storage.co2_per_voyage / 1e3:8.1f} t "
             f"at the profile-mean capture rate")
    seen: list[str] = []
    for p in res.points:
        for w in p.warnings:
            tag = f"{100 * p.load:.0f} % load: {w}"
            if tag not in seen:
                seen.append(tag)
    if res.warnings or seen:
        L.append("")
        L.append("Warnings")
        L.append("--------")
        for w in res.warnings + seen:
            L.append(f"  ! {w}")
    return "\n".join(L) + "\n"


def report_sweep(results: list[ProfileResult]) -> str:
    L = ["Design-load sweep  (Oh et al. 2024 capacity question)",
         "-" * 54,
         f"  {'design':>6} {'D m':>6} {'H m':>6} {'Lmax t/h':>9} "
         f"{'cap%':>6} {'net%':>6} {'shut h':>7} {'bypass h':>8}"]
    for r in results:
        t = r.totals
        L.append(
            f"  {100 * r.design.design_load:5.0f}% {r.design.diameter:6.2f} "
            f"{r.design.packed_height:6.2f} {r.solvent_max * 3.6:9.1f} "
            f"{100 * t['capture_profile']:6.1f} "
            f"{100 * t['net_reduction_profile']:6.1f} "
            f"{t['hours_shutdown']:7.0f} {t['hours_bypassing']:8.0f}"
        )
    return "\n".join(L) + "\n"


def minimum_operable_load(res: ProfileResult) -> float:
    """Lowest profile load that runs without dropping below the turndown."""
    ok = [p.load for p in res.points if p.mode == "normal"]
    return min(ok) if ok else float("nan")


__all__ = [
    "EngineMap", "EngineMapPoint", "OperatingProfile", "ProfileBin",
    "OffDesignSpec", "ColumnDesign", "LoadPointResult", "ProfileResult",
    "ColumnProfile",
    "ProfileEvaluator", "evaluate", "sweep_design_load", "report_profile",
    "report_sweep", "minimum_operable_load",
]
