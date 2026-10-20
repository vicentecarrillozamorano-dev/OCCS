# occs — on-board carbon capture and storage, open source

Simulation of ship-board CO₂ capture: aqueous-MEA solvent absorption and
gas-separation membranes, coupled to the ship's fuel, utilities and storage.

Part of the **ANILLO-CC** project. GPL-3.0 (see `LICENSE`; third-party notices in `THIRD_PARTY_NOTICES.md`).

**Release 0.6 — ship-side integration.** Steady state, evaluated across the
vessel's operating profile or a recorded time series, with pumps charged,
load maps for the Simulink ship model, and screening cost and LCA layers. See
[`docs/theory.md`](docs/theory.md) for the equation register, the source of
every correlation, and an explicit statement of what does and does not close,
and [`CHANGELOG.md`](CHANGELOG.md) for what changed.

---

## What this is, and what it is not

The contribution this project aims at is **not** an MEA absorber — validated
rate-based MEA models already exist under permissive licences. It is an open,
**marine-specific** model that couples capture to the ship: engine load,
exhaust backpressure, available waste heat and electrical margin, seawater
cooling, deck area and weight, voyage length and storage.

That focus shows up in the two things this package reports that a generic
absorber model does not:

**1. Net CO₂ reduction, not capture fraction.** In the reference case, **60 %
capture yields about 30 % net reduction** once the regeneration heat (less what
the spare exhaust heat covers) and the liquefaction power are paid for out of
the ship's own fuel. Reporting capture fraction alone overstates the benefit by
roughly a factor of two.

**2. Which constraint actually binds.** Column diameter is set by the *larger*
of the pressure-drop budget and the packing capacity limit, and the model says
which one it was — because those have different fixes.

### What release 0.6 added

```
occs run      cases/reference_ship.json            # one operating point
occs profile  cases/small_vessel_500kW.json        # design + load profile
occs series   cases/small_vessel_500kW.json examples/load_record_illustrative.csv --tau 3000
occs map      cases/small_vessel_500kW.json map.mat # Simulink / Lib_NHB_v1
occs pfd      cases/small_vessel_500kW.json pfd/    # draft PFDs (SVG)
occs econ     cases/small_vessel_500kW.json --sensitivity
occs lca      cases/small_vessel_500kW.json
occs diagnose cases/small_vessel_500kW.json         # Henry's law, K_G a
```

* **Curved lines in the screening absorber (E12c).** `N_OG` is integrated on a
  solute-free basis with the curved MEA equilibrium and the adiabatic liquid
  temperature profile, and a pinch *inside* the column is detected.
* **Why screening said 3.6 m and rate-based 10.6 m (E116).** The lumped
  `K_G a` is 2.5× the effective value of the Onda rate-based column; with the
  effective value the screening column is 8.7 m.
* **Henry's law at 6 % CO₂ holds to 0.2 % (E102)**; the real uncertainty is the
  Henry constant of the electrolyte solution, ~5 % from water's.
* **Pumps (E47–E48)**, **measured exhaust in one point (E4b)**, **recorded time
  series with a display lag (E113–E114)**, **Simulink maps (E115)**, **Anderson
  cascade recycle (E39b)**, **CAPEX/OPEX/cost per tonne (E120–E125)** and a
  **screening LCA (E130–E133)** — reference costs and emission factors are
  placeholders, and every report says so.
* **A public API** for the design column: `ProfileEvaluator.column_profile`,
  `rate_spec`, `solve_column`, `run_operating_points`.

On the illustrative 500 kW case the column designed at 75 % load now nets
**58.9 %** over the profile (60.7 % in 0.5, the difference being the pumps),
and costs a placeholder **~560 USD per tonne avoided** at 4000 h/year.

### What release 0.5 added

**The operating profile.** Every earlier result was one operating point. The
vessels this project is for — small craft below about 750 kW — spend much of
their time at low load, and a capture plant has to be judged over the
*profile*. `occs profile` sizes the column at a design load and then runs the
fixed geometry across the profile, varying only the solvent flow; exhaust above
the design load bypasses the column, and below the liquid distributor's turndown
the plant runs at its minimum solvent flow (or shuts down — both policies are
available). This is the method of Oh et al. (2024, *Chem. Eng. J.* 483, 149136).
The exhaust at each load comes from an **engine map** — SFOC, excess-air ratio
and temperature per load, or a **measured exhaust analysis** — and the
carbon-free exhaust heat available to the reboiler is evaluated at every load.

```
occs profile cases/small_vessel_500kW.json
occs profile cases/small_vessel_500kW.json --sweep 0.5 0.75 0.9
```

On the illustrative 500 kW case (placeholder engine data, stated as such in the
file) a column designed at 75 % load for 90 % capture captures 88.6 % of the
profile's CO₂ for a **net reduction of 60.7 %**. It is also 0.65 m × 10.6 m of
packing — the solvent route's height problem on a small hull, stated rather
than hidden.

**A review of 0.4, and the fixes.** Release 0.5 began with an independent
four-strand review that confirmed every finding by running code. The most
consequential: declared spare economizer steam was **never credited**; an
absorber without a stripper section got regeneration heat **for free**; bare
numbers in a case file were read **silently as SI**; the gas heat capacities
had **lost their cubic term** (CO₂ 7 % low at 800 K); the rate-based column used
**water's Henry constant** while documenting the solution's; LNG burned with
the MGO composition; the blower was sized on the hot exhaust; the membrane
cascade dried its gas at the wrong pressure with no energy charged. All are
fixed, each with a regression test, and the full list is `docs/theory.md` §6.6.

**A 50× faster column.** The rate-based absorber is now solved by damped Newton
with a coloured finite-difference Jacobian (18 evaluations per Jacobian whatever
the number of cells) on a bicubic property table. A tall near-pinch column that
took 35 s now takes 0.5 s, which is what makes a load profile affordable.

### What release 0.4 added

**A cross-check against a second, independent code.** Everything verified
before 0.4 tested occs against itself. Release 0.4 runs the same absorber duty
through the IDAES-PSE `MEAColumn` — a rate-based model validated by its authors
against the NCCC pilot plant — and compares capture fraction, rich loading, and
the magnitude *and axial position* of the temperature bulge.

**The result was a failure, and a specific one.** At the marine duty occs 0.3
captured 66 % where IDAES reached 98 %. Scaling both film coefficients by ten
moved occs only to 71 %, which settled the diagnosis: the column was
**equilibrium-pinched, not transport-limited**. The 0.3 VLE put the CO₂
back-pressure over lean solvent at 185 Pa, and 98 % capture from a 3.6 kPa
marine exhaust needs an outlet below 83 Pa — the target was *unreachable*, not
merely hard.

**The cause was the one thing the documentation had flagged and understated.**
Through 0.3 the VLE was calibrated to five order-of-magnitude anchor values
invented in release 0.1. They were too high by a factor of 25 at the lean end
and a factor of 23 at reboiler conditions, which had also been making the
stripper reach a lean loading of 0.068 that no MEA plant achieves.

**Recalibration.** The two calibrated `ln K` offsets are now temperature
dependent and fitted over 243 points spanning 40–120 °C, 20–40 wt % MEA and
loadings 0.10–0.50. The target is documented in `validation/datasets.md`, and
the honest caveat is stated there and everywhere it matters: **it is another
model, not experimental data.**

| | release 0.3 | release 0.4 | IDAES oracle |
|---|---|---|---|
| capture, marine duty | 0.62–0.66 | **0.82–0.86** | 0.977 |
| rich loading | 0.31 | **0.35** | 0.370 |
| bulge, Onda packing | 52.9 °C at 73 % | **56.4 °C at 75 %** | 58.8 °C at 80 % |
| lean loading, 120 °C reboiler | 0.068 | **0.240** | — |

The capture gap closes from 31 points to 12–15; the bulge is now reproduced to
2.4 K and 5 points of height, which for a quantity neither model was fitted to
is the stronger result. What remains is no longer thermodynamic — it is the
difference between occs's Onda correlations and DeCoursey enhancement and the
oracle's Tsai area and Billet–Schultes films.

**The heat of absorption is the check the fit did not get to choose.**
`ΔH_abs` is predicted by Gibbs–Helmholtz, not fitted, and the temperature terms
of the new calibration feed straight into it. It moved *into* the calorimetric
band: 82–85 kJ/mol at low loading against a reported 82–90.

### What release 0.3 added

**The rate-based absorber.** Release 0.1 lumped every resistance into one overall
coefficient and had no axial coordinate. Release 0.3 resolves the packing into
finite volumes with film resistances in series, a reaction-enhanced liquid film
bounded by the instantaneous-reaction ceiling, a **closed water balance**, and two
coupled energy balances.

So it predicts the temperature bulge **and where it is** — 53 °C at 48 % of
the packed height after the 0.4 recalibration — which is what pilot validation
actually tests. It also shows the water balance the screening model could only
flag: on marine exhaust the solvent warms above the gas inlet, so water
*evaporates out of the solvent*, roughly 970 kg/h on the reference case.

Three supporting layers arrived with it, each behind its own interface:
`packing/` (Onda plus a lumped implementation), `transport/` (three enhancement
models with regime diagnostics at every node), and a tabulated property layer
that made the column 5–6× faster with a measured 0.7% interpolation error —
against a VLE whose own uncertainty is ~20%.

Verification: the analytic gas-film limit to 1%, the discrete conservation
invariant at every face, and an **observed order of accuracy of 0.98–0.99** by
Richardson extrapolation. Two of those gates first failed because the *tests*
were wrong, both instructively — see `docs/theory.md` §6.4.

### What release 0.2 added

Two quantities stopped being inputs and became predictions.

**The heat of absorption.** The anchor-fitted correlation is replaced by a
reaction network — carbamate, bicarbonate, carbonate, protonation and water
dissociation, with published constants — whose temperature dependence *implies*
a heat of absorption. It predicts 87 kJ/mol at low loading falling to 69 near
α = 0.5, against a calorimetric 82–90 falling to 70–75, having been told
neither. In 0.1 the same comparison was an identity.

**The reboiler duty and the lean loading.** A regeneration loop now predicts
both, and checks that a requested lean loading is one the stripper can actually
deliver. This moved the reference case's net reduction from 29.6 % to 26.4 %;
the 0.4 recalibration moved it to 25.8 %, and the 0.5 waste-heat credit and
review fixes to 30.5 %.

The speciation model also supplies **free amine**, which no empirical VLE
correlation can, and which the rate-based model of 0.3 needs.

**A membrane cascade that actually works.** The binary single-stage permeator is
replaced by a multicomponent cross-flow cascade with interstage water knockout
and retentate recycle. Two things follow.

First, water. The quenched feed is saturated and water is the *fastest* species
through most polymeric membranes, so the first stage permeate is about as much
water as CO₂ — the first stage is largely a dehydrator. A binary CO₂/N₂ model
cannot represent that at all.

Second, and less comfortably: **modelling the membrane properly makes it look
worse.** The cascade reaches 96–98 % CO₂, against 16 % for the single stage, and
that is what liquefaction needs — but it costs interstage recompression on top of
a feed compressor that works on the whole exhaust, of which only 3.6 mol % is the
target.

| Technology | Capture | **Net CO₂** | Electrical |
|---|---|---|---|
| Solvent absorber | 60 % | **+30.5 %** | 536 kW |
| Membrane, binary single stage | 60 % | −12.9 % | 4 017 kW |
| Membrane cascade (multicomponent) | 80 % | **−44.0 %** | 6 883 kW |

The cause is concentration, not engineering: at equal recovery the same cascade
needs 834 kWh/t on a 12 vol % feed against 1 901 at 3.6 vol % (release 0.5 figures, with drying after compression charged). Gas-separation
membranes become interesting for OCCS only if the CO₂ is concentrated first.

### Release 0.2 is explicitly not

* not validated for absolute performance (release 0.4) — the VLE calibration
  target is still order-of-magnitude anchors, not digitised published data;
* optimistic on the stripper side — the equilibrium model is calibrated at
  40 °C, so reboiler-temperature behaviour is an extrapolation that over-predicts
  the CO₂ partial pressure by roughly 2–3× and therefore understates the duty;
* not able to produce transients — the dominant time constants live in the
  solvent loop, which is a boundary condition here. See
  [`docs/theory.md` §7.2](docs/theory.md); this matters, because it is the
  reason a pseudo-steady column is the *permanent* architecture rather than a
  temporary simplification.

Three model elements are **provisional** and say so at every level — in the
module docstring, in the data file, in every result object and in every printed
report. The CO₂–MEA equilibrium correlation is the weakest: see
[`docs/theory.md` §5.1](docs/theory.md).

---

## Install and run

Runtime dependencies are `numpy` and `scipy` only — no solver stack, no conda
requirement.

```bash
pip install -e .[dev]
occs run cases/reference_ship.json
```

or without installing:

```bash
PYTHONPATH=src python3 -m occs.cli run cases/reference_ship.json
```

### As a library

```python
from occs import Case, run, report

results = run(Case.from_json("cases/reference_ship.json"))

for key, r in results.items():
    print(report(r))
    print(key, "net CO2 reduction:", r.energy.net_reduction)
```

### Tests

```bash
python3 -m pytest tests -q -m "not slow"    # 319 tests, about 6 min
python3 -m pytest tests -q -m slow          # the VLE refit and the IDAES gates
```

### Optional: the IDAES cross-check

The external validation of §6.5 needs IDAES, which is **not** a runtime
dependency — occs never imports it. It installs with pip, no conda:

```bash
pip install -e ".[dev,validation]"
idaes get-extensions          # prebuilt IPOPT with the HSL linear solvers

python validation/oracle_comparison.py
```

Work using that IPOPT build must acknowledge *"HSL, a collection of Fortran
codes for large-scale scientific computation"*. Without IDAES the relevant
tests skip, and the committed results in `validation/results/` are still
checked against the tolerances release 0.4 claims.

---

## Architecture

The two capture technologies share no transport equations — a solvent absorber
is a reactive two-phase contactor, a gas-separation membrane is single-phase
permeation. What they share is the ship. So the interface is the architecture:

```
CaptureUnit.solve(exhaust) -> CaptureResult
    ├── ScreeningAbsorber        HTU–NTU, equilibrium pinch, ΔP/flood sizing
    ├── RateBasedAbsorber        finite volume, film transfer, bulge position
    ├── ScreeningMembrane        Weller–Steiner binary, analytic reference
    └── ScreeningMembraneCascade multicomponent cross-flow, drying, recycle
```

Everything above that interface — exhaust conditioning, blower, ship energy and
utility availability, liquefaction, voyage-coupled storage, reporting — is
shared. Adding a technology means implementing one method.

```
engine → quench → blower → CaptureUnit → storage → ship energy books
 E1–E4   E21–E23    E24     E10–E20 / E30–E35   E50–E54    E40–E45
```

### Project conventions

* **Units at the boundary only.** Case files are unit-aware; everything inside
  is plain SI floats. Nothing unit-bearing enters a solver.
* **No equation exists only in code.** Every equation carries an `E<n>` tag
  cross-referenced to the register in `docs/theory.md`, and
  `tests/test_documentation.py` fails the build if the two drift apart.
* **Extrapolation is an error, not a warning.** Correlations raise outside
  their stated validity; `strict=False` makes a deliberate extrapolation
  visible at the call site.
* **Every result declares its own simplifications** in a `provisional` list
  that is printed with the report.

---

## Two findings from the reference case

Both are pinned as tests, so a future change that quietly reverses them will
fail the build.

**Marine exhaust is dry enough that the quench evaporates rather than
condenses.** At λ ≈ 4 the combustion water is diluted to ~2.7 mol %, putting the
exhaust dew point near 23 °C — *below* a 40 °C quench outlet. A seawater
direct-contact cooler therefore adds ~2 000 kg/h of water instead of removing
it, reversing the sign of the water balance relative to a coal plant. Most of
the coal-flue-gas intuition about quench design does not transfer.

**A single-stage polymeric membrane on ~3.6 vol % CO₂ is net negative.** The
model returns 16 % permeate purity and ~1 600 kWh/t, so the system emits more
than it captures. This is a screening conclusion rather than a defect: at
4 vol % and near-atmospheric pressure the CO₂ partial pressure is ~4 kPa, and no
selectivity compensates for the missing pressure ratio. It is what motivates
the multi-stage cascade of release 0.2.

---

## Verification

Analytic limit cases, not just regression baselines:

* the log-mean driving force must reduce **exactly** to Colburn's closed form
  when the equilibrium line passes through the origin;
* the Weller–Steiner root must reduce to the selectivity-limited result as the
  pressure ratio grows without bound;
* enthalpy must be the exact integral of the heat capacity used elsewhere;
* the equilibrium correlation must satisfy Gibbs–Helmholtz against the heat of
  absorption used in the energy balance, to 1e-10.

Plus module-level reproduction of published figures from the US MARAD/META
on-board capture assessment: exhaust CO₂ mole fraction (a prediction, not an
input), parasitic CO₂, net reduction, and storage tank volume.

And, since release 0.4, a cross-check of the whole rate-based absorber against
the IDAES-PSE `MEAColumn` on capture fraction, rich loading, and the magnitude
*and axial position* of the temperature bulge. See
[`docs/theory.md` §6](docs/theory.md) and
[`validation/datasets.md`](validation/datasets.md), which records for every
external target whether it is **measured** or **modelled** — a distinction that
matters here, because the current VLE calibration target is a model.

---

## Citing and contributing

Cite the DOI release when one exists; until then cite this repository and the
release tag. Contributions are welcome, with one rule: **every correlation must
arrive with its source, its validity envelope and a test.**

Adapted from IDAES-PSE (BSD-3-Clause) where noted in `docs/theory.md`; that
notice is retained in `THIRD_PARTY_NOTICES.md` and wherever anything is ported.
