"""IDAES MEA column as a verification oracle.

DEVELOPMENT-ONLY. Nothing in ``src/occs`` imports this, and IDAES is never a
runtime dependency of the package -- that separation is the whole point of the
architecture decision recorded in the plan review.

Why an oracle at all
--------------------
Comparing against a pilot dataset conflates two different errors: a mistake in
the implementation and a mismatch between the model and the world. Comparing
against an independently written, peer-reviewed implementation of the same
physics isolates the first. If occs and IDAES disagree, one of them has a bug or
a different correlation, and both are findable. If they agree, the remaining
disagreement with pilot data is physics, which is what release 0.4's validation
is actually about.

Install
-------
Two commands, no conda required::

    pip install idaes-pse
    idaes get-extensions

The second downloads the compiled solvers (IPOPT 3.13.2 with HSL linear
solvers) into ``~/.idaes/bin``. NETL holds a distribution licence for HSL, and
any publication using this build must carry the acknowledgement: "HSL, a
collection of Fortran codes for large-scale scientific computation."

What is being compared
----------------------
IDAES's ``MEAColumn`` is a rate-based packed column like ours, but the two are
NOT the same model:

* IDAES uses the Tsai interfacial-area and Billet-Schultes film correlations
  with parameters regressed by Chinen et al. (2018); occs offers Onda or lumped
  coefficients.
* IDAES uses a ``PseudoSecondOrderExplicit`` enhancement factor; occs defaults
  to DeCoursey bounded by the instantaneous-reaction ceiling.
* IDAES's property package is an apparent-species framework with true-species
  transport; occs uses the speciation model of release 0.2, calibrated against
  order-of-magnitude anchors rather than digitised data.

So a discrepancy is expected and is informative rather than a failure. What the
oracle establishes is whether occs lands in the same place to within the spread
those differences can explain -- and, more usefully, whether it reproduces the
same TRENDS: capture against height, rich loading, and the magnitude and axial
position of the temperature bulge.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

from pyomo.environ import ConcreteModel, units as pyunits, value

import idaes
import idaes.core.util.scaling as iscale
import idaes.logger as idaeslog
from idaes.core import FlowsheetBlock
from idaes.core.solvers import get_solver
from idaes.models.properties.modular_properties.base.generic_property import (
    GenericParameterBlock,
)
from idaes.models_extra.column_models.MEAsolvent_column import MEAColumn
from idaes.models_extra.column_models.properties.MEA_solvent import (
    configuration as liquidconfig,
)
from idaes.models_extra.column_models.properties.MEA_vapor import (
    flue_gas as vaporconfig,
)


# Scaling helpers, adapted from the IDAES test suite for this model.
# IDAES-PSE is BSD-3-Clause; the notice is retained in this project's LICENSE.
def _scale_liquid(params, sf_flow=3e-4):
    params.set_default_scaling("enth_mol_phase", 3e-4)
    params.set_default_scaling("pressure", 1e-5)
    params.set_default_scaling("temperature", 1)
    params.set_default_scaling("flow_mol", sf_flow)
    params.set_default_scaling("flow_mol_phase", sf_flow)
    params.set_default_scaling("flow_mass_phase", sf_flow / 24e-3)
    params.set_default_scaling("dens_mol_phase", 1 / 43000)
    params.set_default_scaling("visc_d_phase", 700)
    params.set_default_scaling("log_k_eq", 1)
    for comp, sf in {"H2O": 1, "MEA": 10, "CO2": 20}.items():
        params.set_default_scaling("mole_frac_comp", sf, index=comp)
        params.set_default_scaling(
            "mole_frac_phase_comp", sf, index=("Liq", comp))
        params.set_default_scaling(
            "flow_mol_phase_comp", sf * sf_flow, index=("Liq", comp))
    for comp, sf in {
        "CO2": 1e4, "H2O": 1, "HCO3_-": 1000, "MEA": 30,
        "MEACOO_-": 30, "MEA_+": 30,
    }.items():
        params.set_default_scaling(
            "mole_frac_phase_comp_true", sf, index=("Liq", comp))
        params.set_default_scaling(
            "flow_mol_phase_comp_true", sf * sf_flow, index=("Liq", comp))
    params.set_default_scaling(
        "apparent_inherent_reaction_extent", 2e-2, index="bicarbonate")
    params.set_default_scaling(
        "apparent_inherent_reaction_extent", 1e-3, index="carbamate")


def _scale_vapor(params, sf_flow=3e-4):
    params.set_default_scaling("enth_mol_phase", 3e-4)
    params.set_default_scaling("pressure", 1e-5)
    params.set_default_scaling("temperature", 1)
    params.set_default_scaling("flow_mol", sf_flow)
    params.set_default_scaling("flow_mol_phase", sf_flow)
    params.set_default_scaling("flow_mol_phase_comp", 2 * sf_flow)
    params.set_default_scaling("flow_mass_phase", sf_flow / 24e-3)
    params.set_default_scaling("visc_d_phase", 6e4)


@dataclass
class OracleCase:
    """One absorber operating point, in the terms IDAES wants."""

    diameter: float
    length: float
    gas_flow: float                    # mol/s
    gas_T: float
    gas_P: float
    y_co2: float
    y_h2o: float
    y_o2: float
    liquid_flow: float                 # mol/s
    liquid_T: float
    x_co2: float
    x_mea: float
    finite_elements: int = 40

    @property
    def y_n2(self) -> float:
        return 1.0 - self.y_co2 - self.y_h2o - self.y_o2

    @property
    def x_h2o(self) -> float:
        return 1.0 - self.x_co2 - self.x_mea

    @property
    def lean_loading(self) -> float:
        return self.x_co2 / self.x_mea


@dataclass
class OracleResult:
    capture_fraction: float
    rich_loading: float
    lean_loading: float
    bulge_temperature: float
    bulge_position_fraction: float
    liquid_T_out: float
    gas_T_out: float
    y_co2_out: float
    profile: list = field(default_factory=list)   # (x, T_liq, T_vap)
    solved: bool = True


def build(case: OracleCase) -> ConcreteModel:
    m = ConcreteModel()
    m.fs = FlowsheetBlock(dynamic=False)

    vcfg = copy.deepcopy(vaporconfig)
    lcfg = copy.deepcopy(liquidconfig)
    for cfg in (vcfg, lcfg):
        cfg["state_bounds"]["flow_mol"] = (0, 1, 1e6, pyunits.mol / pyunits.s)

    m.fs.vapor_properties = GenericParameterBlock(**vcfg)
    m.fs.liquid_properties = GenericParameterBlock(**lcfg)

    m.fs.unit = MEAColumn(
        finite_elements=case.finite_elements,
        vapor_phase={"property_package": m.fs.vapor_properties},
        liquid_phase={"property_package": m.fs.liquid_properties},
    )

    u = m.fs.unit
    u.diameter_column.fix(case.diameter)
    u.length_column.fix(case.length)

    u.vapor_inlet.flow_mol.fix(case.gas_flow)
    u.vapor_inlet.temperature.fix(case.gas_T)
    u.vapor_inlet.pressure.fix(case.gas_P)
    u.vapor_inlet.mole_frac_comp[0, "CO2"].fix(case.y_co2)
    u.vapor_inlet.mole_frac_comp[0, "H2O"].fix(case.y_h2o)
    u.vapor_inlet.mole_frac_comp[0, "N2"].fix(case.y_n2)
    u.vapor_inlet.mole_frac_comp[0, "O2"].fix(case.y_o2)

    u.liquid_inlet.flow_mol.fix(case.liquid_flow)
    u.liquid_inlet.temperature.fix(case.liquid_T)
    u.liquid_inlet.pressure.fix(case.gas_P)
    u.liquid_inlet.mole_frac_comp[0, "CO2"].fix(case.x_co2)
    u.liquid_inlet.mole_frac_comp[0, "H2O"].fix(case.x_h2o)
    u.liquid_inlet.mole_frac_comp[0, "MEA"].fix(case.x_mea)

    _scale_liquid(m.fs.liquid_properties)
    _scale_vapor(m.fs.vapor_properties)
    for t in m.fs.time:
        for x in u.liquid_phase.length_domain:
            iscale.set_scaling_factor(u.velocity_liq[t, x], 20)
            iscale.set_scaling_factor(
                u.interphase_mass_transfer[t, x, "CO2"], 1 / 20)
            iscale.set_scaling_factor(
                u.interphase_mass_transfer[t, x, "H2O"], 1 / 100)
    iscale.calculate_scaling_factors(m)
    return m


def run(case: OracleCase, *, tee: bool = False) -> OracleResult:
    """Build, initialise and solve one case; extract the comparison quantities."""
    m = build(case)
    u = m.fs.unit
    u.initialize(optarg={"bound_push": 1e-6, "max_iter": 400},
                 outlvl=idaeslog.ERROR)
    with idaes.temporary_config_ctx():
        solver = get_solver()
        solver.options["bound_push"] = 1e-10
        res = solver.solve(m, tee=tee)
    ok = str(res.solver.termination_condition) == "optimal"

    # gas enters at x = 0 in IDAES's vapour domain and leaves at x = 1
    y_out = value(u.vapor_outlet.mole_frac_comp[0, "CO2"])
    f_out = value(u.vapor_outlet.flow_mol[0])
    n_in = case.gas_flow * case.y_co2
    capture = 1.0 - (f_out * y_out) / n_in

    x_co2_out = value(u.liquid_outlet.mole_frac_comp[0, "CO2"])
    x_mea_out = value(u.liquid_outlet.mole_frac_comp[0, "MEA"])
    rich = x_co2_out / x_mea_out

    profile = []
    for x in u.liquid_phase.length_domain:
        profile.append((
            float(x),
            value(u.liquid_phase.properties[0, x].temperature),
            value(u.vapor_phase.properties[0, x].temperature),
        ))
    # AXIAL CONVENTION, verified rather than assumed. Evaluating the solved
    # profile at both ends shows the VAPOUR inlet temperature at x = 0 and the
    # LIQUID inlet temperature at x = 1. Gas flows up, so x = 0 is the BOTTOM of
    # the packing and x measures height from the bottom directly.
    #
    # This was wrong on the first attempt -- the position was reported as
    # (1 - x), which mirrors it: on the marine case the oracle's bulge at 80 %
    # of the height would read as 20 %, making occs's result look like a
    # catastrophic disagreement rather than a real but explicable one.
    # (The 0.4 notes quoted "10 % instead of 92.5 %"; the 0.5 review could
    # not reproduce those figures on any committed case, so they are removed.) It is exactly the convention error that
    # docs/theory.md section 1.2 warns about, met in the wild.
    hot = max(profile, key=lambda p: p[1])

    return OracleResult(
        capture_fraction=capture,
        rich_loading=rich,
        lean_loading=case.lean_loading,
        bulge_temperature=hot[1],
        bulge_position_fraction=hot[0],
        liquid_T_out=value(u.liquid_outlet.temperature[0]),
        gas_T_out=value(u.vapor_outlet.temperature[0]),
        y_co2_out=y_out,
        profile=profile,
        solved=ok,
    )


#: The IDAES test suite's own absorber, used to prove the harness works before
#: any comparison is attempted. Large coal-plant scale.
IDAES_REFERENCE_CASE = OracleCase(
    diameter=18.0, length=21.6,
    gas_flow=19000.0, gas_T=313.15, gas_P=100000.0,
    y_co2=0.041, y_h2o=0.074, y_o2=0.122,
    liquid_flow=24000.0, liquid_T=313.15,
    x_co2=0.022, x_mea=0.11,
)


#: The marine case, matched to occs's reference rate-based absorber.
#: 28 kg/s of 30 wt% MEA at a lean loading of 0.20 is 1200.8 mol/s with
#: x_MEA = 0.1098 and x_CO2 = 0.02195 -- essentially the same liquid composition
#: as the IDAES reference case, since both are 30 wt% at alpha = 0.2.
MARINE_CASE = OracleCase(
    diameter=3.3, length=8.0,
    gas_flow=640.0, gas_T=313.15, gas_P=100825.0,
    y_co2=0.0358, y_h2o=0.0740, y_o2=0.1440,
    liquid_flow=1200.8, liquid_T=313.15,
    x_co2=0.02195, x_mea=0.1098,
    finite_elements=40,
)
