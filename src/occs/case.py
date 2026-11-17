"""Case files: validated, unit-aware input at the boundary only.

Units are parsed here and converted to SI once (see occs.units). Nothing
downstream ever sees a unit string. Case files are JSON so that the package
carries no parser dependency; the structure is equally expressible in YAML if
a project adds PyYAML.

Release 0.5 hardening
---------------------
* Every DIMENSIONAL input must carry its unit. A bare number is accepted only
  where the natural unit is dimensionless. Through 0.4 a bare number was taken
  as SI without comment, so ``"q_reboiler_specific": 3.6`` meant 3.6 J/kg.
* Temperature DIFFERENCES (approaches) must be given in K; ``degC`` there
  would add 273.15.
* Every default the parser falls back on is recorded in
  ``Case.defaults_used`` and printed with the result. Several defaults (the
  ship's electrical margin, economizer and boiler capacity) describe the
  6.5 MW reference vessel and are wrong for a small craft, so they must be
  visible when they are in play.
* An absorber whose reboiler duty is delegated to the loop now REQUIRES a
  ``stripper`` section. Through 0.4 a missing stripper made regeneration heat
  silently free, which roughly doubled the net CO2 reduction.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .capture.absorber_ntu import AbsorberSpec, PackingSpec
from .capture.membrane_cascade import CascadeSpec, PermeanceSet
from .capture.membrane_ws import GPU, MembraneSpec
from .constants import CF_FUEL, LHV_FUEL
from .energy import ShipUtilities
from .fuel import Ambient, Fuel
from .loop import DH_DESORPTION_SOURCES, StripperSpec
from .storage import StorageSpec
from .units import DELTA_T_UNITS, DIMENSIONLESS, quantity, unit_of


class CaseError(ValueError):
    """Raised for a malformed or inconsistent case file."""


class _Reader:
    """Reads one case, enforcing units and recording every default used."""

    def __init__(self) -> None:
        self.defaults_used: list[str] = []

    def q(self, section: str, d: dict, key: str, default=None, *,
          delta_T: bool = False) -> float:
        """A quantity, converted to SI."""
        where = f"{section}.{key}"
        if key not in d:
            if default is None:
                raise CaseError(f"missing required input {where!r}")
            self.defaults_used.append(f"{where} = {_show(default)}")
            return quantity(default)
        spec = d[key]
        unit = unit_of(spec)
        natural = unit_of(default) if default is not None else None
        if unit is None and (natural is None or natural not in DIMENSIONLESS):
            example = f"[{spec}, {natural!r}]" if natural else "[value, unit]"
            raise CaseError(
                f"{where} = {spec!r} has no unit, but it is a dimensional "
                f"quantity; write it as {example}"
            )
        if delta_T and unit not in DELTA_T_UNITS:
            raise CaseError(
                f"{where} is a temperature DIFFERENCE and must be given in "
                f"'K', not {unit!r}"
            )
        return quantity(spec)

    def num(self, section: str, d: dict, key: str, default: float) -> float:
        """A plain dimensionless number."""
        if key not in d:
            self.defaults_used.append(f"{section}.{key} = {default}")
            return float(default)
        v = d[key]
        if isinstance(v, (list, tuple, dict)):
            if unit_of(v) not in DIMENSIONLESS:
                raise CaseError(f"{section}.{key} must be dimensionless")
            return quantity(v)
        return float(v)

    def fuel_name(self, section: str, d: dict, key: str, default: str) -> str:
        if key not in d:
            self.defaults_used.append(f"{section}.{key} = {default!r}")
            name = default
        else:
            name = str(d[key]).upper()
        if name not in CF_FUEL or name not in LHV_FUEL:
            raise CaseError(
                f"{section}.{key} = {name!r} is not a known fuel; known: "
                f"{sorted(set(CF_FUEL) & set(LHV_FUEL))}"
            )
        return name


def _show(default) -> str:
    if isinstance(default, (list, tuple)) and len(default) == 2:
        return f"{default[0]} {default[1]}"
    return repr(default)


@dataclass
class EngineSpec:
    shaft_power: float                 # W at the evaluated load
    sfoc: float                        # kg/J
    fuel: Fuel
    exhaust_mass_flow: float | None    # kg/s, or None if lam is given
    lam: float | None
    T_exhaust: float
    P_exhaust: float
    load_fraction: float | None = None  # metadata for a single point
    baseline_co2: float | None = None   # kg/s including auxiliaries
    ambient: Ambient = field(default_factory=Ambient)
    exhaust: Any = None                 # measured GasStream [0.6]


@dataclass
class ConditioningSpec:
    T_quench_out: float = 313.15
    dP_quench: float = 500.0
    dP_ducting: float = 300.0
    dP_polishing: float = 400.0        # demister plus water wash
    dP_total_allowable: float = 3000.0
    blower_efficiency: float = 0.70

    @property
    def dP_fixed(self) -> float:
        """Pressure drop that is not the capture unit's."""
        return self.dP_quench + self.dP_ducting + self.dP_polishing


@dataclass
class Case:
    name: str
    engine: EngineSpec | None
    conditioning: ConditioningSpec
    utilities: ShipUtilities
    storage: StorageSpec
    absorber: AbsorberSpec | None = None
    membrane: MembraneSpec | None = None
    cascade: CascadeSpec | None = None
    stripper: StripperSpec | None = None
    notes: list[str] = field(default_factory=list)
    source: str = ""
    defaults_used: list[str] = field(default_factory=list)
    engine_map: Any = None              # profile.EngineMap   [0.5]
    profile: Any = None                 # profile.OperatingProfile
    off_design: Any = None              # profile.OffDesignSpec
    auxiliaries: Any = None             # auxiliaries.AuxiliarySpec [0.6]
    economics: Any = None               # economics.EconomicsSpec [0.6]
    lca: Any = None                     # lca.LCASpec [0.6]
    layout: Any = None                  # layout.LayoutSpec [0.8]
    vessel: Any = None                  # layout.VesselLimits [0.8]

    @classmethod
    def from_json(cls, path: str | Path) -> "Case":
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        return cls.from_dict(raw)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Case":
        r = _Reader()
        eng = raw.get("engine")
        if eng is None and "engine_map" not in raw:
            raise CaseError(
                "case file needs an 'engine' section (one operating point) or "
                "an 'engine_map' (for the load-profile evaluation)"
            )
        if eng is None:
            eng = {}

        fsec = "engine" if eng else "engine_map"
        fsrc = eng if eng else raw.get("engine_map", {})
        fuel_kind = r.fuel_name(fsec, fsrc, "fuel", "HFO")
        fuel = Fuel.standard(fuel_kind)
        if "fuel_overrides" in fsrc:
            o = fsrc["fuel_overrides"]
            fuel = Fuel(
                name=fuel.name,
                w_c=float(o.get("w_C", fuel.w_c)),
                w_h=float(o.get("w_H", fuel.w_h)),
                w_s=float(o.get("w_S", fuel.w_s)),
                carbon_factor=float(o.get("carbon_factor", fuel.carbon_factor)),
                lhv=(r.q("engine.fuel_overrides", o, "lhv", [fuel.lhv, "J"])
                     if "lhv" in o else fuel.lhv),
            )

        has_mdot = "exhaust_mass_flow" in eng
        has_lam = "excess_air_ratio" in eng
        has_meas = "exhaust" in eng                                   # [0.6]
        if eng and not has_meas and has_mdot == has_lam:
            raise CaseError(
                "engine needs exactly one of 'exhaust_mass_flow' or "
                "'excess_air_ratio', or a measured 'exhaust'"
            )
        if eng and has_meas and (has_mdot or has_lam):
            raise CaseError(
                "engine: a measured 'exhaust' replaces 'exhaust_mass_flow' "
                "and 'excess_air_ratio'; give one or the other"
            )

        amb = raw.get("ambient", {})
        ambient = Ambient(
            T=r.q("ambient", amb, "T", [25.0, "degC"]),
            P=r.q("ambient", amb, "P", [100.0, "kPa"]),
            relative_humidity=r.num("ambient", amb, "relative_humidity", 0.30),
        )

        engine = None
        if eng:
            meas = (read_measured_exhaust(r, "engine.exhaust", eng["exhaust"])
                    if has_meas else None)
            engine = EngineSpec(
                shaft_power=r.q("engine", eng, "shaft_power"),
                sfoc=(r.q("engine", eng, "sfoc") if not has_meas or "sfoc" in eng
                      else None),
                fuel=fuel,
                exhaust_mass_flow=(
                    r.q("engine", eng, "exhaust_mass_flow") if has_mdot else None
                ),
                lam=float(eng["excess_air_ratio"]) if has_lam else None,
                T_exhaust=(meas.T if has_meas
                           else r.q("engine", eng, "T_exhaust")),
                P_exhaust=(meas.P if has_meas
                           else r.q("engine", eng, "P_exhaust", [101325.0, "Pa"])),
                exhaust=meas,
                load_fraction=(
                    float(eng["load_fraction"]) if "load_fraction" in eng else None
                ),
                baseline_co2=(
                    r.q("engine", eng, "baseline_co2")
                    if "baseline_co2" in eng else None
                ),
                ambient=ambient,
            )

        c = raw.get("conditioning", {})
        cond = ConditioningSpec(
            T_quench_out=r.q("conditioning", c, "T_quench_out", [313.15, "K"]),
            dP_quench=r.q("conditioning", c, "dP_quench", [500.0, "Pa"]),
            dP_ducting=r.q("conditioning", c, "dP_ducting", [300.0, "Pa"]),
            dP_polishing=r.q("conditioning", c, "dP_polishing", [400.0, "Pa"]),
            dP_total_allowable=r.q(
                "conditioning", c, "dP_total_allowable", [3000.0, "Pa"]
            ),
            blower_efficiency=r.num("conditioning", c, "blower_efficiency", 0.70),
        )

        u = raw.get("utilities", {})
        util = ShipUtilities(
            sfoc_generator=r.q("utilities", u, "sfoc_generator",
                               [210.0, "g/kWh"]),
            aux_fuel=r.fuel_name("utilities", u, "aux_fuel", "MGO"),
            boiler_efficiency=r.num("utilities", u, "boiler_efficiency", 0.85),
            boiler_fuel=r.fuel_name("utilities", u, "boiler_fuel", "MGO"),
            dh_steam=r.q("utilities", u, "dh_steam", [2.10, "MJ/kg"]),
            electrical_margin=r.q("utilities", u, "electrical_margin",
                                  [1280.0, "kW"]),
            steam_capacity=r.q("utilities", u, "steam_capacity",
                               [1000.0, "kg/h"]),
            extra_boiler_capacity=r.q(
                "utilities", u, "extra_boiler_capacity", [18000.0, "kg/h"]
            ),
            waste_heat_credit=bool(u.get("waste_heat_credit", True)),
            economizer_T_out_min=r.q("utilities", u, "economizer_T_out_min",
                                     [170.0, "degC"]),
        )

        st = raw.get("storage", {})
        storage = StorageSpec(
            specific_power=r.q("storage", st, "specific_power", [226.0, "kWh/t"]),
            rho_liquid=r.q("storage", st, "rho_liquid", [1150.0, "kg/m3"]),
            fill_limit=r.num("storage", st, "fill_limit", 0.95),
            voyage_duration=r.q("storage", st, "voyage_duration", [12.0, "d"]),
            availability=r.num("storage", st, "availability", 1.0),
            tank_mass_per_volume=r.q("storage", st, "tank_mass_per_volume",
                                     [400.0, "kg/m3"]),
            storage_T=r.q("storage", st, "storage_T", [224.15, "K"]),
            storage_P=r.q("storage", st, "storage_P", [7.0, "bar"]),
            **_storage_mode_inputs(r, st),
        )

        absorber = None
        if "absorber" in raw:
            a = raw["absorber"]
            pk = a.get("packing", {})
            S = "absorber.packing"
            packing = PackingSpec(
                name=pk.get("name", PackingSpec.name),
                dp_c1=r.num(S, pk, "dp_c1", PackingSpec.dp_c1),
                dp_c2=r.num(S, pk, "dp_c2", PackingSpec.dp_c2),
                f_max=r.num(S, pk, "f_max", PackingSpec.f_max),
                area_density=r.num(S, pk, "area_density",
                                   PackingSpec.area_density),
                void_fraction=r.num(S, pk, "void_fraction",
                                    PackingSpec.void_fraction),
            )
            S = "absorber"
            qspec = a.get("q_reboiler_specific", "loop")
            loop_mode = qspec in (None, "loop")
            if loop_mode and "stripper" not in raw:
                raise CaseError(
                    "absorber.q_reboiler_specific is 'loop' (the default), "
                    "which delegates the reboiler duty to the regeneration "
                    "loop, but the case has no 'stripper' section. Add one, "
                    "or give q_reboiler_specific as [value, 'GJ/t']. (Through "
                    "0.4 this combination made regeneration heat free.)"
                )
            absorber = AbsorberSpec(
                capture_fraction=r.num(S, a, "capture_fraction", 0.60),
                lean_loading=r.num(S, a, "lean_loading", 0.20),
                mea_mass_fraction=r.num(S, a, "mea_mass_fraction", 0.30),
                T_solvent_in=r.q(S, a, "T_solvent_in", [313.15, "K"]),
                approach_to_pinch=r.num(S, a, "approach_to_pinch", 0.75),
                kga=r.num(S, a, "kga", 5.0e-4),
                cp_solvent=r.q(S, a, "cp_solvent", [3700.0, "J/(kg K)"]),
                dP_allowable=r.q(S, a, "dP_allowable", [1500.0, "Pa"]),
                design_flood_fraction=r.num(S, a, "design_flood_fraction", 0.75),
                max_height=r.q(S, a, "max_height", [25.0, "m"]),
                freeboard=r.q(S, a, "freeboard", [4.0, "m"]),
                footprint_margin=r.num(S, a, "footprint_margin", 1.6),
                q_reboiler_specific=(
                    None if loop_mode
                    else r.q(S, a, "q_reboiler_specific", [3.6, "GJ/t"])
                ),
                vle_model=a.get("vle_model"),
                shell_mass_per_volume=r.q(S, a, "shell_mass_per_volume",
                                          [120.0, "kg/m3"]),
                packing=packing,
            )

        stripper = None
        if "stripper" in raw:
            t = raw["stripper"]
            S = "stripper"
            # solvent properties are ONE solvent: inherit them from the
            # absorber, and refuse a contradiction rather than run two solvents
            inherit = {}
            if absorber is not None:
                inherit = {
                    "mea_mass_fraction": absorber.mea_mass_fraction,
                    "cp_solvent": absorber.cp_solvent,
                    "vle_model": absorber.vle_model,
                }
            w_mea = (r.num(S, t, "mea_mass_fraction", 0.30)
                     if "mea_mass_fraction" in t or not inherit
                     else inherit["mea_mass_fraction"])
            cp_sol = (r.q(S, t, "cp_solvent", [3700.0, "J/(kg K)"])
                      if "cp_solvent" in t or not inherit
                      else inherit["cp_solvent"])
            if inherit:
                if abs(w_mea - inherit["mea_mass_fraction"]) > 1e-9:
                    raise CaseError(
                        f"stripper.mea_mass_fraction = {w_mea} contradicts "
                        f"absorber.mea_mass_fraction = "
                        f"{inherit['mea_mass_fraction']}: it is one solvent"
                    )
                if abs(cp_sol - inherit["cp_solvent"]) > 1e-9:
                    raise CaseError(
                        "stripper.cp_solvent contradicts absorber.cp_solvent: "
                        "it is one solvent"
                    )
            if "dh_desorption" in t:
                dh_src = str(t["dh_desorption"]).lower()
                if dh_src not in DH_DESORPTION_SOURCES:
                    raise CaseError(
                        f"stripper.dh_desorption = {t['dh_desorption']!r}; use "
                        f"one of {', '.join(DH_DESORPTION_SOURCES)}"
                    )
            else:
                dh_src = DH_DESORPTION_SOURCES[0]
                r.defaults_used.append(f"stripper.dh_desorption = {dh_src!r}")
            stripper = StripperSpec(
                dh_desorption=dh_src,
                pressure=r.q(S, t, "pressure", [1.9, "bar"]),
                T_reboiler=r.q(S, t, "T_reboiler", [120.0, "degC"]),
                T_condenser=r.q(S, t, "T_condenser", [40.0, "degC"]),
                T_top_approach=r.q(S, t, "T_top_approach", [15.0, "K"],
                                   delta_T=True),
                cross_exchanger_approach=r.q(
                    S, t, "cross_exchanger_approach", [10.0, "K"], delta_T=True
                ),
                cp_solvent=cp_sol,
                mea_mass_fraction=w_mea,
                reboiler_efficiency=r.num(S, t, "reboiler_efficiency", 1.0),
                vle_model=t.get("vle_model", inherit.get("vle_model")),
                T_lean_in=(absorber.T_solvent_in if absorber is not None
                           else r.q(S, t, "T_lean_in", [313.15, "K"])),
            )

        membrane = None
        if "membrane" in raw:
            m = raw["membrane"]
            S = "membrane"
            membrane = MembraneSpec(
                recovery=r.num(S, m, "recovery", 0.60),
                permeance_co2=r.num(S, m, "permeance_co2_GPU", 2000.0) * GPU,
                selectivity=r.num(S, m, "selectivity", 30.0),
                feed_pressure=r.q(S, m, "feed_pressure", [3.0, "bar"]),
                permeate_pressure=r.q(S, m, "permeate_pressure", [0.2, "bar"]),
                compressor_efficiency=r.num(S, m, "compressor_efficiency", 0.75),
                vacuum_efficiency=r.num(S, m, "vacuum_efficiency", 0.70),
                gamma_feed=r.num(S, m, "gamma_feed", 1.38),
                gamma_permeate=r.num(S, m, "gamma_permeate", 1.28),
                deliver_permeate_at=r.q(S, m, "deliver_permeate_at",
                                        [1.013, "bar"]),
                purity_required=r.num(S, m, "purity_required", 0.95),
                packing_density=r.num(S, m, "packing_density", 500.0),
                module_mass_per_area=r.q(S, m, "module_mass_per_area",
                                         [0.9, "kg/m2"]),
                module_height=r.q(S, m, "module_height", [2.5, "m"]),
            )

        cascade = None
        if "membrane_cascade" in raw:
            mc = raw["membrane_cascade"]
            S = "membrane_cascade"
            perm = mc.get("permeance", {})
            P = "membrane_cascade.permeance"
            cascade = CascadeSpec(
                stage_cuts=tuple(float(c) for c in mc.get(
                    "stage_cuts", (0.25, 0.25, 0.35))),
                permeance=PermeanceSet(
                    co2=r.num(P, perm, "co2_GPU", 2000.0) * GPU,
                    sel_co2_n2=r.num(P, perm, "sel_co2_n2", 30.0),
                    sel_co2_o2=r.num(P, perm, "sel_co2_o2", 10.0),
                    sel_h2o_co2=r.num(P, perm, "sel_h2o_co2", 10.0),
                    sel_co2_so2=r.num(P, perm, "sel_co2_so2", 0.5),
                ),
                feed_pressure=r.q(S, mc, "feed_pressure", [3.0, "bar"]),
                permeate_pressure=r.q(S, mc, "permeate_pressure", [0.2, "bar"]),
                interstage_residual_h2o=tuple(
                    float(v) for v in mc.get(
                        "interstage_residual_h2o", (0.01, 0.001))
                ),
                recycle_retentate=bool(mc.get("recycle_retentate", True)),
                compressor_efficiency=r.num(S, mc, "compressor_efficiency", 0.75),
                vacuum_efficiency=r.num(S, mc, "vacuum_efficiency", 0.70),
                deliver_product_at=r.q(S, mc, "deliver_product_at",
                                       [1.013, "bar"]),
                purity_required=r.num(S, mc, "purity_required", 0.95),
                target_recovery=(
                    None if mc.get("target_recovery") in (None, "none")
                    else float(mc["target_recovery"])
                ),
                module_height=r.q(S, mc, "module_height", [2.5, "m"]),
            )

        engine_map, profile, off_design = _read_profile_sections(
            raw, r, fuel, ambient
        )

        from .auxiliaries import AuxiliarySpec                        # [0.6]
        ax = raw.get("auxiliaries", {})
        S = "auxiliaries"
        auxiliaries = AuxiliarySpec(
            charge_pumps=bool(ax.get("charge_pumps", True)),
            pump_efficiency=r.num(S, ax, "pump_efficiency", 0.65),
            line_losses=r.q(S, ax, "line_losses", [1.0, "bar"]),
            lift_height=(r.q(S, ax, "lift_height") if "lift_height" in ax
                         else None),
            rho_solvent=r.q(S, ax, "rho_solvent", [1050.0, "kg/m3"]),
            cw_temperature_rise=r.q(S, ax, "cw_temperature_rise", [10.0, "K"],
                                    delta_T=True),
            cw_pressure_rise=r.q(S, ax, "cw_pressure_rise", [2.5, "bar"]),
            cw_pump_efficiency=r.num(S, ax, "cw_pump_efficiency", 0.70),
        )
        economics = lca = None
        if "economics" in raw:
            from .economics import read_economics
            economics = read_economics(r, raw["economics"])
        if "lca" in raw:
            from .lca import read_lca
            lca = read_lca(r, raw["lca"])

        layout_spec, vessel = _read_layout(r, raw)                    # [0.8]

        if absorber is None and membrane is None and cascade is None:
            raise CaseError(
                "case file defines no capture technology: add an 'absorber', "
                "'membrane' and/or 'membrane_cascade' section"
            )

        return cls(
            name=raw.get("name", "unnamed case"),
            engine=engine,
            conditioning=cond,
            utilities=util,
            storage=storage,
            absorber=absorber,
            membrane=membrane,
            cascade=cascade,
            stripper=stripper,
            notes=list(raw.get("notes", [])),
            source=raw.get("source", ""),
            defaults_used=r.defaults_used,
            engine_map=engine_map,
            profile=profile,
            off_design=off_design,
            auxiliaries=auxiliaries,
            economics=economics,
            lca=lca,
            layout=layout_spec,
            vessel=vessel,
        )


def _read_layout(r: "_Reader", raw: dict):
    """``layout`` (allowances) and ``vessel`` (limits) sections. [0.8]

    Only the keys present are read, so a case without them lists no new
    defaults; the LayoutSpec defaults are reported by ``occs layout``."""
    from .layout import LayoutSpec, VesselLimits
    lay = None
    if "layout" in raw:
        d = raw["layout"]
        base = LayoutSpec()
        kw = {}
        lengths = {"bed_max", "h_distributor", "h_wash", "h_top", "h_sump_min",
                   "wall_thickness", "quench_height", "stripper_packed_height",
                   "stripper_extra_height", "skid_height"}
        for k, v in d.items():
            if k.startswith("_"):
                continue
            if not hasattr(base, k):
                raise CaseError(f"layout.{k} is not a layout input")
            default = getattr(base, k)
            if k in lengths:
                kw[k] = r.q("layout", d, k, [default, "m"])
            elif k in ("T_seawater",):
                kw[k] = r.q("layout", d, k, [default, "K"])
            elif k in ("dT_reboiler", "dT_seawater"):
                kw[k] = r.q("layout", d, k, [default, "K"], delta_T=True)
            elif k in ("sump_residence", "tau_inventory"):
                kw[k] = r.q("layout", d, k, [default, "s"])
            elif k.startswith("U_"):
                kw[k] = r.q("layout", d, k, [default, "W/(m2 K)"])
            elif k.startswith("a_v"):
                kw[k] = r.q("layout", d, k, [default, "m2/m3"])
            elif k.startswith("m_a"):
                kw[k] = r.q("layout", d, k, [default, "kg/m2"])
            elif k in ("rho_steel", "packing_bulk_density", "rho_solvent",
                       "tank_mass_per_volume"):
                kw[k] = r.q("layout", d, k, [default, "kg/m3"])
            else:
                kw[k] = r.num("layout", d, k, default)
        lay = LayoutSpec(**kw)
    ves = None
    if "vessel" in raw:
        d, S = raw["vessel"], "vessel"
        def opt(k, unit):
            return r.q(S, d, k) if k in d else None
        ves = VesselLimits(
            free_height=opt("free_height", "m"),
            free_area=opt("free_area", "m2"),
            free_volume=opt("free_volume", "m3"),
            admissible_mass=opt("admissible_mass", "t"),
            enclosed_volume=opt("enclosed_volume", "m3"),
            max_volume_share=r.num(S, d, "max_volume_share", 0.02),
            location=str(d.get("location", "")),
        )
    return lay, ves


def _storage_mode_inputs(r: "_Reader", st: dict) -> dict:
    """Inputs of the [0.8] storage modes; read only when a mode other than
    the refrigerated default is chosen, so older cases list no new defaults."""
    mode = str(st.get("mode", "refrigerated"))
    if mode == "refrigerated":
        return {}
    S = "storage"
    return dict(
        mode=mode,
        P_product=r.q(S, st, "P_product", [1.9, "bar"]),
        T_condense=r.q(S, st, "T_condense", [25.0, "degC"]),
        filling_density=r.q(S, st, "filling_density", [667.0, "kg/m3"]),
        T_design=r.q(S, st, "T_design", [50.0, "degC"]),
        compressor_efficiency=r.num(S, st, "compressor_efficiency", 0.75),
        max_stage_ratio=r.num(S, st, "max_stage_ratio", 3.5),
        S_allow=r.q(S, st, "S_allow", [138.0, "MPa"]),
    )


def read_measured_exhaust(r: "_Reader", where: str, e: dict):
    """A measured exhaust analysis: mass flow, T, (P) and composition. [0.6]

    Shared by engine-map points, the single-point ``engine`` section and the
    time-series reader. Composition may be given in mol% or as fractions; it
    must sum to 1 within 2 % and is renormalised exactly.
    """
    from .constants import MW as _MW
    from .streams import GasStream

    comp = e.get("composition")
    if not comp:
        raise CaseError(f"{where} needs a 'composition'")
    y = {k: r.num(where + ".composition", comp, k, 0.0) for k in comp}
    unknown = [k for k in y if k not in _MW]
    if unknown:
        raise CaseError(f"{where}.composition: unknown species {unknown}")
    tot = sum(y.values())
    if not 0.98 <= tot <= 1.02:
        raise CaseError(f"{where}.composition sums to {tot:.4f}, not 1")
    y = {k: v / tot for k, v in y.items() if v > 0.0}
    m_mix = sum(v * _MW[k] for k, v in y.items())
    m_dot = r.q(where, e, "mass_flow")
    return GasStream(n=m_dot / m_mix, y=y, T=r.q(where, e, "T"),
                     P=r.q(where, e, "P", [101325.0, "Pa"]))


# --------------------------------------------------------------------------
# release 0.5: engine map, operating profile, off-design specification
# --------------------------------------------------------------------------
def _read_profile_sections(raw: dict, r: _Reader, fuel: Fuel, ambient: Ambient):
    from .capture.absorber_rate import LiquidProperties
    from .profile import (
        EngineMap, EngineMapPoint, OffDesignSpec, OperatingProfile, ProfileBin,
    )
    engine_map = profile = off_design = None
    if "engine_map" in raw:
        em = raw["engine_map"]
        S = "engine_map"
        pts = []
        for i, p in enumerate(em.get("points", [])):
            P = f"engine_map.points[{i}]"
            if "load" not in p:
                raise CaseError(f"{P} needs a 'load'")
            if "exhaust" in p:
                ex = read_measured_exhaust(r, P + ".exhaust", p["exhaust"])
                pts.append(EngineMapPoint(
                    load=float(p["load"]), exhaust=ex,
                    sfoc=r.q(P, p, "sfoc") if "sfoc" in p else None,
                ))
            else:
                has_mdot = "exhaust_mass_flow" in p
                has_lam = "excess_air_ratio" in p
                if has_mdot == has_lam:
                    raise CaseError(
                        f"{P} needs exactly one of 'exhaust_mass_flow' or "
                        f"'excess_air_ratio' (or a measured 'exhaust')")
                pts.append(EngineMapPoint(
                    load=float(p["load"]),
                    sfoc=r.q(P, p, "sfoc"),
                    T_exhaust=r.q(P, p, "T_exhaust"),
                    lam=float(p["excess_air_ratio"]) if has_lam else None,
                    exhaust_mass_flow=(r.q(P, p, "exhaust_mass_flow")
                                       if has_mdot else None),
                ))
        try:
            engine_map = EngineMap(
                mcr=r.q(S, em, "mcr"),
                points=pts, fuel=fuel,
                P_exhaust=r.q(S, em, "P_exhaust", [101325.0, "Pa"]),
                ambient=ambient, source=em.get("source", ""),
            )
        except ValueError as exc:
            raise CaseError(f"engine_map: {exc}") from exc

    if "operating_profile" in raw:
        op = raw["operating_profile"]
        bins = [ProfileBin(load=float(b["load"]), hours=float(b["hours"]))
                for b in op.get("bins", [])]
        try:
            profile = OperatingProfile(bins=bins, source=op.get("source", ""))
        except ValueError as exc:
            raise CaseError(f"operating_profile: {exc}") from exc

    if "off_design" in raw:
        od = raw["off_design"]
        S = "off_design"
        lq = od.get("liquid", {})
        L = "off_design.liquid"
        liquid = LiquidProperties(
            density=r.q(L, lq, "density", [1050.0, "kg/m3"]),
            viscosity=r.num(L, lq, "viscosity_Pa_s", 2.5e-3),
            surface_tension=r.num(L, lq, "surface_tension_N_per_m", 0.055),
        )
        try:
            off_design = OffDesignSpec(
                design_load=r.num(S, od, "design_load", 0.75),
                target_capture=r.num(S, od, "target_capture", 0.90),
                turndown=r.num(S, od, "turndown", 2.5),
                below_turndown=od.get("below_turndown", "min_solvent"),
                n_cells=int(od.get("n_cells", 16)),
                rate_packing=od.get("rate_packing", "onda"),
                nominal_size=r.q(S, od, "nominal_size", [25.0, "mm"]),
                critical_surface_tension=r.num(
                    S, od, "critical_surface_tension_N_per_m", 0.061),
                liquid=liquid,
                max_height=r.q(S, od, "max_height", [20.0, "m"]),
            )
        except ValueError as exc:
            raise CaseError(f"off_design: {exc}") from exc

    if engine_map is not None and profile is not None and off_design is None:
        raise CaseError("a case with an engine_map and an operating_profile "
                        "needs an 'off_design' section")
    return engine_map, profile, off_design
