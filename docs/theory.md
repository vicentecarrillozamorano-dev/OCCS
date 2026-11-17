# OCCS theory and equation register

**Project:** ANILLO-CC, open-source simulation of on-board carbon capture and storage
**Release:** 0.6 (ship-side integration: pumps, measured exhaust, time series, Simulink maps, costs and LCA hooks; curved-line NTU) — supersedes 0.5
**Date:** 23 September 2026

---

## 0. How to read this document

The project rule is that **no equation exists only in code**. Every equation in
`src/occs` carries a tag `E<n>` in its module docstring, and every tag appears
in the register in §4 below with:

* the equation itself,
* what it means and its units,
* its **source**,
* its **validity range**, where one exists,
* the **file and function** that implements it,
* the **test** that checks it.

If you find an equation in the code without a tag, or a tag without a register
entry, that is a bug — please open an issue.

### What changed in release 0.6

Release 0.6 turns the model outward, towards the vessel and the rest of the
project, and answers two questions raised in the 23 September review.

* **E12 was an approximation, and is now refined (E12c).** The log-mean driving
  force is exact only for straight operating and equilibrium lines; over MEA
  neither is. The screening absorber now integrates `N′_OG` numerically on a
  solute-free basis with the curved equilibrium and the adiabatic temperature
  profile, and detects a pinch *inside* the column, which E12 cannot. On the
  shipped cases `N_OG` changes by less than 8 % and the height by 4–10 %.
* **How accurate is Henry's law at 6 % CO₂? (E102).** To 0.2 %: the gas
  fugacity coefficient is 0.997 and the Poynting factor 1.001, and the
  dissolved CO₂ is at a mole fraction of 3×10⁻⁵, deep in the law's own regime.
  The real uncertainty is the Henry constant *of the electrolyte solution*
  (E64), which differs from water's by ~5 % at 30 wt % and 40 °C, and which the
  calibration of E67 absorbs.
* **The 3.6 m vs 10.6 m discrepancy is explained (E116).** The lumped
  `K_G a = 5×10⁻⁴` of the screening absorber is 2.5 times the effective value
  of the rate-based column with Onda correlations (2.0×10⁻⁴). With the
  effective value, the screening height becomes 8.7 m against 10.6 m.
* **Pumps are charged (E47–E48)**: solvent and sea-water pumps, which cost
  ~2 points of net reduction on the 500 kW case.
* **Measured exhaust in a single operating point (E4b)**, **quasi-steady
  time series with a display lag (E113–E114)**, **load maps for Simulink
  (E115)**, **Anderson-accelerated cascade recycle (E39b)**, a **techno-economic
  screening layer (E120–E125)** and **screening LCA hooks (E130–E133)**, all
  with placeholder reference data flagged as such.
* **A public API** for the design column (`column_profile`, `rate_spec`,
  `solve_column`, `run_operating_points`) and a PFD generator (`occs.pfd`).

### What changed in release 0.3

The rate-based absorber. Release 0.1's transfer-unit model lumped every
resistance into one overall coefficient and had no axial coordinate at all;
release 0.3 resolves the column into finite volumes with local film resistances
in series, a reaction-enhanced liquid film bounded by the instantaneous-reaction
ceiling, a **closed water balance**, and two coupled energy balances.

The capability that follows is the one pilot validation actually tests: it
predicts the temperature bulge **and where it is** — 51 °C at 54 % of the packed
height on the reference case. Release 0.1 could estimate the magnitude of the
liquid temperature rise and structurally could not say anything about position.

Three supporting layers arrived with it, each behind its own interface so that
correlations stay swappable: `packing/` (Onda and a lumped implementation),
`transport/` (three enhancement models), and `properties/table.py` (tabulated
liquid properties, because the speciation solve is far too slow inside a
residual). The thermodynamic test harness closes the last release 0.2 item.

Two of the release 0.3 verification gates caught errors in the **tests** rather
than the model, and both were instructive — see §6.4.

### What changed in release 0.2

Two things, and both change the *kind* of statement the model can make rather
than merely its accuracy.

**1. The heat of absorption became a prediction.** Release 0.1 specified
`ΔH_abs = 85 kJ/mol` and the Gibbs–Helmholtz consistency test was therefore an
identity that established nothing. Release 0.2 replaces the anchor-fitted
correlation with a **reaction network** (§4.8) whose temperature dependence
*implies* a heat of absorption. It predicts **87 kJ/mol at low loading falling
to 69 kJ/mol near α = 0.5**, against a calorimetric 82–90 falling to 70–75. It
reproduces both the magnitude and the trend having been told neither, which is
real evidence the network is right rather than merely fitted. That comparison is
the release gate.

**2. The reboiler duty became a prediction.** Release 0.1 took a specified
specific duty, so the net CO₂ result inherited whatever the user supplied.
Release 0.2 adds the regeneration loop (§4.9), which predicts the duty *and* the
lean loading the stripper can actually deliver. On the reference case this moved
the headline net reduction from **29.6 % to 26.4 %** — and since the stripper
side is an extrapolation that makes stripping look easy, the true figure is
lower still.

The speciation model also supplies **free amine**, which no empirical VLE
correlation can, and which the rate-based model of release 0.3 needs for its
kinetics.

### Status of this release, stated plainly

Release 0.2 is still a **screening** model for the contactor. It is intended for first-pass sizing, for
exposing the marine design conflicts, and as an independent reference against
which the rate-based model of release 0.3 will be checked. It is **not**
validated for absolute performance, and three of its elements are explicitly
provisional (§5).

It also **cannot produce transients**, and that is a deliberate scope decision
rather than an omission — see §7.2.

---

## 1. Conventions

### 1.1 Units

All internal quantities are **plain SI floats**. Units are parsed and converted
**once, at the case-file boundary** (`occs.units`, `occs.case`), and never
appear inside a solver or a residual evaluation.

This is a deliberate reversal of an earlier plan to carry unit-bearing
quantities through the public API. Three reasons:

1. unit arithmetic inside an iterative solve is a pure performance cost;
2. it breaks the flat, fixed-size numeric interface that the offline Simulink
   map generator will need;
3. unit-bearing objects do not survive most automatic-differentiation and
   sparse-linear-algebra paths cleanly.

### 1.2 Sign and direction conventions

| Quantity | Convention |
|---|---|
| Axial coordinate `z` | Measured **upward** from the bottom of a column. |
| Gas molar flow `G` | Positive, flowing in `+z`. |
| Liquid molar flow `L` | Positive **magnitude**, flowing in `−z`. |
| Duties | Positive = a **requirement** (heat to be supplied, heat to be removed, power consumed). |
| Water transfer in the quench | **Positive = condensation**, negative = evaporation. |

The liquid convention matters for release 0.3 and is recorded now to prevent a
classic error. With `z` upward, gas up, and `L` a positive downward magnitude,
**both** phase balances carry the same sign:

```
d(G y_i)/dz = − a_e N_i A_c
d(L x_i)/dz = − a_e N_i A_c
```

because the liquid gains CO₂ as `z` *decreases*. The opposite sign on the
liquid equation is correct only if `L` is a signed flow in `+z`. The invariant
to test in release 0.3 is therefore

```
d(G y_i − L x_i)/dz = 0     for every component, at every node.
```

That single test catches most sign and indexing errors in counter-current
codes.

### 1.3 Enthalpy reference

Fixed **once**, in `occs.streams`, for the whole package: every species as an
**ideal gas at T_ref = 298.15 K**. Liquid water therefore carries
`−ΔH_vap(T_ref)`.

This is stated as a convention because getting it wrong — in particular
including water's latent heat inconsistently between phases — shifts a
predicted absorber temperature bulge by several kelvin, and the error is
invisible until someone compares a bulge position against pilot data.

### 1.4 Extrapolation is an error, not a warning

`occs.properties.gas.RangeWarningError` is raised when a correlation is
evaluated outside its stated validity range. Callers that genuinely want an
extrapolated value pass `strict=False`, which makes the extrapolation visible
at the call site.

The reason for an error rather than a warning: an optimiser will otherwise find
and exploit the region where a correlation is unconstrained, and the result
looks like a brilliant design.

---

## 2. Where the models live

```
src/occs/
├── constants.py        physical constants, species data, statutory C_F factors
├── units.py            unit conversion — BOUNDARY ONLY
├── streams.py          GasStream, SolventStream, the enthalpy reference (§1.3)
├── fuel.py             engine → exhaust: combustion stoichiometry      E1–E4
├── conditioning.py     quench / direct-contact cooler, blower         E21–E24
├── properties/
│   ├── gas.py               ideal gas, water, gas transport   E6–E8, E89
│   ├── mea_speciation.py    reaction-network property package  E60–E66  [0.2]
│   ├── mea_vle_screening.py release 0.1 correlation, retained    E9, E20
│   ├── table.py             tabulated liquid properties (bicubic) E101  [0.3, 0.5]
│   └── vle.py               selectable front end — use THIS
├── packing/                 packing interface + Onda          E85–E88  [0.3]
├── transport/               enhancement factor models         E92–E95  [0.3]
├── thermo_harness.py        flash, bubble point, adiabatic stage E80–E82 [0.3]
├── loop.py             stripper, reboiler, exchangers, coolers  E70–E76  [0.2]
├── capture/
│   ├── base.py              the CaptureUnit interface and CaptureResult
│   ├── absorber_ntu.py      screening solvent absorber         E10–E20
│   ├── absorber_rate.py     RATE-BASED absorber   E90–E91, E96–E100  [0.3]
│   ├── membrane_ws.py       binary single stage, reference only E30–E35
│   └── membrane_cascade.py  multicomponent cascade        E36–E39  [0.2]
├── energy.py           utilities, waste-heat credit, NET result      E40–E46
├── storage.py          liquefaction, tank sizing, voyage coupling    E50–E54
├── profile.py          engine map, design + off-design, load profile E110–E112 [0.5]
├── auxiliaries.py      solvent and sea-water pumps                  E47–E48 [0.6]
├── timeseries.py       quasi-steady time series, display lag       E113–E114 [0.6]
├── dynamics.py         loop inventories, heat lag, cold start      E140–E146 [0.7]
├── export.py           load maps for Simulink (.mat / .csv)        E115 [0.6]
├── diagnostics.py      Henry's-law check, effective K_G a          E102, E116 [0.6]
├── economics.py        CAPEX, OPEX, cost per tonne, sensitivity    E120–E125 [0.6]
├── lca.py              screening LCA, climate change               E130–E133 [0.6]
├── pfd.py              draft PFDs (SVG) from a run                  [0.6]
├── case.py             validated case-file loading (units enforced)
├── chain.py            wiring; no physics
└── reporting.py        text output; no physics
```

### 2.1 The interface is the architecture

The two capture technologies in scope share **no transport equations**. A
solvent absorber is a reactive two-phase contactor; a gas-separation membrane
is single-phase permeation driven by a partial-pressure ratio. There is no
common core to write.

What they share is the **ship**: the same exhaust upstream, the same utilities,
the same CO₂ conditioning and storage, the same reporting and the same
constraints. So the value concentrates in `capture/base.py`:

```python
class CaptureUnit:
    def solve(self, exhaust: GasStream) -> CaptureResult: ...
```

with `CaptureResult` reporting a fixed set of quantities — treated gas, CO₂
product with purity and pressure, electrical / thermal / cooling duties,
gas-side pressure drop, footprint, height, dry mass, plus `detail`, `warnings`
and `provisional`. Adding a technology means implementing that one method.

*(Had the membranes been membrane **contactors** rather than gas-separation
membranes, the picture would be different: the standard HFMC treatment is
resistance-in-series, `1/k_ov = 1/k_l + 1/k_m + H/k_g`, with the same
enhancement-factor machinery as a packed absorber, so a single rate-based core
with a pluggable contactor would have covered both. That is recorded here in
case the scope changes.)*

### 2.2 Model hierarchy

| Level | What it is | Status |
|---|---|---|
| 1 | **Screening**: overall balances, transfer-unit sizing, complete-mixing permeator | release 0.1 |
| 1b | Speciation thermodynamics and a closed solvent loop | release 0.2 |
| 2 | Thermodynamic test harness: flash, bubble point, single adiabatic stage | release 0.3 (§4.14) |
| 3 | **Rate-based** packed column: finite volumes, film transfer, reaction enhancement | release 0.3 (§4.13) |
| 4 | **Operating profile**: design at one load, rate the fixed column across the vessel's load profile | **this release** (§4.15) |

Level 2 is deliberately *not* a full equilibrium-stage column. A
non-isothermal stage column with water equilibrium and a pressure profile is
several weeks of work with almost no reuse in level 3, and its only real
purpose — debugging thermodynamics — is served by a much smaller harness.

---

## 3. Mass and energy balances

This section says exactly **what closes, how exactly, and what does not**.

### 3.1 Balances that close to machine precision

| Balance | Where | Test |
|---|---|---|
| Carbon atoms: fuel C → exhaust CO₂ | `fuel.py` E4 | `test_fuel.py::test_carbon_atoms_are_conserved` |
| Exhaust total mass = accounted fuel + air | `fuel.py` E3–E4 | `test_fuel.py::test_exhaust_mass_balance_closes` |
| Quench: all species except water unchanged | `conditioning.py` E21 | `test_conditioning.py::test_dry_component_molar_flows_are_conserved` |
| Quench water balance | `conditioning.py` E21 | `test_conditioning.py::test_water_balance_closes` |
| Quench energy balance | `conditioning.py` E22 | `test_conditioning.py::test_energy_balance_closes_independently` |
| Absorber CO₂ balance | `absorber_ntu.py` | `test_absorber.py::test_solves_and_closes_the_co2_balance` |
| Absorber loading balance, `n_MEA (α_rich − α_lean) = n_CO₂` | `absorber_ntu.py` E11 | `test_absorber.py::test_solvent_circulation_matches_the_loading_balance` |
| Membrane overall balance, `x_F = θ y + (1−θ) x` | `membrane_ws.py` E31 | `test_membrane.py::test_recovery_target_is_met_and_balances_close` |
| Cascade: every species conserved across each cross-flow stage | `membrane_cascade.py` E37 | `test_membrane_cascade.py::test_crossflow_conserves_every_species` |
| Cascade: local permeate composition sums to 1 and satisfies the flux ratio | `membrane_cascade.py` E36 | `...::test_local_permeate_satisfies_the_defining_flux_ratio` |
| **Rate-based absorber: net upward transport constant at every internal face** | `absorber_rate.py` E90–E91 | `test_absorber_rate.py::test_net_upward_transport_is_constant_across_every_face` |
| Rate-based absorber: liquid gains exactly what the gas loses | `absorber_rate.py` | `...::test_global_co2_balance_closes` |
| Rate-based absorber: closed water balance (release 0.1 treated water as inert) | `absorber_rate.py` E97 | `...::test_water_balance_is_closed_and_can_go_either_way` |
| Carbon across the **whole chain** | `chain.py` | `test_chain.py::test_carbon_closes_across_the_whole_chain` |

To make elemental closure **exact** rather than merely close, compound molar
masses in `constants.py` are **derived from atomic weights** instead of being
quoted independently. Quoting both leaves them inconsistent at the 1e-5 level:
physically irrelevant, but it destroys the ability of a mass-balance test to
detect a real 1e-5 bug later.

### 3.2 Balances that do NOT close in this release, and by how much

| Not closed | Size of the effect | Why deferred | Reported as |
|---|---|---|---|
| **Absorber water balance** in the *transfer-unit* model `absorber_ntu.py`. Water is treated as inert. | Large. The diagnostic keys `y_h2o_in` and `y_h2o_sat_at_T_out` show the gap; a warning fires above 2 mol %. In the reference case the gap is several mole per cent. | Closing it requires the coupled water/energy solve that release 0.3 provides. Closing it approximately at level 1 would hide the error rather than bound it. | `provisional` list and a warning |
| **Fuel mass**: only C, H, S are followed. | `1 − w_accounted ≈ 1 %` of fuel mass, i.e. ~0.02 % of exhaust mass at λ = 4. | Ash, fuel oxygen/nitrogen/water do not affect CO₂. | `Fuel.w_accounted`, asserted < 1e-3 of exhaust |
| **Absorber energy balance** is a lumped adiabatic temperature rise (E15), not an axial profile. | Predicts bulge *magnitude* only, with no position. | Release 0.3. | `provisional` list |
| **Membrane multicomponent balance** in the *binary* model `membrane_ws.py`. | Large: water dominates the real permeate. | **Closed in release 0.2** by `membrane_cascade.py` (§4.10); the binary model is retained only as an analytic reference. | `provisional` list and a warning |
| **Cascade overall balance** closes only to the **recycle convergence tolerance**, not to machine precision (E39). | ~1e-6 mol/s on a 640 mol/s feed at the default 1e-9 tolerance. | Inherent to a fixed-point iteration: reported stage streams come from the last sweep while the recycle estimate has advanced. | asserted at that level in `test_chain.py` |
| **Solvent loop.** The stripper is a boundary condition; reboiler duty is an input specific duty (E19). | Sets the parasitic heat, hence the net result. | Decision 4 of the project plan. | `provisional` list |

### 3.3 The energy balance that matters most

The ship-level CO₂ balance (E43) is the reason this package includes an
`energy` module at all:

```
net reduction = (CO2 captured − CO2 parasitic) / CO2 baseline
```

In the reference case, **60 % capture yields about 30 % net reduction**. A model
that reports capture fraction and stops overstates the benefit by roughly a
factor of two. The two binding constraints — available waste heat and available
electrical margin — are *ship* properties, so they are inputs
(`ShipUtilities`), and violating them produces a reported infeasibility rather
than a silent assumption.

---

## 4. Equation register

### 4.1 Engine and exhaust — `fuel.py`

| Tag | Equation | Source | Validity | Implementation |
|---|---|---|---|---|
| **E1** | `ṁ_fuel = SFOC · P_shaft` | definition | — | `engine_exhaust` |
| **E2** | `ṁ_CO₂ = C_F · ṁ_fuel` | **IMO MARPOL Annex VI / EEDI–EEXI fuel carbon factors**, `constants.CF_FUEL` (HFO 3.114, MDO/MGO 3.206, LNG 2.750 kg CO₂/kg) | statutory values | `EngineOperatingPoint.co2_statutory` |
| **E3** | `AFR = λ · AFR_stoich`; and inversely `λ = [(ṁ_exh − ṁ_fuel)/ṁ_fuel] / AFR_stoich` | mass balance | λ > 1 | `lambda_from_exhaust_flow` |
| **E4** | `n_O₂,st = n_C + n_H/4 + n_S`; products `CO₂ = n_C`, `H₂O = n_H/2 + n_air,dry y_w/(1−y_w)`, `SO₂ = n_S`, `O₂ = (λ−1) n_O₂,st`, `N₂ = λ n_O₂,st (x_N₂/x_O₂)` | standard lean combustion stoichiometry; humid intake air from 0.5, default ISO 3046-1 reference (25 °C, 100 kPa, 30 % RH) | λ > 1; argon lumped into N₂ (error < 0.1 % absolute on CO₂ mole fraction) | `exhaust_composition`, `Ambient` |
| **E4b** | measured exhaust [0.6]: the stream is taken as given; `ṁ_fuel = SFOC·P` if an SFOC is known, else `n_CO₂/n_C`; `λ = 1 + n_O₂/n_O₂,st` | mass balance | the analysis must sum to 100 % (±2 %) | `measured_operating_point` — shared by the engine map, the single-point `engine` section and the time series |

**Why the statutory `C_F` rather than a stoichiometric factor:** it keeps model
output directly comparable with CII and EEXI reporting, which is the arithmetic
the commercial and regulatory decision is actually made in. The stoichiometric
factor is computed alongside and the two are asserted to agree within 2 %
(`test_statutory_and_stoichiometric_carbon_factors_agree`); a larger gap means
the assumed elemental composition is inconsistent with the declared fuel.

### 4.2 Properties — `properties/gas.py`, `properties/mea_vle.py`

| Tag | Equation | Source | Validity | Implementation |
|---|---|---|---|---|
| **E5** | Enthalpy reference: all species as ideal gas at 298.15 K | convention, §1.3 | — | `streams.py` |
| **E6** | `ρ = P M / (R T)` | ideal gas | near-atmospheric exhaust | `gas.density`, `GasStream.density` |
| **E7** | `c_p(T) = a + bT + cT² + dT³` | **Kobe** (1949–54) as tabulated in **Çengel & Boles**, Table A-2c. *0.5 correction: through 0.4 the d term was dropped and the source was misattributed to NIST Shomate; CO₂ was 7 % low and N₂ 4 % high at 800 K. Now within 0.7 % of NIST Shomate over 500–1200 K, asserted in `test_properties.py`* | 273–1800 K, ≈1 % | `gas.cp_mol`; `gas.enthalpy_mol` is its exact analytic integral |
| **E8** | `ln(p_sat/p_c) = (T_c/T) Σ aᵢ τ^{nᵢ}`, `τ = 1 − T/T_c` | **Wagner–Pruß / IAPWS-95 saturation line**, `T_c = 647.096 K`, `p_c = 22.064 MPa` | 273.16–647.096 K, better than ~0.1 % | `gas.psat_h2o` |
| **E9** | `ln p*_CO₂ = a₀ + a₁ ln α + a₂ [−ln(1 − α/α_max)] + (ΔH_abs/R)(1/T_a − 1/T)` | **PROVISIONAL**, fitted to an explicit anchor table — see §5.1 | α ∈ [0.02, 0.58]; not validated | `mea_vle.p_co2_equilibrium` |
| **E20** | `p_MEA = x_MEA · p°_MEA(T)`, `p°` from two-point Clausius–Clapeyron on `T_b = 443.45 K` and `ΔH_vap = 49.8 kJ/mol` | MEA normal boiling point and enthalpy of vaporisation | **upper bound only** | `mea_vle.p_mea_equilibrium` |

**E8 replaced an Antoine fit**, and the reason is worth recording: the NIST
Antoine coefficient set for water returns 99.75 kPa at 373.15 K (1.6 % low) and
7.48 kPa at 313.15 K (1.4 % high). A 1.5 % error in saturation pressure feeds
straight into the quench water balance, and for marine exhaust that balance
decides whether the quench condenses or evaporates (E21) — so it is worth
getting right rather than approximating. The error was found by a test, not by
inspection.

**E20 is a loose bound.** Raoult's law on the apparent amine mole fraction
overestimates MEA volatility, because MEA–water shows negative deviation and
loading ties up free amine. The reference case reports ~780 ppm, against
~50–150 ppm typically measured without a water wash and ~1–10 ppm with one. So
treat it as an upper bound that is loose by roughly an order of magnitude, and
note that the water wash which removes most of it is **not modelled**. It says
nothing at all about **aerosol-mediated** amine emissions, which are out of
scope (§7.1).

### 4.3 Quench and blower — `conditioning.py`

| Tag | Equation | Source | Validity | Implementation |
|---|---|---|---|---|
| **E21** | `n_transfer = n_dry (r_in − r_sat)`, `r = y_w/(1−y_w)`; **positive = condensation, negative = evaporation** | dry-basis mass balance | gas leaves saturated | `quench` |
| **E22** | `Q = H_gas,in − H_gas,out − n_transfer · h_liq(T_out)`, `h_liq = h_vap − ΔH_vap` | E5 reference | — | `quench` |
| **E23** | `ΔH_vap(T) = ΔH_vap(T₁) [(T_c − T)/(T_c − T₁)]^0.38` | **Watson correlation**; `T_c = 647.096 K` (IAPWS), `ΔH_vap(298.15 K) = 43.99 kJ/mol` (NIST) | below `T_c` | `dhvap_h2o` |
| **E24** | `W = V̇ ΔP / η` | incompressible fan law | `ΔP ≪ P`, true for tens of mbar | `blower_power` |

#### The marine result hiding in E21

A large turbocharged marine engine runs at **λ ≈ 4**, which dilutes the
combustion water to only ~2.7 mol % and puts the exhaust **dew point near
23 °C — below a typical quench outlet temperature**. A seawater direct-contact
cooler therefore **adds** water to the gas rather than removing it, reversing
the sign of the water balance relative to a coal plant, where the flue gas
arrives saturated and the quench is a condenser. The evaporating water also
does a substantial share of the cooling, so the external cooling duty is below
the sensible value.

In the reference case this is ~2 000 kg/h of make-up water the contact loop
must supply, and it dilutes the absorber feed from 3.76 to 3.58 vol % CO₂.
Pinned by `test_conditioning.py::test_dry_marine_exhaust_evaporates_rather_than_condenses`
and `test_chain.py::test_marine_quench_is_evaporative`.

### 4.4 Screening absorber — `capture/absorber_ntu.py`

| Tag | Equation | Source | Validity | Implementation |
|---|---|---|---|---|
| **E10** | Solvent from mass flow, wt % MEA (CO₂-free basis) and loading | convention | — | `streams.solvent_from_spec` |
| **E11** | `α_pinch = α_eq(p_CO₂,in, T_L,out)`; `α_rich = α_lean + f (α_pinch − α_lean)`; `n_MEA = n_CO₂,cap/(α_rich − α_lean)` | equilibrium pinch | `f ∈ (0,1]` | `_rich_loading_and_solvent` |
| **E12** | `Δy₁ = y_in − y*(α_rich,T_L,out)`; `Δy₂ = y_out − y*(α_lean,T_L,in)`; `Δy_lm = (Δy₁−Δy₂)/ln(Δy₁/Δy₂)`; `N_OG = (y_in − y_out)/Δy_lm` | **log-mean driving force**; equivalent to **Colburn (1939)** / **Kremser (1930)** when `y* = m x` | straight operating and equilibrium lines | `n_og_logmean` |
| **E12b** | `A = L/(m G)` | Kremser absorption factor | **diagnostic only** — see below | reported in `detail` |
| **E12c** | [0.6] `Z = H′_OG N′_OG`, `H′_OG = G′_m/(K_G a P)`, `N′_OG = ∫_{y_out}^{y_in} dy / [(1−y)² (y − y*(α(y), T(α)))]`, operating line `α(y) = α_lean + (G′/n_MEA)(Y − Y_out)`, `T(α)` linear in absorbed CO₂ (the E15 profile) | exact CO₂ balance on a solute-free basis; replaces E12 as the default (`ntu_method = "integral"`) | reduces to E12 for straight dilute lines (test); detects interior pinches | `n_og_integral` |
| **E13** | `H_OG = G_m/(K_G a · P)` | definition of a transfer unit | `K_G a` lumped | `solve` |
| **E14** | `Z = H_OG · N_OG` | definition | — | `solve` |
| **E15** | `ΔT_L = n_CO₂,abs ΔH_abs/(ṁ_L c_p,L)` | adiabatic liquid energy balance | magnitude only, no position | `_rich_loading_and_solvent` |
| **E16** | `ΔP/Z = c₁ F^{c₂}`, `F = u_s √ρ_G` | packing data **supplied per case** | packing-specific | `PackingSpec.dp_per_metre` |
| **E17** | `flood fraction = F/F_max` | packing capacity | packing-specific | `solve` |
| **E18** | `D = max(D_ΔP, D_flood)`, where `c₁F(D)^{c₂}Z(D) = ΔP_allow` and `A_c ≥ V̇√ρ_G/F_design` | design logic | — | `solve` |
| **E19** | `Q_reb = q_spec · ṁ_CO₂,cap` | **INPUT**, stripper boundary condition | not a prediction | `solve` |

#### Two corrections worth recording

**E12 is not Colburn's formula, and it must not be.** Colburn's expression
implicitly places the equilibrium line **through the origin**, `y* = m x`. Over
loaded MEA it does not: the lean solvent already exerts a finite CO₂
back-pressure, so the secant between the lean and rich states is *affine*,
`y* = m x + b`. Using the Colburn form with that secant's slope wrongly reports
a thermodynamic pinch — it did, on the first run of the reference case. The
log-mean form is the general one and is what the code uses. The two agree
exactly in the `y* = m x` limit, which is the analytic verification case
(§6.1).

**`A > 1` is not a feasibility criterion here.** It is the Kremser criterion,
and it too assumes an equilibrium line through the origin. With straight
operating and equilibrium lines the driving force is *linear in x*, so
positivity at both ends — which `n_og_logmean` already checks — guarantees
positivity throughout. `A < 1` merely means the driving force narrows towards
the bottom: workable, but sensitive. So `A` is reported and warned on, never
enforced. Pinned by
`test_absorber.py::test_absorption_factor_below_one_is_feasible_at_modest_capture`.

**E18 needs both constraints.** A short column can satisfy a tight pressure-drop
budget while still running well above flood, because `ΔP` is a per-metre
gradient times a height and the height *shrinks* as the diameter grows. In the
reference case the first implementation returned a 2.46 m column at **127 % of
flood**. Reporting *which* constraint binds is genuinely useful: it says
whether the design is limited by the engine's backpressure allowance or by
packing hydraulics, and those have different fixes. In the reference case
hydraulics bind, and only 417 Pa of the 1 800 Pa allowance is used.

### 4.5 Screening membrane — `capture/membrane_ws.py`

| Tag | Equation | Source | Validity | Implementation |
|---|---|---|---|---|
| **E30** | `y/(1−y) = α (x − y/r)/[(1−x) − (1−y)/r]`, giving `a y² + b y + c = 0` with `a = (1−α)/r`, `b = (1−x) + αx + (α−1)/r`, `c = −αx` | **Weller & Steiner (1950)**, complete mixing | binary; complete mixing is the most conservative module flow pattern | `permeate_composition` |
| **E31** | `x_F = θ y + (1−θ) x` | overall balance | — | `solve` |
| **E32** | `R = θ y / x_F` | definition of recovery | — | `solve` |
| **E33** | `A = θ F y / [Q_A (p_h x − p_l y)]` | permeation rate, complete mixing | requires `p_h x > p_l y` | `solve` |
| **E34** | `W = (n R T/η)(γ/(γ−1))[(P₂/P₁)^{(γ−1)/γ} − 1]` | isentropic compression, ideal gas | — | `compression_work` |
| **E35** | Binary reduction: CO₂ versus one lumped slow species | screening simplification | **water not tracked** — see §3.2 | throughout |

The roots of E30 are computed in the **numerically stable factored form**
(`q = −½[b + sgn(b)√Δ]`, roots `c/q` and `q/a`). The naive quadratic formula
loses six significant figures as `a → 0`, which is precisely the large-pressure-ratio
limit used as the analytic verification case (§6.1). Unit conversion:
`1 GPU = 3.348e-10 mol/(m² s Pa)`.

### 4.6 Ship energy and CO₂ — `energy.py`

| Tag | Equation | Source | Implementation |
|---|---|---|---|
| **E40** | `ṁ_fuel,e = SFOC_gen · P_el` | definition | `account` |
| **E41** | `ṁ_fuel,q = Q/(LHV · η_boiler)` | definition | `account` |
| **E42** | `ṁ_CO₂,par = C_F (ṁ_fuel,e + ṁ_fuel,q)` | E2 factors | `account` |
| **E43** | `η_net = (ṁ_CO₂,cap − ṁ_CO₂,par)/ṁ_CO₂,base` | definition | `account` |
| **E44** | `ṁ_steam = Q/Δh_steam` | definition | `account` |
| **E45** | `penalty = (ṁ_fuel,e LHV_aux + ṁ_fuel,q LHV_boiler)/(ṁ_fuel,prop LHV_prop)` — energy basis from 0.5 (was a mass ratio of different fuels) | definition | `account` |
| **E46** | waste-heat credit: `Q_wh = min(ṁ_steam,spare Δh_steam, n_exh [h(T_exh) − h(T_econ,min)], Q)`; only `Q − Q_wh` burns boiler fuel. `waste_heat_credit = false` reproduces the MARAD/META accounting, which charges all heat to fuel | [0.5]; `T_econ,min` (default 170 °C) is the acid-dew-point limit | `account`, `exhaust_waste_heat` |

### 4.6b Pumps — `auxiliaries.py`  [0.6]

| Tag | Equation | Source | Implementation |
|---|---|---|---|
| **E47** | solvent pumps `W = (ṁ_L/ρ_L) ΔP/η`; rich `ΔP = (P_strip − P_abs) + ρ_L g H_lift + ΔP_line`; lean `ΔP = max(ρ_L g H_abs + ΔP_line − (P_strip − P_abs), ΔP_line)` | incompressible liquid | `solvent_pumps` |
| **E48** | sea water `V̇ = Q_cool/(ρ_sw c_p,sw ΔT_cw)`, `W = V̇ ΔP_cw/η` on every cooling duty booked (quench, lean cooler, condenser, aftercoolers) | definition | `cooling_water` |

Defaults (case section `auxiliaries`): η = 0.65 solvent, 0.70 sea water;
`ΔP_line` = 1 bar; `H_lift` = the absorber height; ΔT_cw = 10 K; ΔP_cw = 2.5
bar. They are representative engineering values, not data for a named
vessel. On the 500 kW case the pumps draw 4.4 kW (8 % of the plant's
electrical demand) and lower the profile net reduction from 60.7 to 58.9 %.

### 4.7 Storage — `storage.py`

| Tag | Equation | Source | Implementation |
|---|---|---|---|
| **E50** | `P_liq = w_spec · ṁ_CO₂` | specific power input | `size_storage` |
| **E51** | `m_voyage = ṁ_CO₂ · t_voyage · availability` | definition | `size_storage` |
| **E52** | `V_liq = m_voyage/ρ_liq` | definition; `ρ_liq` is an **input** because it depends strongly on the storage condition | `size_storage` |
| **E53** | `V_tank = V_liq/fill_limit` | definition | `size_storage` |
| **E54** | added mass = contents + tank + system dry mass | deadweight penalty at constant draught | `size_storage` |
| **E55** | CO₂ saturation pressure and saturated-liquid density, tabulated −50…30 °C, linear in T; outside is an error | Span & Wagner (1996) reference EOS as tabulated in the NIST Chemistry WebBook | `co2_saturation` [0.8] |
| **E56** | compression work, n intercooled stages of equal ratio `r ≤ r_max`: `w = n k/(k−1) R T_ic/M (r^((k−1)/k) − 1)/η_is`, k = 1.28 | ideal-gas polytropic stage (e.g. Seider et al. 2017, ch. 9); conservative near saturation | `compression_work` [0.8] |
| **E57** | tank steel per m³, thin-walled cylinder with heads: `m/V = f_h ρ_s 2 P_design/S_allow` | Barlow hoop-stress formula; `S_allow`, `f_h` PLACEHOLDER | `vessel_mass_per_volume` [0.8] |
| **E58** | CO₂ gas density at (T, P), Peng–Robinson | Peng & Robinson (1976); Tc, Pc, ω of CO₂ | `co2_gas_density` [0.8] |

**Storage modes [0.8].** `storage.mode` = `refrigerated` (default; −49 °C,
7 bar; specific power and density are inputs, as through 0.7), `pressurised`
(compressed from the stripper pressure to 1.05 × P_sat at the sea-water
condensing temperature, E55–E56, stored at a filling density of 667 kg/m³ in a
tank designed for 1.5 P_c when it can warm past 31 °C, E57) or `compressed_gas`
(E56 to `storage_P`, density E58). Small vessels that offload daily can trade a
refrigeration plant for compression power and tank steel; the tug study
(`examples/tug_study.py`) quantifies the trade.

### 4.8 Speciation property package — `properties/mea_speciation.py`  [0.2]

| Tag | Equation | Source | Validity | Implementation |
|---|---|---|---|---|
| **E60** | `ln K = A + B/T + C ln T + D T`, **mole-fraction basis**, for: carbamate reversion `MEACOO⁻ + H₂O ⇌ MEA + HCO₃⁻`; CO₂ hydration `CO₂ + 2H₂O ⇌ HCO₃⁻ + H₃O⁺`; bicarbonate dissociation; MEA protonation `MEAH⁺ + H₂O ⇌ MEA + H₃O⁺`; water dissociation | **Austgen (1989)**, as tabulated by **Freguia (2002)**, Table 2.1 | 293–403 K; ideal activities | `ln_k` |
| **E61** | Eight species, eight equations: five equilibria plus total amine, total CO₂ and electroneutrality. Residuals written as log-ratios for the equilibria and normalised ratios for the balances | — | — | `speciate` |
| **E62** | `p*_CO₂ = H_CO₂(T) · x_CO₂` on the **free molecular** CO₂ | same table | — | `p_co2_equilibrium` |
| **E63** | `ΔH_abs = −R · d(ln p*_CO₂)/d(1/T)` at fixed loading — **a prediction** | Gibbs–Helmholtz | — | `dh_absorption` |
| **E64** | N₂O analogy. For aqueous MEA [0.5]: `ln H = w_M ln H_CO₂,MEA + w_W ln H_CO₂,W + w_M w_W (c₁ + c₂t + c₃t² + c₄w_W)`, `H_CO₂,MEA = H_N₂O,MEA H_CO₂,W/H_N₂O,W`, Pa·m³/mol; plain analogy `H_CO₂,sol/H_N₂O,sol = H_CO₂,w/H_N₂O,w` with Versteeg & van Swaaij water values for a measured N₂O solubility | **Jiru, Eimer & Wenjuan (2012)**, coefficients as in IDAES `MEA_solvent.N2OAnalogy` (BSD-3, notice in THIRD_PARTY_NOTICES.md; agrees with IDAES to 7×10⁻⁵ over dataset D1); **Versteeg & van Swaaij (1988)**; **Clarke (1964)** | 20–40 wt %, 40–120 °C. *Through 0.4 the absorber used the water value (≈4 % low at 40 °C)* | `henry_co2_solution` |
| **E65** | `D_CO₂,w = 2.35×10⁻⁶ exp(−2119/T)` m²/s; `D_sol = D_w (μ_w/μ_sol)^0.8` | **Versteeg & van Swaaij (1988)**; modified Stokes–Einstein | for release 0.3 | `diffusivity_co2_water`, `diffusivity_co2_solution` |
| **E66** | `log₁₀ k₂ = 10.99 − 2152/T`, k₂ in m³/(kmol·s) | **Hikita et al. (1977)** | for release 0.3 | `k2_mea` |
| **E67** | `δ_ln K(T) = a + b (1000/T − 1000/T_ref)`, added to `ln K` of carbamate reversion and MEA protonation. `T_ref = 313.15 K`; `a` is an entropy/activity correction, `b` an enthalpy one | calibrated against the **measured** p\*<sub>CO₂</sub> of datasets **D4–D5** (Aronu et al. 2011; Jou et al. 1995) since 0.7; against the IDAES surface D1 in 0.4–0.6 | 313–393 K, loading 0.10–0.50, **30 wt % MEA** (other strengths carry a bias, §6.9) | `calibration`, `fit_offsets`, `calibration_target` |
| **E68** | `ΔH_abs(T) = c₀ + c₁ t + c₂ t²`, `t = (T − 313.15 K)/80 K`, independent of loading on the plateau branch; points below 80 % of their isotherm median (carbamate saturation) excluded | fitted to the calorimetry of **Kim & Svendsen (2007)**, dataset D6 [0.7] | 313–393 K (up to 398 K in the loop, with a warning), loading 0.04–0.44, 30 wt % measured; 28–32 wt % admitted as an assumption | `mea_calorimetry.dh_absorption`, `fit` |

#### Three transcription checks that were run, not assumed

Published coefficient tables are the easiest place in a model like this to
introduce a silent error, so each set was verified against something
independent before being trusted.

1. **The equilibrium constants are on a mole-fraction basis.** At 298.15 K the
   tabulated CO₂-hydration constant gives `K = 7.9×10⁻⁹`, which is the
   molarity-basis `K_a1 = 4.45×10⁻⁷` divided by the 55.5 mol/L molar density of
   water; and water dissociation gives `3.7×10⁻¹⁸`, which is `10⁻¹⁴/55.5²`.
   Both confirm the basis.
2. **Henry's constant is per mole fraction.** It returns `1.68×10⁸ Pa` at
   298.15 K against `1.64×10⁸ Pa` from the measured solubility of CO₂ in water
   (0.0339 mol/L at 1 bar, i.e. `x = 6.1×10⁻⁴`).
3. **The diffusivity exponent is negative.** One secondary source prints
   `exp(+2119/T)`, which would make diffusivity *fall* with temperature and give
   `2.9×10⁻³ m²/s` at 298 K. The negative sign reproduces `1.92×10⁻⁹ m²/s`,
   the accepted value. The sign is asserted in the tests.

#### Calibration  [rewritten in 0.4]

Exactly **two** constants are calibrated — the offsets added to `ln K` for
carbamate reversion and MEA protonation, the two amine-specific reactions. The
carbonate, water and Henry chemistry is taken as published. This is the
**Kent & Eisenberg (1976)** approach: a thermodynamically structured network in
which a small number of amine constants absorb the activity coefficients an
ideal-solution model omits.

Release 0.4 changed both the **form** of the offsets and the **target** they
are fitted to.

**Form (E67).** Each offset is now `a + b(1000/T − 1000/T_ref)` rather than a
constant. A constant offset is an entropy/activity correction; the `1/T` term
is an enthalpy correction, and without it every stripper-side result was an
extrapolation from a fit made at one temperature.

| | release 0.3 | release 0.4 |
|---|---|---|
| `δ_carbamate` | `4.3261` (constant) | `1.3869 + 0.0082 u` |
| `δ_protonation` | `0.5638` (constant) | `0.1049 + 0.8545 u` |
| fitted at | 313.15 K, 30 wt %, 5 points | 313–393 K, 20–40 wt %, **243 points** |
| rms ln-residual | 0.104 | **0.0561** |
| worst point | 20 % (of 5) | 30 % (at 40 wt %, 120 °C, α = 0.5) |

with `u = 1000/T − 1000/313.15`.

**Target.** Through 0.3 the target was five order-of-magnitude anchor values
invented in release 0.1; the data file said so and called replacing them the
highest-value outstanding task. It was understated. §6.5 shows that those
anchors were the dominant error in the entire simulator.

The new target is dataset **D1** — the CO₂ solubility surface of the IDAES
`MEA_solvent` property package, extracted by
`validation/reference/extract_idaes_vle.py` and committed to
`validation/data/idaes_mea_vle.json`. **It is a model, not experimental data**,
and `validation/datasets.md` states its provenance, the three checks applied
before adopting it, and the circularity it introduces into §6.5.

#### What the recalibration changed, in numbers

Both of the errors below were *predicted in direction* by the release 0.3
documentation and *wrong in magnitude* by more than an order of magnitude.

**Absorber, at 40 °C and 30 wt %:**

| α | release 0.3 | release 0.4 | D1 target |
|---|---|---|---|
| 0.20 | 185 Pa | 7.83 Pa | 7.73 Pa |
| 0.35 | 1443 Pa | 91.6 Pa | 90.2 Pa |
| 0.45 | 5250 Pa | 947 Pa | 919 Pa |

At a lean loading of 0.20 the old model put the equilibrium back-pressure at
185 Pa. A marine exhaust at 3.6 kPa needs an outlet below 83 Pa for 98 %
capture, so **98 % capture was thermodynamically impossible** in release 0.3 —
no amount of packing or transfer area could have reached it. That is the pinch
§6.5 measures.

**Stripper, at 120 °C and 30 wt %:**

| α | release 0.3 | release 0.4 | D1 target |
|---|---|---|---|
| 0.20 | 166 kPa | 7.18 kPa | 6.90 kPa |
| 0.30 | 501 kPa | 33.1 kPa | 31.7 kPa |

A factor of 23, not the factor of 2–3 the 0.3 note estimated. The consequence
was a predicted lean loading of **0.068** at 1.9 bar and 120 °C, which no MEA
plant achieves; release 0.4 gives **0.24**, which is the range they do achieve.
`test_loop.py::test_regeneration_needs_a_hot_reboiler_and_the_model_says_so`
asserts both that number and its counterpart — that a 100 °C reboiler at the
same pressure barely strips at all — because the first assertion alone would
also pass on a model that simply strips badly everywhere.

#### The independent check the fit did not get to choose

ΔH_abs is a **prediction** of this model (E63), not an input, and it was not
part of the objective. But the `b` coefficients of E67 feed straight into it:
`d ln K/d(1/T)` is an enthalpy. A fit that bought its accuracy by distorting
the reaction enthalpies would therefore show up here, and this is the reason to
look.

| | low loading | α = 0.5 | calorimetry |
|---|---|---|---|
| release 0.3 | 87 kJ/mol | 69 kJ/mol | 82–90 / 65–80 |
| release 0.4 | **82–85 kJ/mol** | 62 kJ/mol | 82–90 / 65–80 |

The low-loading value moved *into* the calorimetric band and the falling trend
survived. The α = 0.5 value is now marginally **below** the reported band, by
about 3 kJ/mol, and that is recorded rather than explained away.

A second, cheaper version of the same check: regressing `ln p*` against `1/T`
across the whole D1 surface at 30 wt %, with a free intercept per loading,
gives a best single constant of **82.5 kJ/mol** — again inside the calorimetric
band, from a calculation told nothing about calorimetry. That number is what
the screening correlation now uses.

#### What is still true after recalibration

* **The activities are still ideal.** `δ_carbamate` fell from a factor of 76 on
  K to a factor of 4.0 — much more like the size of correction an ideal model
  should need, and itself evidence that the old target rather than the model
  structure was the problem. But it is not zero, and the computed **speciation
  is still approximate even where the partial pressure fits well**. Species
  concentrations must not be presented as though measured.
* **The target is a model.** Agreement with D1 is consistency, not validation.
  Replacing D1 with the measured isotherms of **Aronu et al. (2011)** —
  15/30/45/60 mass %, 40–120 °C — is a single-file change and is now the
  highest-value outstanding item in the project.

### 4.9 Solvent regeneration loop — `loop.py`  [0.2]

| Tag | Equation | Source | Implementation |
|---|---|---|---|
| **E70** | `p_H₂O = x_H₂O · p_sat,H₂O(T_reb)` (Raoult, γ = 1); `p_CO₂,reb = P_strip − p_H₂O`; lean loading is the equilibrium loading at that partial pressure. A damped fixed point, since `x_H₂O` depends on the loading | reboiler equilibrium | `achievable_lean_loading`, `water_partial_pressure` |
| **E71** | net sensible duty `= ṁ_L c_p ΔT_approach` | counter-current cross exchanger with matched flows | `solve_loop` |
| **E72** | `n_H₂O/n_CO₂ = p_H₂O(T_top)/p_CO₂,top`, at the **top of the packing** | stripping-steam demand | `solve_loop` |
| **E73** | `Q_reb = ṁ_L c_p ΔT_approach + n_CO₂ ΔH_abs + n_H₂O ΔH_vap + n_H₂O c_p,w (T_top − T_cond)` | sensible, desorption, stripping steam and (from 0.5) reflux reheating; ΔH_abs of the desorption term from E68 (calorimetry, default from 0.7) or E63 (`stripper.dh_desorption = "gibbs_helmholtz"`) | `solve_loop` |
| **E74** | `q = Q_reb / ṁ_CO₂` — the GJ/t figure the literature quotes, now **predicted** | definition | `LoopResult.specific_duty_gj_per_t` |
| **E75** | condenser duty `= n_H₂O ΔH_vap(T_cond) + (n_CO₂ c_p,CO₂ + n_H₂O c_p,H₂O)(T_top − T_cond)` | overhead water returned as reflux; vapour sensible term from 0.5 | `solve_loop` |
| **E76** | lean-cooler duty `= ṁ_L c_p (T_rich + ΔT_approach − T_lean,in)` — the balanced cross exchanger returns lean solvent at `T_rich + ΔT` | [0.5]; replaces the absorber "cooling duty" that matched no equipment | `solve_loop` |

#### Two errors this model made first, both caught by running it

**Pure-water vapour pressure instead of Raoult's law (E70).** With pure water,
a 120 °C reboiler is impossible at 1.9 bar, because water boils at 1.99 bar
there — and the model duly refused the case. The reboiler holds an *aqueous
solution* with `x_H₂O ≈ 0.85`, giving `p_H₂O ≈ 1.74 bar` and leaving room for
CO₂. Because `x_H₂O` comes from the speciation, E70 has to be iterated.

**Condenser temperature instead of the packing top (E72).** Evaluating the
overhead water at the condenser gave `n_H₂O/n_CO₂ = 0.04` against a realistic
1–2, understating the stripping steam by more than an order of magnitude and the
whole duty by about a third. The condenser sets how much water is *knocked out*
afterwards, not how much leaves the packing.

With both corrected, the predicted breakdown is **27 % sensible, 47 %
desorption, 26 % stripping steam** with an overhead ratio of 1.30, and a
specific duty of **4.36 GJ/t** on the reference case — against 3.5–4.0 GJ/t
reported for 30 wt % MEA.

*(Release 0.4 note: these are the post-recalibration numbers. Before it, the
same case gave 4.24 GJ/t — but from a lean loading of 0.068, which is not a
lean loading any MEA plant reaches, so the agreement was coincidental. It now
gives 4.36 GJ/t from a lean loading of 0.240. A duty that is right for the
wrong reason is worth less than one that is slightly higher for the right
one.)*

#### The achievability check release 0.1 could not do

Lean loading is now an **output** of the reboiler temperature and stripper
pressure. If a user supplies one anyway, it is compared against the achievable
value and a warning is raised. That closes the failure mode the plan review
identified: release 0.1 would accept a lean loading no realistic reboiler could
deliver, and every downstream sizing result silently inherited it.

#### Honest note on the coupling

In this short-cut model the achievable lean loading depends only on the reboiler
temperature and the stripper pressure, **not** on the absorber, so the
absorber–loop fixed point converges in one iteration and `loop_iterations`
normally reads 1. The coupling becomes genuinely simultaneous once the reboiler
duty is limited by the steam the ship can raise — at present that limit is
*reported* as an infeasibility by `energy.account` rather than fed back, and
closing that feedback is a release 0.3 task. It is also what would produce the
classic interior optimum in lean loading, which a fixed-circulation sweep does
not show.

### 4.10 Multicomponent membrane cascade — `capture/membrane_cascade.py`  [0.2]

| Tag | Equation | Source | Implementation |
|---|---|---|---|
| **E36** | `y_i = Q_i p_h x_i/(θ + Q_i p_l)` with closure `Σ_i Q_i p_h x_i/(θ + Q_i p_l) = 1` | multicomponent permeation | `local_permeate` |
| **E37** | `dn_i/dA = −J_i`, `J_i = Q_i(p_h x_i − p_l y_i)`, integrated over the stage area | cross-flow permeator, after **Shindo et al. (1985)**, generalised to multicomponent | `crossflow_stage` |
| **E38** | water knockout AFTER compression: condense at `T_cw` to `y_sat = p_sat(T_cw)/p_h` (free); drying below that is chilled to the dew point and charged `Q_chill/COP`. Applied to the compressed feed as well (aftercooler) | [0.5]: through 0.4 the knockout sat at the permeate pressure with no energy charged, and the stage-1 feed was 3× supersaturated | `dry_after_compression`, `knock_out_water` |
| **E39** | cascade with stage-*n* retentate recycled to stage-*(n−1)*, as a fixed point at **fixed area** | — | `_run_cascade` |
| **E39b** | [0.6] Anderson acceleration of that fixed point, depth 5: `x_{k+1} = x_k + β f_k − (ΔX_k + β ΔF_k) γ_k`, `γ_k = argmin ‖f_k − ΔF_k γ‖`, `f = G(x) − x`; damped Picard as fallback and as the 0.5 behaviour | tear-stream acceleration as in flowsheet simulators | same fixed point as Picard (test, 1e-6) in 16 instead of 274 sweeps; converges at selectivity 100–200 where Picard did not | `_run_cascade`, `recycle_accelerator` |

#### Why binary was not merely less accurate

Release 0.1's binary model lumped everything except CO₂ into one slow species.
On marine exhaust that does not lose accuracy so much as describe a different
device. The quenched feed is saturated — about 7 mol % water — and water is the
**fastest** species through most polymeric membranes, typically ten times faster
than CO₂. The multicomponent model shows the first-stage permeate is **~21 mol %
water against ~21 mol % CO₂**, and in the un-recycled limit 66–77 % water. The
first stage is largely a **dehydrator**.

That is also why the cascade works at all: knocking the water out between stages
(E38) is nearly free, because the stream is being compressed anyway, and it lets
the following stage enrich CO₂ rather than water. `test_membrane_cascade.py::test_interstage_drying_is_what_makes_the_cascade_work`
pins this.

#### Three numerical traps, all met while building this

**The flux-sum residual has a trivial root.** Solving
`θ = Σ_i Q_i(p_h x_i − p_l y_i(θ))` fails because `θ = 0` satisfies it
identically, so bracketing collapses as the retentate depletes. Using the
composition closure `Σ y_i = 1` instead gives a function that is strictly
decreasing in `θ` with a unique positive root.

**Fixing stage cuts while recycling does not converge.** Recycled retentate
enlarges stage 1's feed; a *fixed cut* enlarges its permeate in proportion,
which enlarges the next stage's feed and hence the retentate returning. The
loop is non-contracting. The fix is physical as well as numerical: **size the
areas first, then hold the areas fixed** and let the stage cuts fall out, which
is what a real cascade does. Damping-independence of the converged answer is
asserted, so a "converged" result cannot be an artefact of the iteration.

**Bisection in the innermost loop is unaffordable.** E36 is evaluated at every
step of every module integration, of every stage, of every recycle sweep. The
closure is smooth and strictly decreasing with an analytic derivative
`g′(θ) = −Σ_i Q_i p_h x_i/(θ + Q_i p_l)²`, so a safeguarded Newton converges in
a handful of steps where bisection needs forty. Making that change sped the
cascade up by roughly an order of magnitude **with identical results to six
figures** — which is itself a useful check that the numerics were not doing the
physics.

#### Results, and the conclusion they force

Reference feed, 3.58 vol % CO₂ after the quench, three stages, `p_h/p_l = 15`:

| Stage-1 cut | Recovery | Purity | Area | Specific energy |
|---|---|---|---|---|
| 0.25 | 70 % | **98.1 %** | 13 200 m² | 2 200 kWh/t |
| 0.40 | 95 % | 86.7 % | 27 900 m² | 2 010 kWh/t |
| 0.55 | 99 % | 69.2 % | 44 300 m² | 2 450 kWh/t |

**The release 0.2 purity gate is met**: three stages reach 96–98 % CO₂, against
16 % for the binary single stage.

But the ship-level conclusion is the opposite of encouraging, and it is the
point of having built this:

| Technology | Capture | **Net CO₂** | Electrical |
|---|---|---|---|
| Solvent absorber | 60 % | **+30.5 %** | 536 kW |
| Membrane, binary single stage | 60 % | −12.9 % | 4 017 kW |
| **Membrane cascade (multicomponent)** | 80 % | **−44.0 %** | 6 883 kW |

**Modelling the membrane properly makes it look worse, not better.** Reaching
liquefaction purity costs interstage recompression, and the feed compressor works
on the entire exhaust while only 3.6 mol % of it is the target. The single-stage
binary model flattered the technology by never reaching a usable product.

The structural reason is concentration, not engineering: the same cascade at
equal recovery on a 12 vol % feed needs **834 kWh/t against 1 901** at 3.6 vol % (0.5 figures; 0.2 gave 803 against 1 787 before drying after compression was charged).
So a gas-separation membrane becomes interesting for OCCS only if the CO₂ is
concentrated first — exhaust gas recirculation, or a different combustion
arrangement — not by improving the membrane. That is a result worth publishing
and it is pinned by
`test_chain.py` and `test_membrane_cascade.py::test_richer_feed_is_dramatically_easier_at_equal_recovery`.

One caution on tuning: **specify a cascade by recovery, not by stage cut.** Once
a stage's feed is nearly pure CO₂ there is nothing left to enrich, so that
stage's recovery collapses towards its cut. Holding cuts fixed while enriching
the feed therefore *lowers* overall recovery even as purity rises — which is how
a comparison at equal stage cut can reverse the apparent conclusion above.

### 4.11 Packing transfer and hydraulics — `packing/`  [0.3]

| Tag | Equation | Source | Implementation |
|---|---|---|---|
| **E85** | `a_w/a_t = 1 − exp[−1.45 (σ_c/σ_L)^0.75 Re_L^0.1 Fr_L^−0.05 We_L^0.2]` | **Onda, Takeuchi & Okumoto (1968)**, *J. Chem. Eng. Japan* **1**(1) 56 | `OndaPacking.transfer` |
| **E86** | `k_L (ρ_L/(μ_L g))^{1/3} = 0.0051 (ρ_L u_L/(a_w μ_L))^{2/3} Sc_L^{−1/2} (a_t d_p)^{0.4}` | same | `OndaPacking.transfer` |
| **E87** | `k_G R T/(a_t D_G) = C (ρ_G u_G/(a_t μ_G))^{0.7} Sc_G^{1/3} (a_t d_p)^{−2}`, `C` = 5.23 for `d_p ≥ 15 mm`, 2.0 below | same | `OndaPacking.transfer` |
| **E88** | `h_T = k_G R T ρ_G c_p,G (Sc_G/Pr_G)^{2/3}` | Chilton–Colburn analogy | `OndaPacking.transfer` |
| **E89** | `D_AB = 1.43×10⁻⁷ T^{1.75}/(P_bar M_AB^{0.5} (V_A^{1/3}+V_B^{1/3})²)`, Wilke's rule for the mixture | **Fuller–Schettler–Giddings** | `gas.diffusivity_binary`, `gas.diffusivity_in_mixture` |

Two details in these that are easy to get wrong, and are called out in the code
because getting them wrong is silent:

* **σ_c is the critical surface tension of the packing MATERIAL**, not of the
  liquid. Values for ceramic, steel, carbon, glass and the common plastics are
  tabulated in `packing/onda.py`.
* **the liquid Reynolds number in E86 uses the WETTED area `a_w` from E85**, not
  the total area `a_t`. Using `a_t` inflates `k_L`.

Stated accuracies are about ±20 % for `k_L` and ±30 % for `k_G`. These are
**random packing** correlations; applying them to structured packing is an
extrapolation, and `OndaPacking` records a warning in its diagnostics when the
geometry is flagged structured.

`LumpedPacking` is the second implementation: coefficients supplied directly,
no correlation and no invented data. It exists so the rate-based model can be
compared against release 0.1 on equal terms, and so the analytic limit of §6.4
can be reached without a correlation in the way. One warning in its docstring
earned its place: **`kga` is the gas-film product `k_G a_e`, not the overall
`K_G a_e`**. Confusing the two produced a wrong reference value in the analytic
verification test.

### 4.12 Reaction enhancement — `transport/enhancement.py`  [0.3]

| Tag | Equation | Source | Implementation |
|---|---|---|---|
| **E92** | `Ha = sqrt(k₂ C_MEA,free D_CO₂)/k_L` | Hatta number | `hatta` |
| **E93** | `E_∞ = 1 + (D_MEA C_MEA,free)/(ν D_CO₂ C_CO₂,i)`, `ν = 2` for carbamate | instantaneous-reaction ceiling | `e_infinity` |
| **E94** | `E = Ha/tanh(Ha)` | pseudo-first-order | `PseudoFirstOrderEnhancement` |
| **E95** | `E = −Ha²/(2(E_∞−1)) + sqrt(Ha⁴/(4(E_∞−1)²) + E_∞Ha²/(E_∞−1) + 1)` | **DeCoursey (1974)** | `DeCourseyEnhancement` — **the default** |

`E_∞` is the hard ceiling set by how fast free amine can **diffuse** to the
interface, and it is what pseudo-first-order ignores. The review predicted this
would bind at marine conditions, because the column runs at high rich loading
where free amine is depleted. It does: with Onda's `k_L` the Hatta number is
large and the regime diagnostic reports *amine-diffusion limited* rather than
fast pseudo-first-order, where E94 exceeds `E_∞` and overstates the flux. Every
node reports `Ha`, `E_∞`, `E` and a regime string, so the assumption is
checkable rather than assumed —
`test_absorber_rate.py::test_pseudo_first_order_overpredicts_where_amine_is_depleted`
pins the comparison.

### 4.13 The rate-based absorber — `capture/absorber_rate.py`  [0.3]

Six unknowns per cell — gas CO₂ and H₂O, liquid CO₂ and H₂O, and the two
temperatures. Nitrogen, oxygen and the amine are conserved and carried as
constants, which removes six trivial equations and their scaling problems.

| Tag | Equation | Implementation |
|---|---|---|
| **E90** | `n^G_i,j − n^G_i,j−1 + N_i,j a_e A_c dz = 0` (gas loses what transfers) | `_residuals` |
| **E91** | `n^L_i,j − n^L_i,j+1 − N_i,j a_e A_c dz = 0` (liquid gains it) | `_residuals` |
| **E96** | `1/K_G = 1/k_G + H_CO₂/(E k_L)`; `N_CO₂ = K_G (p_CO₂ − p*_CO₂)` | `_local` |
| **E97** | `N_H₂O = k_G,H₂O (p_H₂O − x_H₂O p_sat,H₂O(T_L))` | `_local` |
| **E98** | `G c_p,G (T_G,j − T_G,j−1) + h_T a_e A_c dz (T_G,j − T_L,j) = 0` | `_residuals` |
| **E99** | `L c_p,L (T_L,j − T_L,j+1) = a_e A_c dz [h_T(T_G−T_L) + N_CO₂ ΔH_abs + N_H₂O ΔH_vap]` | `_residuals` |
| **E100** | homotopy continuation: interphase transfer (mass fluxes and sensible exchange) scaled by λ, ramped 0 → 1, the released heats following the fluxes; each step solved by damped Newton with a coloured finite-difference Jacobian [0.5] | `solve` |

`H_CO₂` in E96 is the physical solubility in the **solution**, from the N₂O
analogy (E64), in Pa·m³/mol — which is what makes `H/(E k_L)` carry the same
units as `1/k_G`. Water uses Raoult on the **true** water mole fraction from the
speciation, not the apparent one, because ionisation ties up water-equivalent
species.

**The discrete invariant.** E90 and E91 telescope, so the net upward transport
of each species is the same at every internal face:

```
n^G_i,j − n^L_i,j+1 = constant
```

This is steady state stated locally, it holds to solver tolerance rather than
approximately, and it catches sign errors, off-by-one indexing and
boundary-condition mistakes in a single assertion. It is the strongest
structural test available for a counter-current code and it is gate 2 (§6.4).

**Why homotopy is not optional.** At λ = 0 the solution is exactly the inlet
profile, which is an exact initial guess; each step starts from the previous
solution. A cold Newton solve on this system usually fails, and when it fails it
looks like a modelling error rather than an initialisation one — which is how
people conclude their physics is wrong. *(0.5: through 0.4 the heats were
multiplied by λ twice and the sensible exchange not at all, so λ = 0 was not
exactly the inlet profile when the two inlet temperatures differed; the
converged answer at λ = 1 was unaffected.)*

#### The solver, rewritten in 0.5

Through 0.4 each homotopy step was a trust-region least-squares solve
(`scipy.optimize.least_squares`, `trf`). On the tall, near-pinch columns the
load-profile evaluation produces, it needed **200–700 iterations even from a
converged neighbouring profile** — a 12 m, 14-cell column took 35 s cold and
8 s warm. A diagnostic run of plain Newton from the same warm start converged
in **three** iterations (residual 5×10⁻² → 2×10⁻³ → 1×10⁻⁶ → 1×10⁻¹²), with a
Jacobian condition number of 5×10⁴. The problem was never ill-conditioned; the
trust region was simply the wrong tool for it.

The residual is block-tridiagonal in cells, so the columns of cells *c*,
*c*+3, *c*+6, … never share a row and can be perturbed together: **18 residual
evaluations per Jacobian, whatever the number of cells**. The Newton step is
solved densely (the system is at most a few hundred unknowns) with a
backtracking line search on ‖f‖. The trust-region solve is kept as a fallback
and the step records which method converged it. Result: 0.5 s cold and 0.1 s
warm on the same 12 m column, identical to 10⁻⁸ in capture; the whole reference
column including its property table fell from 25 s to 3.5 s.

A `warm_start` argument takes a previous solution on the same grid and tries it
at λ = 1 first, falling back to the full homotopy — so a bad warm start can cost
time but never change the answer, which a test asserts.

### 4.14 Supporting layers  [0.3]

| Tag | Equation | Implementation |
|---|---|---|
| **E80** | `P = x_H₂O p_sat,H₂O(T) + p_MEA(x_MEA,T) + p*_CO₂(α,T)` — total pressure over the solvent | `thermo_harness.total_pressure` |
| **E81** | bubble point: the `T` at which E80 equals a specified pressure | `thermo_harness.bubble_point` |
| **E82** | single adiabatic equilibrium stage: CO₂ transfers until `p_CO₂ = p*_CO₂`; `ξ ΔH_abs = ṁ_L c_p,L (T_out − T_L,in) + n_G c_p,G (T_out − T_G,in)`. *0.5: through 0.4 the gas was left out of the energy balance* | `thermo_harness.adiabatic_equilibrium_stage` |
| **E101** | bicubic-spline interpolation (bilinear through 0.4) of `ln p*_CO₂`, `ΔH_abs`, `x_H₂O` and free amine over a (loading, T) grid; `p*` and `ΔH_abs` from the SELECTED VLE model, `x_H₂O` and free amine from the speciation | `properties.table.PropertyTable` |


**Tabulated liquid properties (E101), `properties/table.py`.** The speciation
solve is an eight-equation Newton system; a rate-based residual needs the
equilibrium pressure, the heat of absorption (itself two speciation solves by
central difference), the water mole fraction and the free amine, at every cell,
hundreds of times per Jacobian. So the four quantities are tabulated once per
solve on a (loading, temperature) grid and interpolated bilinearly — in the
logarithm for `p*_CO₂`, which spans four decades.

This is a trade, so its cost is **measured**. Through 0.4, on the default
160 × 24 grid, bilinear interpolation gave a worst error of 0.7 % on `p*_CO₂`
and about 0.1 % on the others. Release 0.5 replaced it with bicubic splines
(`scipy.interpolate.RectBivariateSpline`), which are C² rather than C⁰ — a
property the Newton solver prefers — and cut the worst `p*_CO₂` error to about
0.013 %, at 3 µs per call. Two 0.5 corrections also apply: a "screening" run
used to take `p*` from the speciation model regardless (the table now honours
the selected model), and evaluation outside the grid is clamped, so the
rate-based absorber now refuses a converged profile that leaves the table. `PropertyTable.verify` reports it with
every result. Interpolation was chosen over a rounding cache deliberately:
a piecewise-constant property would corrupt the Jacobian and wreck the Newton
convergence. The speedup is about 50× per property call and 5–6× on a whole
column solve.

**Thermodynamic test harness (E80–E82), `thermo_harness.py`.** The last release
0.2 item. Total pressure over the solvent (E80), bubble point (E81), and a single
adiabatic equilibrium stage (E82). The third is the useful one: it produces a
temperature rise from absorption with no transport model at all — 9–12 K on the
reference solvent — which bounds what the rate-based column should give and is an
independent check on the heat of absorption.

### 4.15 Load-profile evaluation — `profile.py`  [0.5]

**Why.** Every result before 0.5 was one operating point, and the reference case
put it at 75 % load. For the vessels ANILLO-CC targets — small craft below about
750 kW that spend much of their time manoeuvring, idling or loitering — that is
the wrong question. **Oh, Kim, Roussanaly, Anantharaman & Lim (2024)**, *Chem.
Eng. J.* 483, 149136, showed for a container ship that a capture plant designed
at a high load captures much less over a real voyage than its design figure,
because a fixed column cannot turn its solvent flow down far enough at low
load. This section implements their method, generalised to exhausts from the
combustion model or from measurement.

| Tag | Equation | Implementation |
|---|---|---|
| **E110** | design: `D` from the screening sizing (E17–E18) at the design load, with the loop (E70–E76) setting the lean loading and the design circulation; packed height `H` from `capture(H; D, L_design) = target` with the rate-based model | `ProfileEvaluator.design` |
| **E111** | off-design: treated gas `G_l = min(G_quench,l, G_design)` (the excess bypasses the column); `capture(L; D, H, G_l) = target → L_req,l`; `L_max = max_l L_req,l`, `L_min = L_max / turndown`; `L_l = max(L_req,l, L_min)` (`min_solvent`) or no capture below `L_min` (`shutdown`); fixed exhaust-train ΔP scaled by `(V_l/V_design)²` | `ProfileEvaluator.run` |
| **E112** | profile totals are sums of MASSES, `M_x = Σ_l h_l ṁ_x,l`; `η_net,profile = M_net / M_baseline` — not an hour-weighted mean of per-bin percentages, which is asserted to differ | `ProfileEvaluator._aggregate` |

**Engine map.** Each point gives the engine at one load, either as combustion
inputs (SFOC, excess-air ratio or exhaust mass flow, temperature after the
turbocharger) or as a **measured exhaust** (mass flow, temperature, composition).
Points are interpolated linearly in load — species *molar flows* for measured
points, so the mixture stays exact — and never extrapolated. For a measured
point without SFOC the fuel flow is inferred from the exhaust CO₂ and the fuel's
carbon content. The measured form is how data from the partner's engines should
enter.

**Turndown.** A single-stage liquid distributor turns down 2:1 to 3:1; Oh et al.
use 2.5:1 because a multi-stage distributor does not fit the height available on
a ship. Their paper reports loads below the turndown as outside the operating
range (`below_turndown = "shutdown"`); occs defaults to running at the minimum
solvent flow and over-capturing (`"min_solvent"`), which is what a real plant
would do if it were kept running. Both are available and the report states which
hours fell where.

**Waste heat at every load.** E46 is evaluated with each load's own exhaust, so
the carbon-free share of the reboiler duty falls as the exhaust cools and
shrinks at low load. On the small-vessel example it falls from 0.24 MW of exhaust
heat used at 90 % load to 0.06 MW at 25 %.

#### Results on the two shipped cases

**`cases/small_vessel_500kW.json` — ILLUSTRATIVE.** A 500 kW high-speed diesel on
MGO. The SFOC shape is the generic curve of the **Fourth IMO GHG Study (2020)**,
`SFOC = SFOC_base (0.455 L² − 0.710 L + 1.280)` after **Jalkanen et al.**; the base
SFOC, excess-air ratios, exhaust temperatures, utilities and the 1000 h profile
are placeholders, stated as such in the file. Designed at 75 % load for 90 %
capture:

| load | hours | mode | bypass | L t/h | captured / engine CO₂ | GJ/t | net |
|---|---|---|---|---|---|---|---|
| 25 % | 250 | min solvent | — | 3.3 | 93.1 % | 4.73 | 58.8 % |
| 50 % | 300 | normal | — | 4.9 | 90.0 % | 4.50 | 62.0 % |
| 75 % | 350 | normal | — | 8.0 | 90.0 % | 4.65 | 61.3 % |
| 90 % | 100 | normal | 12.8 % | 8.2 | 78.4 % | 4.61 | 58.0 % |

Over the profile: 88.6 % of the CO₂ captured and a **net reduction of 60.7 %**,
against 61.3 % at the design point. The column is 0.65 m × 10.6 m of 25 mm random
packing — the solvent route's height problem on a small hull, stated rather than
hidden. The design-load sweep (`occs profile … --sweep 0.5 0.75 0.9`) gives
net 56.6 / 60.7 / 62.3 %: on *this* profile the larger capacity wins, because
bypass at high load costs more than turndown at low load, which is the opposite
of Oh et al.'s container-ship finding and exactly why the question has to be
asked per vessel.

Two things make the small engine look better than the 6.5 MW reference case's
~30 %: a small high-speed diesel runs near λ = 2 at full load, so its exhaust
carries 6–7 vol% CO₂ rather than 3.6 %; and here the capture plant is assumed to
bring its own exhaust-gas heat recovery unit, so up to two thirds of the
reboiler duty is carbon-free. Both are assumptions the partner's data must
confirm.

**`cases/oh2024_container_lng.json`.** The measured-exhaust form of the engine
map, fed with Table 3 of Oh et al. (50–90 % load, 18.2 MW WinGD 6X72DF on LNG).
It exercises the machinery on published inputs; it is **not** a reproduction of
their results, since their column model, packing and hours differ (their load
distribution is given only as a figure, so the hours here are placeholders).

#### What this is not

A sequence of steady states. Load changes are assumed slow compared with the
column's response, and the solvent inventory — whose residence time is minutes —
is not modelled; that is the dynamic model the roadmap defers. Pump and fan
power other than the blower are not charged, which matters more on a 500 kW
vessel than on a 6.5 MW one.

---

### 4.16 Time series — `timeseries.py`  [0.6]

| Tag | Equation | Implementation |
|---|---|---|
| **E113** | rows grouped into windows of length Δt_w; species **molar flows** time-averaged (the mixture stays exact), temperature flow-weighted, load time-averaged; each window is one steady state of E111, weighted by its duration in E112 | `windows_from_rows`, `evaluate_series` |
| **E114** | display lag `y_f,k = y_f,k−1 + (1 − e^{−Δt_k/τ})(y_k − y_f,k−1)`, the exact discretisation of `τ dy_f/dt = y − y_f` for an input held over each window | `lag` |

The lag is a **display filter** with a user-supplied τ and no validated
default; it does not feed back into the column. The evaluation is a sequence
of steady states and inherits the limits of §7.2.

**[0.7] E114 is applied to the reboiler heat only.** Against the loop model of
§4.21 a 50-min lag on the *capture* gave 8–14 points of peak error, worse than
no lag (< 3 points): the column answers the gas in minutes, and an
equilibrium-limited stripper damps the drift of the lean loading.
`lag_capture=True` keeps the old behaviour with a warning. Capture transients
belong to `occs dynamic`.

### 4.17 Load maps for Simulink — `export.py`  [0.6]

| Tag | Equation | Implementation |
|---|---|---|
| **E115** | for loads `l_1 … l_n`: the fixed design column of E110 operated per E111, tabulating `P_el`, `Q_reb`, `Q_wh`, `Q_boiler`, CO₂ flows, capture, net reduction, solvent flow and mode against load; membranes: each load sized on its own (an envelope, flagged) | `mea_map`, `membrane_map`, `write_map` |

The map is meant for a masked subsystem in `Lib_NHB_v1` that draws
`i = P_el/V_bus` from its DC node — a current sink that depends on a state,
hence no algebraic loop under NHB's integral nodal causality — interpolating
linearly and clipping outside the grid.

### 4.18 Diagnostics — `diagnostics.py`  [0.6]

| Tag | Equation | Implementation |
|---|---|---|
| **E102** | Henry's-law check: `ln φ_i = (2 Σ_j y_j B_ij − B_mix) P/(RT)` with Tsonopoulos `B_ij` and Prausnitz combining rules; Poynting `exp(v̄∞ (P − p_sat)/(RT))`, `v̄∞ = 3.3×10⁻⁵ m³/mol`; and the ratio `H_CO₂,solution/H_CO₂,water` of E64 | `henry_check`, `fugacity_coefficient_co2`, `second_virial` |
| **E116** | effective `K_G a` of a rate-based column, `Σ N_CO₂ a_e Δz / Σ (p − p*) Δz`, with the node range; the screening height it implies, `Z_screen K_Ga,lumped/K_Ga,eff` | `effective_kga`, `compare_screening_rate` |

**Results on the shipped cases.** At the 500 kW design point (6.2 % CO₂ after
the quench, 40 °C): `φ_CO₂ = 0.9972`, Poynting 1.0012, so `p = Hx` holds to
**0.17 %**; `x_CO₂` in water 2.6×10⁻⁵. `H_sol/H_w = 1.045` at 30 wt %. The
second virial coefficient of CO₂ at 313 K comes out at −110 cm³/mol. For
`K_G a`: lumped 5.0×10⁻⁴, effective 2.0×10⁻⁴ mol/(m³ s Pa) (nodes 1.4–2.6×10⁻⁴);
screening height 3.48 m, rate-based 10.57 m, screening with the effective
value 8.73 m. The remaining 1.8 m come from what the screening model leaves
out: the non-linear temperature profile with its bulge, and water transfer.

**Consequence.** The screening absorber's default `kga` is optimistic by a
factor of ~2.5 for 25 mm random packing with Onda transfer. It is left
unchanged in 0.6 so that all earlier results stay reproducible; any
dimensioning quoted from the screening absorber should use a `kga` from E116.

### 4.19 Techno-economic screening — `economics.py`  [0.6]

| Tag | Equation | Implementation |
|---|---|---|
| **E120** | purchased cost by capacity scaling, `C_p = C_ref (S/S_ref)^n · CEPCI/CEPCI_ref` (Williams' six-tenths rule, 1947) | `scaled_cost` |
| **E121** | installed CAPEX `= (1 + contingency) f_inst Σ C_p` (in the spirit of Lang, 1948) | `evaluate` |
| **E122** | `CRF = i(1+i)^N/((1+i)^N − 1)` | `crf` |
| **E123** | OPEX per year: plant fuel (E40–E41) at its price, solvent make-up per tonne captured, membrane replacement over its life, maintenance as a fraction of CAPEX, CO₂ offloading; a carbon credit on the net CO₂ avoided reported separately | `evaluate` |
| **E124** | `c_captured = (CRF·CAPEX + OPEX)/M_captured`, `c_avoided = (CRF·CAPEX + OPEX)/M_net` = the break-even carbon price | `evaluate` |
| **E125** | one-at-a-time sensitivity of `c_avoided` (tornado) | `sensitivity` |

Every reference cost shipped is a **placeholder of the right order**, not a
quotation, and every report says so. Items and their capacity attributes:
absorber (packed volume), stripper package (reboiler duty), heat exchangers
(duty), pumps and blower (power), liquefaction (t CO₂/d), storage tank (m³),
compressors (power), waste-heat unit (duty), membranes (area, linear).

### 4.20 Screening LCA — `lca.py`  [0.6]

| Tag | Equation | Implementation |
|---|---|---|
| **E130** | well-to-tank emissions of the fuel the plant burns, `Σ m_f EF_WTT,f` | `evaluate_chain` |
| **E131** | solvent supply, `m_MEA,makeup EF_MEA` | `evaluate_chain` |
| **E132** | embodied, `(m_steel EF_steel + A_mem EF_mem)/N_life`, steel mass from the chain's added dry mass | `evaluate_chain` |
| **E133** | net climate benefit `B = M_captured − M_par,TTW − M_WTT − M_solv − M_emb` and `B/M_baseline` | `evaluate_chain` |

Boundary: on-board plant, raw materials to liquid CO₂ at the quay; CO₂ fate
ashore outside it. Emission factors are placeholders to be replaced with
inventory data. On the 500 kW case the MEA plant's benefit is 544 t CO₂e/y
for 4000 h, 54 % of the tank-to-wake baseline, against 61 % on a tank-to-wake
basis alone: the well-to-tank term of the plant's own fuel is the largest
addition.

### 4.21 Loop dynamics — `dynamics.py`  [0.7]

The column stays algebraic (the E110 design column, solved rate-based on a grid
of engine load × lean loading); the solvent inventories and the heat supply are
integrated around it, the structure §7.2 asks for and the one a Simulink block
can carry (two tables, three integrators).

| Tag | Equation | Implementation |
|---|---|---|
| **E140** | rich inventory, perfectly mixed: `M_R dα_R/dt = L (α_rich,col − α_R)` | `simulate` |
| **E141** | lean inventory, perfectly mixed: `M_L dα_L/dt = L (α_lean,str − α_L)`; `M_R + M_L = L_design τ_inv`, `M_R = f_R (M_R + M_L)` | `simulate` |
| **E142** | equilibrium-limited stripper: `α_lean,str = α*` (E70) while `Q_av ≥ Q_req(α*)`, else the `α` with `Q_req(α_R, T_R, α) = Q_av`; `Q_req` per kg/s tabulated from `loop.solve_loop` as a value at `α*` and a slope (linear to < 3 %) | `build_table`, `simulate` |
| **E143** | heat supply: `τ_Q dQ_av/dt = Q_ss(load) − Q_av` | `simulate` |
| **E144** | capture of the treated gas = table(load, α_L) of the E110 column at the E111 solvent schedule; rich loading and temperature from the same table | `ColumnTable.column` |
| **E145** | cold start: `ΔT = (T_reb − T_amb)(1 − e^{−t_off/τ_cool})`, `E_wu = f_hot (M_R + M_L) c_p ΔT` supplied at `Q_max`; no capture until supplied | `simulate` |
| **E146** | standby: with `keep_hot`, `Q_sb` (a fraction of the design duty) through every stop and no warm-up | `simulate` |

Each linear update is the exact solution over a step with its inputs held.
Inputs with PLACEHOLDER defaults: `τ_inv` = 3 000 s, `f_R` = 0.5, `τ_Q` = 300 s,
`f_hot` = 0.4, `τ_cool` = 8 h, `Q_sb` = 5 % of the design duty.

**Results (500 kW illustrative case).** Constant load reproduces `occs profile`
exactly (I1). On a 90 → 50 → 90 % cycle the quasi-steady evaluation
over-predicts the captured CO₂ by 0.48 % with 1.4 points of peak difference;
on `examples/load_record_illustrative.csv` by 0.62 % and 1.6 points. A 4-h stop
costs 0.33 GJ of warm-up and 0.08 t of uncaptured CO₂ at the defaults (I3).
The gas-side capture of the column table and its liquid-side loading change
differ by a steady 2.4 % (I2): recorded, to be traced.

### 4.22 Plant layout — `layout.py`  [0.8]

The partner's request of 7 October 2026 (volume, mass, plan area, location of
the plant on a tug) turned into an equipment list built from one design point:
the E110 column, the E70–E76 loop, the E50–E58 storage. Every allowance is a
PLACEHOLDER input (`layout` section of a case) and the vessel limits are
optional inputs (`vessel` section). Command: `occs layout case.json`.

| Tag | Equation | Source | Implementation |
|---|---|---|---|
| **E150** | column height `H = Z + h_sump + n_beds h_dist + h_wash + h_top`, `n_beds = ⌈Z/Z_bed,max⌉`, `h_sump = max(h_min, L t_res/(ρ_L A))` | random-packing practice (Kister 1992, ch. 8; Seider et al. 2017); allowances PLACEHOLDER | `column_height` |
| **E151** | shell mass `ρ_s t (π D H + 2·1.1 π D²/4)(1 + f_int)` at the minimum fabrication thickness | low-pressure vessel; `t`, `f_int` PLACEHOLDER | `shell_mass` |
| **E152** | stripper diameter from the bottom vapour (steam + CO₂, ideal gas at P_strip, T_reb) at the absorber's fraction of F_max | F-factor sizing, as E17–E18 | `stripper_diameter` |
| **E153** | exchanger area `A = Q/(U ΔT_lm)`; volume `A/a_v`, mass `A m_A` | definition; U, a_v, m_A PLACEHOLDER per type (plate, shell, finned exhaust) | `exchanger` |
| **E154** | solvent inventory `M = L_design τ_inv` (as E141) in two tanks, `V = M/(ρ_L f_fill)`, H/D = 1.5 | definition | `size_plant` |
| **E155** | totals: plan area = access factor × Σ item plan areas; volume = access factor × Σ(plan area × height); envelope height = tallest item; fit check against the vessel limits | definition; access factor 1.6 as the screening absorber | `size_plant` |

**First result (proxy tug, 7 Oct 2026).** See `examples/results/tug_study.json`
and CHANGELOG 0.8: the absorber sets the height, the solvent inventory and the
CO₂ tank set most of the plan area and mass.

## 5. Provisional elements — full disclosure

Every `CaptureResult` carries a `provisional` list, and it is printed in every
report. The three that matter:

### 5.1 The CO₂–MEA VLE

**Structure superseded in release 0.2; calibration replaced in release 0.4.**

The default is the speciation model of §4.8. The release 0.1 correlation is
retained as `properties/mea_vle_screening.py`, selectable via
`properties.vle.p_co2_equilibrium(..., model="screening")`, and since 0.4 it is
fitted to the **same** target as the speciation model, so the two now agree
within 19 % at 40 °C. Before 0.4 both were fitted to the same *placeholder*
anchors, which is why they agreed then too — a cross-check between two models
sharing a bad input proves nothing, and this one did not.

What remains provisional after 0.4 is one thing, stated precisely: **the
calibration target is a model, not a measurement.** See §4.8 and
`validation/datasets.md` D1. Everything else about the VLE — the reaction
network, the published equilibrium constants, the basis checks, the predicted
heat of absorption — stands on its own.

#### The superseded release 0.1 correlation (E9)

The correlation is fitted at import to an explicit anchor table in
`src/occs/data/mea_vle_anchors.json`. Fitting to a visible table rather than
hard-coding coefficients means the provisional input is auditable and the
replacement is a *data* change — which is exactly what release 0.4 turned out
to need, in this file and in `mea_chemistry.json` both.

Two structural properties matter more than its accuracy:

1. **The heat of absorption is an explicit input, not a by-product.** Because
   the temperature dependence is written as `(ΔH_abs/R)(1/T_a − 1/T)`,
   differentiating gives `d(ln p*)/d(1/T) = −ΔH_abs/R` — the Gibbs–Helmholtz
   relation — **exactly**, and it is asserted to 1e-10 in
   `test_properties.py::test_gibbs_helmholtz_consistency`. A model that instead
   fits `p*(T)` freely and derives `ΔH_abs` afterwards almost always gets the
   heat of absorption badly wrong, and since `ΔH_abs` drives the temperature
   bulge, that error propagates into the quantity the project plan identifies
   as a top risk.
2. **Monotonicity is structural, not hoped for.** Both loading terms are
   monotone increasing, so with `a₁ > 0` and `a₂ > 0` the correlation is
   monotone by construction, and the signs are checked at fit time. An earlier
   logit form fitted the anchors more closely but went **non-monotone below
   α = 0.124**, which silently broke the inversion used by the pinch check.

Its one irreducible limitation is that `ΔH_abs` is a constant. Holding it
constant costs 19 % rms across the D1 surface, and the speciation model's own
prediction ranges from 83 to 62 kJ/mol over the operating loadings. That is why
it is not the default, and why
`test_speciation.py::test_the_two_models_agree_at_stripper_temperature_too`
allows the two a factor of two at 120 °C while requiring 35 % at 40 °C: the
looser tolerance is a documented property of the simplification, not slack.

### 5.2 Lumped `K_G a` (E13)

A single value, default `5e-4 mol/(m³ s Pa)`, not a packing correlation. For
context, that corresponds to `H_OG ≈ 1.5 m` at the reference case's gas flux.
Release 0.3 replaces it with interchangeable correlations — candidates are
**Onda** (random packing only), **Tsai (2011, AIChE J.)** for structured
packing effective area, **Wang, Song, Seibert & Rochelle (2016, IECR 55(18)
5373–5384)** for effective area and film coefficients, and **Bravo–Rocha–Fair**.
Worth knowing before implementing: IDAES's `MEAColumn` already implements the
Tsai area and holdup correlations and the Billet–Schultes film coefficients
with parameters regressed by **Chinen et al. (2018)**.

### 5.3 Placeholder mass allowances

Vessel and module masses use flat mass-per-volume and mass-per-area
allowances. They are labelled placeholders, and they feed the deadweight
penalty (E54), so treat added-mass figures as indicative only.

---

### 5.4 Placeholder reference data of release 0.6

The pump defaults (E47–E48), every reference cost of E120–E123 and every
emission factor of E130–E132 are placeholders of the right order of magnitude
and are reported as such with every result. They are there so that the
machinery runs end to end; they are not results.

## 6. Verification

### 6.1 Analytic limit cases

These are the strongest tests available at this level: closed-form solutions of
the same equations, reached by different code paths.

| Case | Assertion | Test |
|---|---|---|
| **Colburn equivalence** | With `y* = m x`, the log-mean form (E12) must equal Colburn's closed form exactly, across `A` from 0.6 to 6 including the `A = 1` singularity | `test_absorber.py::test_logmean_matches_colburn_for_linear_equilibrium` |
| **Zero back-pressure limit** | With `y* = 0`, `N_OG = ln(y_in/y_out)` | `test_absorber.py::test_logmean_reduces_to_log_ratio_with_no_back_pressure` |
| **Weller–Steiner infinite pressure ratio** | As `r → ∞`, `y → αx/[(1−x) + αx]`, across α from 5 to 200 and x from 0.01 to 0.40 | `test_membrane.py::test_infinite_pressure_ratio_limit` |
| **Multicomponent reduces to binary** | With two species, the multicomponent local solve (E36) must equal the binary Weller–Steiner root (E30) to 1e-8 — two independent derivations | `test_membrane_cascade.py::test_reduces_to_the_binary_weller_steiner_result` |
| **Weller–Steiner residual** | The root substituted back into the defining flux-ratio relation must satisfy it to 1e-10 | `test_membrane.py::test_weller_steiner_relation_is_satisfied` |
| **cp / enthalpy consistency** | `h(T)` must be the exact integral of `c_p(T)`, checked by 4-point Gauss–Legendre (exact for the cubic integrand) | `test_properties.py::test_enthalpy_integral_matches_cp` |
| **Gibbs–Helmholtz** | `d(ln p*)/d(1/T) = −ΔH_abs/R` to 1e-10 | `test_properties.py::test_gibbs_helmholtz_consistency` |
| **Compression closed form** | E34 recomputed independently | `test_membrane.py::test_compression_work_matches_the_closed_form` |

### 6.2 Reproduction of published figures

The reference is the **US MARAD / META assessment of amine on-board capture**
on a 6.5 MW main engine (report, January 2025). Reproductions are at **module**
level, comparing against the figure each module can legitimately be checked
against — not a claim that the whole chain reproduces someone else's design.

| Published figure | Model result | Test |
|---|---|---|
| 3.8 vol % CO₂ in exhaust | **3.76 vol %** — a *prediction* of E4; only the exhaust mass flow is an input | `test_fuel.py::test_predicted_co2_mole_fraction_matches_published` |
| 3 650 kg/h CO₂ | 3 649 kg/h | `test_fuel.py::test_co2_rate_matches_published` |
| 210.6 kg/h fuel for electricity | matched to 1 % | `test_energy_and_storage.py::test_fuel_for_electricity_matches_published` |
| 182.4 kg/h fuel for heat | matched to 1 % | `...::test_fuel_for_heat_matches_published` |
| 1 260 kg/h parasitic CO₂ | matched to 1 % | `...::test_parasitic_co2_matches_published` |
| ~29 % net reduction from 60 % capture | 27.4 % | `...::test_net_reduction_matches_published` |
| 700 t liquid CO₂ in ~615 m³ | matched to 2 % | `...::test_published_tank_volume_is_reproduced` |

#### One finding from the reproduction

The published 23.53 kg of fuel per GJ of heat implies `LHV × η_boiler =
42.5 MJ/kg`, i.e. a **boiler efficiency of about 99.5 %** on MGO. That is
optimistic. Re-running with a realistic 85 % raises the parasitic CO₂ and cuts
the net reduction by roughly **3 percentage points**, from ~27 % to ~25 %. Worth
knowing before quoting a published net figure. Pinned by
`test_energy_and_storage.py::test_realistic_boiler_efficiency_matters`.

### 6.3 Structural and monotonicity tests

Capture fraction versus height, area versus recovery, enrichment versus
pressure ratio, saturation pressure versus temperature, tank volume versus
voyage length, and the diameter-constraint logic are all asserted monotone or
proportional as physics requires. Each of these is a regression guard on the
algebra rather than a check of accuracy.

#### The release 0.2 gate

| Assertion | Result | Test |
|---|---|---|
| Predicted `ΔH_abs` lands in the calorimetric 82–90 kJ/mol band at low loading | 87 kJ/mol in 0.3; **83 kJ/mol** after the 0.4 recalibration | `test_speciation.py::test_predicted_heat_of_absorption_matches_calorimetry` |
| Predicted `ΔH_abs` **falls** with loading, towards the 70–75 kJ/mol band | 87 → 69 in 0.3; **83 → 62** after 0.4 | `...::test_predicted_heat_of_absorption_falls_with_loading` |
| The derivative is resolved, not a step-size artefact | 2 % between ΔT = 5 and 20 K | `...::test_gibbs_helmholtz_is_self_consistent` |
| Predicted specific reboiler duty is in the reported 3.5–4.0 GJ/t range | 4.24 GJ/t in 0.3, **4.36 GJ/t** after 0.4 | `test_loop.py::test_specific_duty_is_in_the_reported_range` |
| Eight-equation system solved, not approached | residuals < 1e-8, charge balance < 1e-9 | `test_speciation.py::test_speciation_residuals_are_at_solver_tolerance` |

### 6.4 The release 0.3 gates

| Gate | Result | Test |
|---|---|---|
| **1. Analytic limit.** Isothermal, unenhanced, gas-film-controlled, negligible back-pressure → closed-form solution of `dn/dz = −K_G a A_c P n/(n_inert+n)` | matched to 1 % | `test_absorber_rate.py::test_reproduces_the_analytic_first_order_limit` |
| **2. Discrete invariant.** `n^G_j − n^L_{j+1}` constant across every face, for CO₂ and water | spread < 1e-6 of scale | `...::test_net_upward_transport_is_constant_across_every_face` |
| **3. Observed order of accuracy.** Richardson extrapolation on grids of 20/40/80 cells | **p = 0.98–0.99**, i.e. first order as designed | `...::test_observed_order_of_accuracy_is_first_order` |
| **4. Temperature bulge with a position.** | 51 °C at 54 % of packed height in 0.3; **53 °C at 48 %** after the 0.4 recalibration — interior and hotter than both inlets in both cases | `...::test_predicts_an_interior_temperature_bulge` |

#### Two gate failures that were the tests' fault, and why they were worth having

**The analytic reference used the wrong coefficient.** The first run of gate 1
disagreed by a factor of 1.5. The model was right: `LumpedPacking.kga` is the
**gas-film** product, and the liquid film in series (E96) roughly halves the
overall coefficient, so the reference had to be computed for a genuinely
gas-film-controlled case — `k_L` set enormous on purpose. A test that agreed
immediately would have hidden the distinction.

**The analytic reference was the dilute approximation, which made gate 3
unmeasurable.** The familiar exponential form `1 − exp(−K_G a A_c P H/n_gas)`
assumes constant total gas flow. At 3.6 mol % CO₂ and 87 % capture the total flow
falls about 3 %, and the exponential form is then 1.5 % wrong — larger than the
discretisation error on fine grids. The error therefore *stopped decreasing*
under refinement and the apparent order came out as 2.6, then negative. Two
fixes, both kept: the reference was integrated exactly (an implicit relation,
solved numerically), and the order is now measured by **Richardson extrapolation
on the model's own sequence**, which needs no exact solution at all and is what
§9's roadmap promised. The observed order is 0.98–0.99.

The lesson worth recording: when an error stops decreasing under grid
refinement, suspect the reference before the scheme.

**Current status: 256 tests, all passing.** The rate-based and cascade suites
dominate the runtime (about four minutes each); everything else runs in seconds.

### 6.5 External cross-check against IDAES  [0.4]

Everything in §6.1–6.4 tests occs against itself: analytic limits of its own
equations, its own convergence, its own invariants. §6.5 is the first test
against a **second, independent implementation of the same physics** — the
IDAES-PSE `MEAColumn`, a rate-based model with the Tsai (2011) area
correlation, Billet–Schultes film coefficients, and parameters regressed by
Chinen et al. (2018), validated by its authors against the NCCC pilot plant.

* `validation/reference/idaes_oracle.py` — builds and solves the IDAES column
* `validation/oracle_comparison.py` — runs both codes at the same duty
* `validation/results/oracle_comparison.json` — the committed record

IDAES is an optional dependency; it installs with `pip install idaes-pse`
followed by `idaes get-extensions`, which fetches a prebuilt IPOPT with the HSL
linear solvers. **Work using that build must acknowledge "HSL, a collection of
Fortran codes for large-scale scientific computation".** No conda is needed.

#### What is compared, and why not just capture rate

Four numbers: capture fraction, rich loading, and the **magnitude and axial
position** of the temperature bulge.

Capture fraction alone is a weak test. Two models can agree on it for opposite
reasons — one pinched early with good transport, the other unpinched with poor
transport — and averaging over that agreement hides both errors. The bulge
*position* is set by where the heat release balances the liquid and gas heat
capacities, so it probes the energy balance and the mass transfer jointly, and
it is the number that moved most when the VLE was fixed.

#### A convention bug the bulge position caught

The first version of the comparison negated the oracle's axial coordinate,
which mirrors the bulge position: on the marine case the oracle's 80 % reads
as 20 %, and the obvious reading — that the two models put the heat release at
opposite ends of the column — would have been wrong. The oracle's coordinate
runs **from the vapour inlet**, i.e. it *is* height from the bottom. *(0.5
correction: the 0.4 text quoted "10 %" for the mirrored value, which the 0.5
review could not reproduce on any committed case; the mirrored value of the
committed record is 20 %.)*

The fix was not to flip the sign. `oracle_comparison._check_axial_convention`
now **derives** the convention from the solved liquid temperature profile — the
liquid enters cold, so the colder end of the profile is the liquid inlet, which
is the top — and raises if it is not what the rest of the script assumes. A
convention that is asserted from the data cannot silently invert when a
dependency changes.

#### The release 0.3 result: a thermodynamic pinch, not a transport deficit

At the marine duty (3.3 m × 8 m, 640 mol/s of exhaust at 3.58 vol % CO₂,
28 kg/s of 30 wt % MEA at α_lean = 0.20):

| model | capture | rich α | bulge °C | bulge % |
|---|---|---|---|---|
| occs 0.3, lumped `K_G a` | 0.664 | 0.315 | 51.0 | 52 |
| occs 0.3, Onda 25 mm | 0.619 | 0.308 | 52.9 | 73 |
| **IDAES `MEAColumn`** | **0.977** | **0.370** | **58.8** | **80** |

A 31-point gap in capture is far too large to be a discretisation or closure
difference, so the next step was to find out which half of the model owned it.
**Scaling both film coefficients by 3× and then 10×** moved occs from 0.664 to
0.696 to 0.711 — nowhere near 0.977.

That single diagnostic settled it. A transport-limited column responds to a
tenfold increase in transfer coefficients; an **equilibrium-pinched** one does
not, because the driving force `p_CO₂ − p*_CO₂` has already gone to zero at the
lean end whatever the coefficients are. The 0.3 VLE put `p*_CO₂ = 185 Pa` at
α = 0.20 and 40 °C, and 98 % capture from a 3.6 kPa exhaust requires an outlet
below 83 Pa. The target was **unreachable**, not merely hard to reach.

This is the finding that forced the recalibration of §4.8, and it is the reason
the 0.4 work went into thermodynamics rather than into packing correlations.

#### The release 0.4 result

Same duty, same oracle, recalibrated VLE:

| model | capture | rich α | bulge °C | bulge % |
|---|---|---|---|---|
| occs 0.4, lumped `K_G a` | 0.860 | 0.349 | 53.9 | 52 |
| occs 0.4, Onda 25 mm | 0.824 | 0.343 | 56.4 | 75 |
| **IDAES `MEAColumn`** | **0.977** | **0.370** | **58.8** | **80** |

The capture gap closes from 31 points to 12–15, the rich-loading error from
0.055 to 0.027, and the Onda run now reproduces the bulge to **2.4 K and
5 percentage points of height** — which for a quantity neither model was fitted
to is a stronger result than the capture number.

The residual gap is no longer thermodynamic, and the remaining candidates are
concrete: the oracle uses Tsai structured-packing area and Billet–Schultes film
coefficients against occs's Onda random-packing correlations, and occs's
enhancement-factor closure (DeCoursey) differs from IDAES's. Both are now the
*right* things to work on, which they were not before.

**After the 0.5 fixes** (Henry's constant in the solution rather than in water,
O₂ in the gas properties, local water content in Raoult's law) the committed
record reads 0.857 (lumped) and 0.820 (Onda) against the oracle's 0.977, with
the Onda bulge at 56.2 °C and 75 % height — changes of 0.3–0.4 points, all in
the direction the physics predicts (a 4 % higher Henry constant lowers the
interfacial CO₂ concentration and so the flux). A slow test now re-runs occs
against the record so it cannot go stale.

#### The circularity, stated rather than buried

Since 0.4 the occs VLE is calibrated to dataset D1, which is extracted from the
same property package the oracle uses. **Agreement on the equilibrium is
therefore no longer independent evidence** — it is close to a check that the
fit converged.

What the comparison still tests independently is everything occs does
differently: the finite-volume discretisation, the enhancement closure, the
Onda correlations, the water co-transport, and the energy balance that places
the bulge. The remaining 12–15 points of capture error live entirely in those.
Read the table that way, and see `validation/datasets.md` D2.

### 6.6 The release 0.5 review  [0.5]

Release 0.5 began with an independent line-by-line review of 0.4 in four
parallel strands — thermodynamics and properties; the rate-based column; the
ship chain; membranes and validation — each asked to confirm every finding by
running code. Everything below was confirmed that way and is fixed, with a
regression test named for it.

| Severity | Defect in 0.4 | Effect | Fix / test |
|---|---|---|---|
| critical | an absorber in loop mode with no `stripper` section got regeneration heat **free** | reference net reduction 48 % instead of 26 % | `CaseError`; `test_case_hardening::test_loop_mode_without_a_stripper_is_refused` |
| major | declared spare economizer steam was **never credited** — every joule of reboiler heat burned boiler fuel, while the warning text said the boiler only covered the shortfall | net understated by ~5 points on the reference case | E46; `test_energy_and_storage::test_waste_heat_credit_*` |
| major | bare numbers in a case file were read **silently as SI** | `"q_reboiler_specific": 3.6` meant 3.6 J/kg | units enforced; `test_bare_number_for_a_dimensional_input_is_refused` |
| major | gas `c_p` polynomials had **lost their cubic term**, and were attributed to NIST when they are Kobe's | CO₂ 7 % low, N₂ 4 % high at 800 K, in the quench balance | E7; `test_cp_agrees_with_nist_shomate_to_one_percent` |
| major | the rate-based column used **water's Henry constant** while documenting the solution's | capture ~0.4 points high | E64 (Jiru 2012, matches IDAES to 7×10⁻⁵); `test_henry_constant_is_the_solution_value` |
| major | LNG was burned with the **MGO composition**; VLSFO raised `KeyError` | LNG exhaust CO₂ 15 % high | fuel table; `test_every_standard_fuel_is_self_consistent` |
| major | the blower was sized on the **340 °C raw exhaust** | power ~2× (66 vs 35 kW) | on quenched gas; `test_blower_moves_the_quenched_gas_not_the_hot_exhaust` |
| major | rate-based `cooling_duty` was 1.9× the heat the solvent gained; the loop's **lean cooler** was missing and `T_rich` ignored | ship cooling books inconsistent | E76; `test_cooling_duty_is_consistent_with_the_energy_balance`, `test_lean_cooler_uses_the_rich_temperature` |
| major | membrane water knockout sat at the **permeate** pressure with no energy charged; the stage-1 feed was **3× supersaturated**; recompression charged on the dried flow | ~9 % of cascade power missing | E38; `test_compressed_feed_is_knocked_out_to_saturation`, `test_drying_below_cooling_water_saturation_is_charged` |
| major | cascade `solve()` **mutated the caller's spec**; an unreachable recovery target was dropped silently | results depended on call history | `test_recovery_target_does_not_mutate_the_spec_and_warns_when_unreachable` |
| major | the property table took `p*` from speciation even in a "screening" run, and **clamped silently** outside its grid | a converged answer could rest on clamped properties | E101; `test_screening_vle_is_honoured_by_the_property_table` |
| major | the E82 adiabatic stage **left the gas out** of its energy balance | temperature rise overstated ~25 % | E82; `test_stage_energy_balance_includes_the_gas` |
| major | the IDAES BSD-3 notice was **missing from LICENSE** although three files said it was there | licence non-compliance | LICENSE |
| minor | combustion air was dry; the screening VLE ignored the solvent strength; `loading_equilibrium` skipped T checks; fresh solvent (α = 0) could not be solved; the bottom-bulge warning could never fire with ≤ 10 cells; NaN residuals passed the convergence test; the lean-loading fixed point returned its last iterate silently; the MEA-loss bound used the column-bottom state; the CLI could not select the cascade; the report printed the default VLE, not the case's; the warm-start cache grew without bound | — | each has a test in the file of its module |
| doc | stale claims: the stripper warning "2–3× optimistic" on every result, "87 → 69 kJ/mol", a Ma'mun check stated as 0.385 (the data give 0.374, 7 % low, not "under 4 %"), a bulge-convention story quoting figures no committed case reproduces | — | corrected in place, with the correction marked |

Two findings were checked and **not** changed, with the reasoning recorded:
the carbon basis of parasitic CO₂ stays the statutory `C_F` of the auxiliary
fuel (a regulator's number, and more reliable than an assumed elemental
analysis), while the default *baseline* became the physical exhaust CO₂ so that
captured / baseline is the capture fraction; and the published MARAD/META
accounting, which charges all heat to fuel, is still reproduced exactly with
`waste_heat_credit = false`.

### 6.8 The release 0.6 gates  [0.6]

Every new tag has a test in `tests/test_release_06.py`, and three of them are
equivalence tests rather than smoke tests: E12c reproduces E12 for straight
dilute lines to 0.5 % and raises on an interior pinch that E12 cannot see;
Anderson (E39b) and Picard reach the same cascade fixed point to 1×10⁻⁶; a
measured single-point exhaust (E4b) fed with the combustion model's own
exhaust reproduces the combustion result to 1×10⁻⁹. The time series (E113) is
asserted to conserve species moles through the windowing and, at constant
load, to equal a one-bin profile. The lag (E114) is asserted exact for a step.

### 6.9 The VLE against measurement  [0.7, 25 Sep 2026]

The step §6.7 calls "nearer-term and cheaper" is now taken as a **comparison**,
not yet as a recalibration. `validation/measured_vle_comparison.py` evaluates the
stored E67 calibration against Aronu et al. (2011) and Jou et al. (1995)
p\*<sub>CO₂</sub>, Aronu's 100–120 °C total pressures, and the Kim & Svendsen
(2007) calorimetric heat of absorption (datasets D4–D6). Record:
`validation/results/measured_vle_comparison.json`; tests:
`tests/test_measured_vle.py`.

* p\* is **~25 % low at the lean absorber end and ~48 % high at the rich end**
  (ln residuals −0.29 / +0.39), against a ~0.25 spread between the two data
  sets. The IDAES target D1 shows the same bias at the same points, so the
  model-to-model circularity of §6.5 was hiding a real error.
* The predicted ΔH<sub>abs</sub> (E63) matches calorimetry at 40 °C below
  α = 0.45 (−1.3 kJ/mol) but is **14 kJ/mol low at 120 °C**: 90 kJ/mol at the
  stripper mean loading against ~108 measured. Because E73 takes the heat of
  desorption from E63, **the reboiler duty is optimistic**: with the
  calorimetric value the reference net reduction falls from 29.3 % to 27.2 %
  and the 500 kW profile from 58.9 % to 55.7 %.
* A trial refit of the two offsets to the measured p\* removes the rich-end
  bias, leaves −0.21 at the lean end (structural for two offsets on ideal
  activities), and moves the same two figures the *other* way (30.5 %, 61.0 %).

**Both corrections are adopted in 0.7** (CHANGELOG): E67 is refitted to the
measured p\* at 30 wt % (51 points; the IDAES values are kept in the data file
and `calibration_target("idaes")` still selects D1), and the heat of desorption
in E73 is the calorimetric E68 by default, with the E63 prediction selectable
per case (`stripper.dh_desorption = "gibbs_helmholtz"`). The statement of §5.1
and `datasets.md` C3 that ΔH<sub>abs</sub> lies inside the calorimetric band
holds at 40 °C only.

**The loop against two plants (V8, datasets D7–D8).** The loop is driven with
measured loadings, flows and pressures of the TCM 2015 MEA baseline (3.7 vol %
CO₂, 3.62 GJ/t) and of the two Kaiserslautern reference experiments of Notz et
al. (2012) (5.01 and 3.98 GJ/t, split by the authors into desorption, stripping
steam and the rest). Record: `validation/results/loop_plant_comparison.json`;
tests: `tests/test_loop_plants.py`.

* **Kaiserslautern, occs defaults:** within 5 % of both measured duties at one
  end of the stated 5–10 K exchanger approach (+4.5 % and +0.8 %). The
  desorption term is 5–8 % above the authors' balance (E68 is evaluated at the
  sump, desorption happens over the column); the stripping steam of the harder
  experiment 1 (lean 0.267) is ~40 % low (1.03 vs 1.76 GJ/t), because E72 sets
  the steam from the pinch at the stripper *top* only.
* **TCM, occs defaults:** +23 %, the overhead carrying 1.32 mol H₂O/mol CO₂
  against the ≥ 0.90 the reflux implies. With the measured sump-to-overhead
  difference (25 K) the duty is +4.6 %, but only by compensation: the overhead
  water then falls to 0.67, below what the reflux alone shows.
* **The one free parameter.** Solving for the top approach that reproduces
  each plant's overhead water gives ~9 K (Notz 1), ~14 K (Notz 2) and ≤ 20 K
  (TCM). It is a plant property — stripper height, feed preheat and flash —
  not a constant, and it falls as the stripping gets harder. The default
  **stays at 15 K**, inside that band; 25 K is outside it. The band 9–20 K is
  carried as an input uncertainty for the Monte Carlo of task 0.9-T3.

With E63 instead of E68 the TCM duty at the default top is +6 %: right for
the wrong reason, the low heat cancelling the excess steam — which is how the
0.6 figures came to look close to plant data.

### 6.10 Published marine studies  [0.7, 25 Sep 2026]

Luo & Wang (2017, cargo ship, 2 × 9L46 on diesel) and Güler & Ergin (2021,
VLCC on HFO) are compared in `validation/marine_literature_comparison.py`
(datasets D9–D10; tests `tests/test_marine_literature.py`). Both are models,
so this is consistency, not validation, and their columns are not re-solved.

* **Exhaust (E1–E4).** From Luo & Wang's fuel and exhaust flows occs predicts
  5.57 % CO₂ wet against their 5.69 %, and the CO₂ flow to 1.5 %.
* **Regeneration (E70–E76, E68).** At their loadings (35 wt %, 0.308/0.481,
  2 bar) the loop gives 3.84 GJ/t with E68 against their 3.77 (5 K exchanger
  approach), 3.20 with E63. E68 is extrapolated from 30 to 35 wt % here and
  says so.
* **Net, not capture (E43).** Their Case 1 captures 73 % and reports 71 %
  less CO₂ with the same fuel, but leaves the plant 2.18 MWe short. Charged at
  the propulsion SFOC, the net reduction is **60 %**. Their Case 2 closes.
* **Heat.** Case 1 supplies its 7.8 MW reboiler from exhaust that holds only
  6.9 MW above 170 °C (the occs economizer limit); it needs 144 °C, which a
  diesel exhaust allows and an HFO one would not.
* **Their own books.** Loadings × L/G miss the captured CO₂ by +11 % and −9 %;
  Güler & Ergin's economizer heat (13.2 MW) would support ~7.8 GJ/t at their
  implied 58.5 % capture, at odds with their statement that waste heat limits
  it.
* **Conditioning energy per tonne:** 88–102 kWh/t to 100 bar dense (Luo),
  134.5 at 17.5 bar / −24 °C (Güler), against the occs input of 226 at
  7 bar / −49 °C — the order the storage temperatures predict. The occs sea-
  water pumping, 26.8 kWh/t on the reference case, is 4× Güler & Ergin's total
  pumps: occs rejects all cooling duty to sea water at 2.5 bar head, while
  they recover the condenser heat into the reboiler.

### 6.7 What verification at this level cannot do

None of the above says the model is *right about the world*. §6.5 compares it
against a second implementation, which is a real and demanding test, but two
codes can be wrong together — and where they share a data lineage, as occs and
the oracle now do, they will be.

The honest limitation to state is that **there is essentially no public
marine-condition absorber dataset with axial temperature profiles**. Validation
against experiment will have to be done at coal-flue-gas conditions
(10–14 vol % CO₂) and the extrapolation to ~4 vol % quantified and published as
a validity envelope. The nearer-term and cheaper step is to replace the
*equilibrium* target with measurement — Aronu et al. (2011) — which removes the
circularity above without needing a pilot plant.

---

## 7. Out of scope, stated explicitly

### 7.1 Not in release 1.0 at all

* **Aerosol-mediated amine emissions.** A research field in its own right,
  dependent on nucleation and particulate data this project will not have. E20
  gives an equilibrium vapour bound and nothing more.
* **Experimentally validated ship-motion effects.** There is no validated
  public correlation for packed-column performance under roll and pitch. When
  motion is added it will be represented as an *uncertainty interval* on
  effective area plus an explicit maldistribution parameter, clearly labelled
  unvalidated — not as a "derating factor", which would imply knowledge the
  field does not have.
* **Fully distributed dynamic column.** See below.

### 7.2 Why this release cannot produce transients

The time-scale hierarchy in a solvent capture plant is lopsided:

| State | Time scale |
|---|---|
| Gas-phase accumulation in packing voids | ~5–15 s |
| Liquid holdup within the packing | ~1–2 min |
| **Sump, tanks and circulation loop inventory** | **~50 min** |
| Column wall and solvent thermal mass | comparable or slower |

A validated pilot-plant study settled in ≈50 min against a total solvent
residence time of ≈52 min, *"strongly influenced by the liquid hold-up
throughout the plant's sumps and tanks"*, and reported that a tuned
equilibrium-based absorber gave sufficiently accurate plant-level transients.

Two consequences:

1. Treating the column as **pseudo-steady is the correct permanent
   architecture**, not a temporary simplification. The v2 dynamic work belongs
   in the **loop inventories and thermal mass** — a handful of ODEs wrapped
   around an algebraic column solve — not in making the column
   time-dependent. That is also exactly the structure an offline map generator
   or an FMU wants.
2. Because the solvent loop is a **boundary condition** in release 0.1, the
   dominant states are outside the boundary, so **this release must not be used
   to present load-following results**. It is a steady-state design tool.
   Related: the lean-loading input needs a feasibility check against the
   stripper that does not yet exist, or every downstream sizing result inherits
   an unachievable assumption.

Pseudo-steady is valid for at-sea load changes (minutes). It is **not** valid
for manoeuvring transients, start-up or shutdown.

---

## 8. Reference list

**Regulatory and statutory**
* IMO MARPOL Annex VI, EEDI/EEXI framework — fuel carbon factors `C_F` (E2).
* IMO MEPC: on-board carbon capture work plan; short-term measures (EEDI,
  EEXI, CII) currently give **no credit** for OCCS. The IMO Net-Zero Framework
  was approved April 2025, its adoption was postponed at the October 2025
  extraordinary session, and as of May 2026 adoption was targeted for MEPC 85
  in December 2026. *Re-check before publication — this is moving.*

**Thermophysical properties**
* Kobe and co-workers (*Petroleum Refiner*, 1949–1954), as tabulated in Çengel
  & Boles, *Thermodynamics: An Engineering Approach*, Table A-2c — ideal-gas
  heat capacities (E7).
* NIST Chemistry WebBook — Shomate heat-capacity data, used as the independent
  check on E7; enthalpy of vaporisation of water (E23).
* ISO 3046-1 / ISO 15550 — standard reference conditions for reciprocating
  engines (25 °C, 100 kPa, 30 % RH), the default intake air of E4.
* Wagner & Pruß / IAPWS-95 — water saturation line (E8).
* IUPAC standard atomic weights (2021) (`constants.MW`).
* Watson correlation — enthalpy of vaporisation scaling (E23).

**Absorption**
* Colburn (1939); Kremser (1930) — transfer-unit and stage solutions (E12).
* Onda et al. — random-packing mass transfer (release 0.3 candidate).
* Tsai (2011), *AIChE J.* — dimensionless effective-area model for structured
  packing (release 0.3 candidate).
* Wang, Song, Seibert & Rochelle (2016), *Ind. Eng. Chem. Res.* **55**(18),
  5373–5384 — dimensionless models for effective area and film coefficients
  (release 0.3 candidate).
* Bravo, Rocha & Fair — structured-packing mass transfer (release 0.3
  candidate).
* Billet & Schultes — film coefficients and pressure drop.
* Chinen et al. (2018) — regression of the above against pilot data, as used in
  IDAES.
* Hilliard thesis; Morgan et al. (2015) — MEA property parameterisation
  underlying the IDAES package targeted for release 0.2.

* Jiru, Eimer & Wenjuan (2012), *Ind. Eng. Chem. Res.* 51, 6958–6966 — N₂O
  analogy for aqueous MEA (E64), coefficients as implemented in IDAES.

**Operating profile [0.5]**
* Oh, Kim, Roussanaly, Anantharaman & Lim (2024), "Optimal capacity design of
  amine-based onboard CO₂ capture systems under variable marine engine loads",
  *Chem. Eng. J.* 483, 149136 — design-point versus off-design method,
  distributor turndown, bypass above design load (E110–E112), and the
  measured-exhaust case.
* IMO, *Fourth IMO GHG Study* (2020) — SFOC load dependence
  `0.455 L² − 0.710 L + 1.280`, after Jalkanen et al. (STEAM model); used for
  the shape of the illustrative small-vessel engine map.

**Membranes**
* Weller & Steiner (1950) — complete-mixing permeation model (E30).
* Review of hollow-fibre membrane-contactor modelling approaches — recorded for
  the resistance-in-series formulation, relevant only if the scope changes to
  contactors (§2.1).

**Software**
* IDAES-PSE (BSD-3-Clause) — `idaes/models_extra/column_models/`:
  `solvent_column.py`, `MEAsolvent_column.py`,
  `properties/MEA_solvent.py`. Used as the **verification oracle** and as the
  **porting source** for release 0.2. Never a runtime dependency.
* IPOPT (COIN-OR, EPL) with MUMPS or SPRAL — a fully open-source solver stack,
  needed only for the development-time IDAES oracle.

**Marine on-board capture**
* US MARAD / META, *Evaluation of Integrating Amine-Based Onboard Carbon
  Capture* (January 2025) — the reference vessel figures and the verification
  targets of §6.2.
* Published pilot-plant dynamic study of a post-combustion MEA plant — the
  ~50 min settling time and the sump/tank dominance cited in §7.2.

*(Full URLs are held in the project's review document rather than duplicated
here, so that there is one place to update them.)*

---

## 9. Roadmap out of release 0.1

| Release | Content | Gate |
|---|---|---|
| **0.2** | **Done:** speciation property package (§4.8) replacing the anchor-fitted VLE, with `ΔH_abs` predicted; solvent loop and stripper closed (§4.9) so reboiler duty and lean loading are predicted; selectable VLE front end keeping both models comparable; multicomponent cross-flow membrane cascade with interstage drying and recycle (§4.10). **Remaining:** thermodynamic test harness (flash, bubble point, single adiabatic stage); `CaptureUnit` frozen as a versioned interface | Gibbs–Helmholtz against calorimetry **passed**; cascade purity gate **passed** (96–98 % vs 95 % required) |
| **0.3** | **Done:** rate-based packed column (§4.13) with film transfer, `E_∞`-bounded enhancement and regime diagnostics, closed water balance, two energy balances, homotopy continuation; packing interface with Onda and lumped implementations (§4.11); three enhancement models (§4.12); tabulated liquid properties (§4.14); thermodynamic test harness. Gates 1–4 passed (§6.4). **Remaining:** the IDAES oracle comparison, which needs IDAES installed alongside; structured-packing correlations (Tsai, Billet–Schultes); rate-based absorber reachable from a case file rather than only the API | Analytic limit ✓; invariant ✓; observed order 0.98–0.99 ✓; bulge position ✓; **IDAES oracle outstanding** |
| **0.4** | **Done:** IDAES cross-check of the rate-based absorber on capture, rich loading and bulge magnitude *and position* (§6.5), with the axial convention derived from the solved profile rather than assumed; the VLE calibration replaced — temperature-dependent offsets (E67) fitted over 243 points spanning 40–120 °C, 20–40 wt % and loadings 0.10–0.50 — after the cross-check localised a 31-point capture deficit to the equilibrium rather than to transport; the screening correlation recalibrated to the same target so the two models are a meaningful cross-check; validation dataset register (`validation/datasets.md`) separating *measured* from *modelled* targets. **Remaining:** the calibration target is still a model, not measurement — replacing it with Aronu et al. (2011) is now the highest-value item; Weiland density/viscosity/surface-tension correlations; structured-packing correlations (Tsai, Billet–Schultes); rate-based absorber reachable from a case file | Capture gap vs oracle 31 → **12–15 points** ✓; bulge to **2.4 K and 5 points of height** ✓; `ΔH_abs` moved *into* the calorimetric band (83 kJ/mol) as an unfitted prediction ✓; **validation against measurement still outstanding** |
| **0.5** | **Done:** load-profile evaluation (§4.15, E110–E112): engine map from combustion inputs or measured exhaust, design at one load, fixed-geometry off-design operation with bypass and distributor turndown, waste heat at every load, profile totals by mass, design-load sweep; the rate-based absorber reachable from a case file through it; coloured-Jacobian Newton solver (~50× faster) and bicubic property table; the 0.4 review (§6.6) — waste-heat credit (E46), lean cooler and reflux (E73, E76), unit enforcement, fuel table, `c_p` cubic term, Henry's constant in the solution, membrane drying after compression (E38), and more. **Remaining:** measured VLE target (Aronu et al. 2011); pump and fan power; structured-packing correlations; engine and profile data for the partner's vessels | Profile totals asserted as mass sums ✓; design height reaches target ✓; turndown and bypass logic ✓; every review finding has a regression test ✓ |
| **0.6** | **Done:** integrated N_OG for curved lines (E12c); Henry's-law check (E102); screening–rate-based K_G a diagnosis (E116); solvent and sea-water pumps (E47–E48); measured exhaust in a single point (E4b); quasi-steady time series with display lag (E113–E114); Simulink load maps (E115); Anderson-accelerated cascade recycle (E39b); techno-economic screening (E120–E125); screening LCA (E130–E133); public design-column API; PFD generator. **Remaining:** the partner's engine and load data (real-vessel case); measured VLE calibration (Aronu et al. 2011); vendor or tool-based cost data; inventory-based emission factors; a membrane design sweep at 500 kW | Every 0.6 equation has a test; the E12c/E12 and Anderson/Picard equivalences asserted; 340 fast tests pass |
| **0.7** | Offline Simulink coupling: validated maps or a surrogate generated from the load-profile machinery, plus the quasi-steady + loop-inventory dynamic model, for the group's `Lib_NHB_v1` ship simulator | A map drives the existing ship model over a load transient |
| **1.0** | Stable API, constrained optimisation over the operating profile, full documentation, DOI release | — |
