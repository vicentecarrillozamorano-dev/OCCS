# Changelog

## 0.8.0 (in progress) — the tug study (7 October 2026)

### Why

At the meeting of 7 October THEMS narrowed the case to a **harbour tug** and
asked, for every alternative, for its **volume, mass, plan area and location**
on board, and doubted that a liquefaction plant fits a small vessel. J. Pérez
also indicated that the air-to-fuel ratio of their engines stays constant with
load. Real data wait for the NDA, so this release builds the machinery on a
public proxy tug.

### Added

* **E150–E155 — `occs.layout` and `occs layout case.json`**: equipment list
  (absorber with sump, distributors, wash and top allowances; quench; stripper
  sized on its vapour load; reboiler, lean/rich exchanger, lean cooler,
  condenser and exhaust-gas boiler from `A = Q/(U ΔT_lm)`; solvent inventory
  tanks; blower, pumps and CO₂ compression skids; CO₂ tank) with height, plan
  area, volume, dry and operating mass, and a fit check against an optional
  `vessel` section. All allowances PLACEHOLDER (`layout` section; theory.md
  §4.22).
* **E55–E58 — storage modes** (`storage.mode`): `refrigerated` (unchanged
  default), `pressurised` (compression to the saturation pressure at the
  sea-water condensing temperature, no refrigeration, tank steel from Barlow)
  and `compressed_gas` (Peng–Robinson density).
* **Proxy tug cases** `cases/tug_man_d2676_478kW.json` (excess air rising at low
  load, as the public data suggest) and `..._afr_const.json` (λ = 1.562 at every
  load, as J. Pérez indicated): MAN D2676 LE425 with an ESTIMATED 10 % idle
  point, PLACEHOLDER harbour-tug profile of 2 600 h/y, daily offload,
  pressurised storage. `examples/tug_study.py` writes
  `examples/results/tug_study.json`.
* Units `kg`, `t`, `W/(m2 K)`, `m2/m3`.
* `tests/test_tug_layout.py` (16 tests).

### Fixed

* **Rate-based solver robustness.** A line-search trial that stepped to an
  unphysical temperature raised `math domain error` in the Henry mixing rule
  and aborted the whole profile (constant-λ tug at 25 % load); trial failures
  now reject the step. A failed warm start now retries the cold Newton
  homotopy before the least-squares fallback: one solve went from 163 s to 2 s
  with the same answer.
* **`_required_solvent` stops at design flow / turndown.** Below it the plant
  runs at the minimum flow anyway, so modes and `L_max` are unchanged; the
  search no longer solves solvent-starved columns.

### Results (proxy tug, PLACEHOLDER profile, 90 % design capture)

| Case | Design load | D × Z | Capture / net over the profile | Volume / operating mass |
|---|---|---|---|---|
| λ rising at low load | 50 % | 0.50 × 10.5 m | 83.4 / 67.3 % | 24 m³ / 12.2 t |
| λ rising at low load | 75 % | 0.55 × 10.1 m | 89.2 / 70.4 % | 30 m³ / 15.5 t |
| λ constant | 50 % | 0.43 × 9.9 m | 79.6 / 59.5 % | 22 m³ / 11.2 t |
| λ constant | 75 % | 0.52 × 9.9 m | 89.3 / 65.2 % | 29 m³ / 15.1 t |

A constant air-to-fuel ratio keeps the exhaust at 8.7 % CO₂ at idle, but the
smaller exhaust flow gives less waste heat (14 vs 29 kW at 10 % load), so the
net reduction is LOWER, not higher. The absorber sets the height (about 15 m
with allowances for 90 % capture; 9.7 m for 70 %). Daily offload needs only
0.75 t of CO₂ per day: 0.7 m³ refrigerated, 1.1 m³ pressurised (1.8 t of
steel, 81 instead of 226 kWh/t) or 5.2 m³ as gas at 50 bar.

## 0.7.0 (in progress) — the VLE against measurement (25 September 2026)

### Why

Through 0.6 the equilibrium was calibrated to the IDAES model surface D1, and
the only external check of it was that same package's column — a circularity
`validation/datasets.md` had flagged since 0.4. The first comparison against
**measured** data (verification cases V1, V2, V8) showed the circularity was
hiding real errors, and that the 0.6 reboiler duty was close to plant data
partly by cancellation. See `docs/theory.md` §6.9.

### Added (7 October 2026) — loop dynamics

* **E140–E146 — `occs.dynamics` and `occs dynamic`**: rich and lean
  inventories, an equilibrium-limited stripper, a heat-supply lag, cold start
  and standby, around the rate-based E110 column tabulated on load × lean
  loading. From `prototypes/loop_dynamics`. Inventory, lag and cool-down
  defaults are PLACEHOLDERS (theory.md §4.21). Tests `tests/test_dynamics.py`
  (verification cases I1, I2, I3, I6, I9).
* Results, 500 kW illustrative case: quasi-steady over-predicts the captured
  CO₂ by 0.48 % on a 90 → 50 → 90 % cycle and 0.62 % on the example record
  (peak 1.4–1.6 points); a 4-h stop costs 0.33 GJ and 0.08 t of CO₂.

### Changed (7 October 2026)

* **E114 lags the reboiler heat only** (`evaluate_series(..., lag_capture=False)`).
  Lagging the capture was 8–14 points off the loop model at peak, worse than
  no lag. `--tau` of `occs series` now documents this.

### Added

* **Measured datasets D4–D7**, transcribed with source and measured/modelled
  status on every row: CO₂ solubility of Aronu et al. (2011, with the 2012
  corrigendum) and Jou et al. (1995) in `validation/data/measured_mea_vle.csv`;
  the calorimetry of Kim & Svendsen (2007) in `measured_mea_dh_abs.csv`; the
  TCM 2015 MEA baseline (Faramarzi et al. 2017) and the Kaiserslautern
  reference experiments (Notz et al. 2012) in `validation/loop_plant_comparison.py`
  (datasets D7–D8).
* **E68 — calorimetric heat of absorption** (`occs.properties.mea_calorimetry`):
  `ΔH(T) = 83.15 + 12.80 t + 12.68 t²` kJ/mol, `t = (T − 313.15)/80`, fitted to
  the plateau branch of Kim & Svendsen; residual 3.8 kJ/mol; strict validity
  313–393 K, loading 0.04–0.44, 30 wt % measured (28–32 wt % admitted as a
  stated assumption, for the nominal-30 % solutions plants run).
* **`stripper.dh_desorption`** case option: `"calorimetric"` (E68, default) or
  `"gibbs_helmholtz"` (E63, the 0.6 behaviour). Reported in the loop section of
  every report and in the defaults list when not given. Up to 5 K above the
  data (real sumps run at 121–125 °C) E68 is extrapolated with a warning.
* `calibration_target("measured" | "idaes")`: the IDAES target stays selectable.
* **V10 — published marine studies** (`validation/marine_literature_comparison.py`,
  `tests/test_marine_literature.py`, datasets D9–D10, theory.md §6.10): Luo &
  Wang (2017) and Güler & Ergin (2021), model-to-model. Exhaust CO₂ within 2 %;
  SRD at Luo & Wang's loadings within 2 % with E68; their Case 1 (73 % capture,
  71 % reported) is a **60 % net reduction** once its 2.18 MWe shortfall is
  charged. Their published books, and what cannot be compared, are recorded.
* `validation/measured_vle_comparison.py`, `validation/loop_plant_comparison.py`
  and their records; `tests/test_measured_vle.py`, `tests/test_loop_plants.py`.
* `validation/verification_matrix.md`, `docs/PLAN_0.7_mientras_cliente.md`,
  `docs/data_request_client.md`.

### Changed

* **E67 refitted to measured p\*** (51 points, 30 wt %, 40–120 °C). By region
  over all 145 measured points: rich absorber end +0.39 → −0.03 in ln p\*;
  lean end −0.29 → −0.21 (structural for two offsets on ideal activities, and
  pinned in a test); 15 and 45 wt % carry a bias of −0.36 / +0.25.
* **The screening VLE is re-anchored** to the 22 measured 40 °C, 30 wt % points,
  so it stays comparable with the speciation model.
* **The reboiler heat of desorption is E68 by default.** E63 is 14–16 kJ/mol
  low at 120 °C (90 vs ~109 kJ/mol at the stripper loading).

### Results

| | 0.6 | 0.7 |
|---|---|---|
| reference ship, absorber net reduction | 29.3 % | **27.7 %** |
| reference ship, specific reboiler duty | 4.50 GJ/t | 4.81 GJ/t |
| reference ship, lean loading (120 °C, 1.9 bar) | 0.240 | 0.229 |
| 500 kW profile, design 75 %: net reduction | 58.9 % | **56.9 %** |
| 500 kW profile: packed height | 10.57 m | 10.69 m |
| 500 kW profile: reboiler heat over 1 000 h | 791 GJ | 837 GJ |
| MAN D2676 LE425 profile, design 75 %: net | 64.7 % | **62.8 %** |
| TCM baseline SRD (measured 3.62 GJ/t), default top approach | 4.02 (+11 %) | 4.45 (+23 %) |
| TCM baseline SRD, measured stripper top | 3.33 (−8 %) | **3.79 (+4.6 %)** |
| Notz exp 1 / exp 2 SRD (measured 5.01 / 3.98), defaults, exchanger 5–10 K | — | 4.43–5.24 / 4.01–4.59 |

The two changes pull in opposite directions (the refit alone would have raised
the reference figure to 30.5 %); the heat of desorption is the larger.

### Fixed

* `tests/test_documentation.py::test_modules_carry_reference_sections` failed
  on Windows: module paths were compared with backslashes.
* `tests/test_loop.py::test_stripping_steam_grows_with_reboiler_temperature`
  stripped a 0.45 rich solvent at 100 °C and 1.9 bar, which the measured VLE
  (lean ≈ 0.49 there, as Jou et al. measure) shows is impossible; now 0.52.
* `tests/test_speciation.py`: the claim that the predicted ΔH falling with
  loading is "the stronger evidence" is withdrawn — the calorimetry is flat to
  α ≈ 0.5 at 40 °C; the test now checks the plateau and pins the early fall.

### Known limitations

* **The stripper-top approach (E72) is plant-specific.** The overhead water
  of the V8 plants implies ~9 K (Notz 1), ~14 K (Notz 2) and ≤ 20 K (TCM);
  the default stays at 15 K, and 9–20 K goes to the Monte Carlo (0.9-T3).
  TCM's sump-to-overhead 25 K reproduces its duty only by compensation.
* E72 sets the stripping steam from the top pinch only: at hard stripping
  (Notz exp 1, lean 0.267) the steam is ~40 % below the authors' balance.
* E68 covers 30 wt % only, and the loading plateau only to 0.44 at 120 °C.
* The absorber keeps the E63 heat, which is 4–6 kJ/mol high below α = 0.3.
* The occs half of `validation/results/oracle_comparison.json` was produced
  with the 0.6 calibration and is now stale (the record says so, and its fast
  tests only read it). Regenerating it needs the `[validation]` extra (IDAES,
  pyomo). With the calibration no longer sharing IDAES lineage, the new gap
  against the oracle will be an independent check for the first time.
* README and `docs/PLAN_hacia_1.0.md` §1 still quote the 0.6 figures.

---

## 0.6.0 — ship-side integration (23 September 2026)

### Why

The week-6 review against the project Gantt found the model ahead of plan and
the integration behind it: no Simulink blocks, no costs, no LCA, and a
screening absorber that disagreed with the rate-based one by a factor of
three in height. It also raised two questions: whether the log-mean driving
force of E12 was good enough for curved lines, and how accurate Henry's law is
at 6 % CO₂.

### Added

* **E12c — integrated N_OG** for curved operating and equilibrium lines on a
  solute-free basis; the default (`absorber.ntu_method = "integral"`), with
  E12 kept as `"logmean"` and reported alongside. Detects interior pinches.
* **E102 — Henry's-law check** (`occs diagnose`): virial fugacity coefficient
  (Tsonopoulos), Poynting factor, and the solution/water Henry ratio of E64.
* **E116 — effective K_G a** of a rate-based column and the screening height
  it implies (`occs diagnose`).
* **E47–E48 — solvent and sea-water pumps**, charged in the chain and the load
  profile; case section `auxiliaries`.
* **E4b — measured exhaust in the single-point `engine` section**, shared with
  the engine map and the time series.
* **E113–E114 — quasi-steady time series** (`occs series`): CSV of load or of
  measured exhaust, windowed on molar flows; optional first-order display lag.
* **E115 — load maps for Simulink** (`occs map`, `.mat` or `.csv`) for a masked
  NHB block drawing `i = P_el/V_bus`.
* **E120–E125 — techno-economic screening** (`occs econ`): capacity-scaled
  CAPEX, OPEX, CRF, cost per tonne captured and avoided, tornado sensitivity;
  case section `economics`. Reference costs are PLACEHOLDERS.
* **E130–E133 — screening LCA** (`occs lca`): well-to-tank fuel, solvent supply,
  embodied steel and membrane; case section `lca`. Factors are PLACEHOLDERS.
* **Public design-column API**: `ProfileEvaluator.quenched_gas`, `rate_spec`,
  `solve_column`, `column_profile` (→ `ColumnProfile`), `run_operating_points`.
* **`occs.pfd`** (`occs pfd`): draft PFDs with stream tables, drawn from a run.
* `examples/load_record_illustrative.csv`.

### Changed

* **E39b — the cascade recycle is Anderson-accelerated** (depth 5), Picard kept
  as `recycle_accelerator = "picard"`. Same fixed point; 16 instead of 274
  sweeps on the 500 kW case, and convergence at CO₂/N₂ selectivity 100–200
  where 0.5 failed after 600.

### Results

| | 0.5 | 0.6 |
|---|---|---|
| reference absorber net reduction | 30.5 % | **29.3 %** (pumps 69 kW) |
| reference screening packed height | 1.65 m | 1.49 m (E12c) |
| 500 kW absorber net reduction, single point | 61.8 % | **60.5 %** |
| 500 kW profile net reduction, design at 50 / 75 / 90 % | 56.6 / 60.7 / 62.3 % | **54.9 / 58.9 / 60.5 %** |
| 500 kW screening height (lumped K_G a) | 3.61 m | 3.48 m; **8.73 m** with the effective K_G a of E116 |
| cascade recycle sweeps, 500 kW exploratory case | 274 | **16** |

### Known limitations

* Cost and emission factors are placeholders; they make the machinery run,
  they are not results.
* The screening `kga` default is left at 5×10⁻⁴ for reproducibility, although
  E116 shows it is ~2.5× optimistic for 25 mm random packing.
* The time series is a sequence of steady states; the lag is a display filter.
* Membrane maps size each load on its own (an envelope, not a fixed plant).
* Still no measured VLE calibration and no partner engine or load data.

---

## 0.5.0 — load-profile evaluation, and a review of 0.4 (23 September 2026)

### Why

The ANILLO-CC target vessels are small craft with engines below about 750 kW
that spend much of their time at low load. Every result through 0.4 was one
operating point. And a release that adds capability on top of unreviewed code
compounds its errors, so 0.5 began with an independent review of 0.4.

### Added — the operating profile (`occs profile`, `occs.profile`, E110–E112)

* **Engine map**: SFOC, excess-air ratio (or exhaust flow) and temperature per
  load, or a **measured exhaust analysis** per load; interpolated, never
  extrapolated.
* **Design and off-design** after Oh et al. (2024, *Chem. Eng. J.* 483,
  149136): size the column at a design load, then hold the geometry and vary
  only the solvent flow across the profile; bypass exhaust above the design
  load; respect the liquid distributor's turndown below it (`min_solvent` or
  `shutdown`).
* **Waste heat at every load** (E46), so the carbon-free share of the reboiler
  duty falls as the exhaust cools at low load.
* **Profile totals by mass** (E112) and a **design-load sweep**
  (`--sweep 0.5 0.75 0.9`) — the capacity question.
* Two cases: `small_vessel_500kW.json` (ILLUSTRATIVE — placeholder engine and
  profile data, IMO Fourth GHG Study SFOC shape) and
  `oh2024_container_lng.json` (Oh et al. Table 3 exhaust, measured form).
* The rate-based absorber is now reachable from a case file, through this.

### Changed — performance

* The rate-based absorber is solved by **damped Newton with a coloured
  finite-difference Jacobian** (18 residual evaluations per Jacobian, whatever
  the number of cells); trust-region least squares is kept as a fallback. A
  12 m column went from 35 s to 0.5 s cold and from 8 s to 0.1 s warm; the fast
  test suite from 13 to under 6 minutes.
* The property table uses **bicubic splines** (C², p* error 0.013 % instead of
  0.7 %), and a `warm_start` argument reuses a neighbouring solution.

### Fixed — confirmed by the review, each with a regression test

Critical / major:
* An absorber in loop mode with **no `stripper` section got regeneration heat
  free** (net 48 % instead of 26 %). Now a `CaseError`.
* Declared **spare economizer steam was never credited**; every joule of
  reboiler heat burned boiler fuel. New E46 credit, bounded by the spare
  capacity AND by the heat the exhaust can give above the acid-dew-point limit.
  `waste_heat_credit = false` still reproduces the MARAD/META accounting.
* **Bare numbers in a case file were read silently as SI.** Dimensional inputs
  now require a unit; approach temperatures must be in K.
* The ideal-gas **c_p polynomials had lost their cubic term** (and were
  misattributed to NIST): CO₂ 7 % low, N₂ 4 % high at 800 K. Restored; now
  within 0.7 % of NIST Shomate over 500–1200 K.
* The rate-based column used **water's Henry constant** while documenting the
  solution's. Now the N₂O analogy of Jiru et al. (2012), matching IDAES to
  7×10⁻⁵.
* **LNG was burned with the MGO composition** (exhaust CO₂ 15 % high);
  **VLSFO raised KeyError**; unknown fuels fell back to MGO silently.
* The **blower was sized on the 340 °C exhaust** instead of the quenched gas.
* The rate-based **cooling duty** was 1.9× the solvent's heat gain; the loop's
  **lean cooler** (E76) and **reflux reheating** were missing; `T_rich` was
  ignored.
* Membrane cascade: water knockout at the **permeate** pressure with **no
  energy charged**, a **3× supersaturated** stage-1 feed, recompression charged
  on the dried flow (E38 rewritten); `solve()` **mutated the caller's spec**; an
  unreachable recovery target was dropped silently.
* The property table mixed VLE models in a "screening" run and **clamped
  silently** outside its grid.
* The E82 adiabatic stage **left the gas out** of its energy balance.
* The IDAES **BSD-3 notice was missing** from LICENSE.

Minor: humid intake air (ISO 3046-1 default); screening VLE refuses other
solvent strengths; validity checks in the inverse VLE; fresh solvent solvable;
bottom-bulge warning by cell index; NaN residuals rejected; the lean-loading
fixed point raises instead of returning its last iterate; MEA-loss bound at the
column top; CLI `--only cascade`; report shows the case's VLE model and every
default used; bounded warm-start cache; homotopy scaling as documented.

Documentation: the stale "stripper 2–3× optimistic" warning on every result is
gone; the Ma'mun check is corrected to 0.374 (7 % low, not "under 4 %"); a
bulge-convention story quoting figures no committed case reproduces is
corrected; theory.md §6.6 lists every finding.

### Changed — results

| | 0.4 | 0.5 |
|---|---|---|
| reference absorber net reduction | 25.8 % | **30.5 %** (waste-heat credit, blower, baseline) |
| reference specific reboiler duty | 4.36 GJ/t | 4.50 GJ/t (reflux reheating) |
| oracle cross-check, lumped / Onda capture | 0.860 / 0.824 | 0.857 / 0.820 (Henry) |
| membrane cascade net | −45.5 % | −44.0 % |

### Known limitations

* The VLE calibration target is still a model (IDAES), not measurement.
* Pump and fan power other than the blower are not charged — more significant
  on a 500 kW vessel than on a 6.5 MW one.
* The small-vessel case is illustrative; it needs the partner's engine data and
  load record.
* The load profile is a sequence of steady states.

---

## 0.4.0 — external validation and a recalibrated VLE (22 September 2026)

### The finding

Release 0.4 ran the occs rate-based absorber and the IDAES-PSE `MEAColumn`
through the same marine duty for the first time. occs captured 66 % where IDAES
reached 98 %.

Scaling both film coefficients by three and then by ten moved occs to 70 % and
71 %. That settled the diagnosis: the column was **equilibrium-pinched, not
transport-limited**. The release 0.3 VLE put the CO₂ back-pressure over lean
solvent at 185 Pa, and 98 % capture from a 3.6 kPa marine exhaust needs an
outlet below 83 Pa — the target was unreachable with any amount of packing.

The cause was the calibration target: five order-of-magnitude anchor values
invented in release 0.1 and carried forward, which the data file had flagged as
provisional and which turned out to be high by a factor of **25** at the lean
end and **23** at reboiler conditions.

### Changed

* **VLE calibration (E67).** The two `ln K` offsets are now temperature
  dependent, `a + b(1000/T − 1000/T_ref)`, fitted over 243 points spanning
  313–393 K, 20–40 wt % MEA and loadings 0.10–0.50. rms ln-residual 0.056
  against 0.104 before, over a domain 50× larger. The carbamate offset falls
  from a factor of 76 on K to a factor of 4.0.
* **Screening correlation** recalibrated to the same target, so the two VLE
  models now agree within 19 % rather than agreeing because they shared a bad
  input. Its constant `ΔH_abs` is now 82.5 kJ/mol, regressed from the target's
  own temperature dependence.
* **Stripper.** Predicted lean loading at 1.9 bar and 120 °C moves from 0.068 —
  which no MEA plant achieves — to **0.240**. Specific reboiler duty 4.24 →
  4.36 GJ/t, now reached from a physical lean loading.
* **Reference case.** Net CO₂ reduction 26.4 % → 25.8 %; rate-based absorber
  capture 0.66 → 0.86; bulge 51 °C at 54 % → 53 °C at 48 %.
* **`mea_speciation.calibration` now takes a temperature.** The only breaking
  API change.

### Added

* `validation/reference/extract_idaes_vle.py` and `validation/data/idaes_mea_vle.json`
  — the calibration target, regenerable and committed.
* `validation/reference/idaes_oracle.py`, `validation/oracle_comparison.py`,
  `validation/results/oracle_comparison.json` — the cross-check and its record.
* `validation/datasets.md` — a register of every external target, stating for
  each whether it is **measured** or **modelled**.
* `tests/test_oracle.py` — skips cleanly without IDAES; the checks on the
  committed record still run.
* `mea_speciation.calibration_residuals()` — error against the target broken
  down by operating region, because the average hides the corner that matters.
* `idaes-pse` as an optional `[validation]` extra. It is never imported at
  runtime.
* A `slow` pytest marker.

### Verified

* Capture gap against the oracle: 31 points → **12–15**.
* Bulge reproduced to **2.4 K and 5 percentage points of height** (Onda run),
  for a quantity neither model was fitted to.
* `ΔH_abs`, a prediction and not part of the fit objective, moved **into** the
  calorimetric band: 82–85 kJ/mol at low loading against a reported 82–90. At
  α = 0.5 it is 62 kJ/mol, about 3 kJ/mol below the reported band — recorded,
  not explained away.
* 267 tests pass.

### Known limitations

* **The calibration target is a model, not a measurement.** Agreement with the
  IDAES oracle on the equilibrium is now close to a check that the fit
  converged, because both share that lineage. This is stated in
  `validation/datasets.md` D2 and in `docs/theory.md` §6.5. Replacing the
  target with the measured isotherms of Aronu et al. (2011) is the highest-value
  outstanding item in the project.
* The residual 12–15 points of capture gap are transport-side: occs uses Onda
  random-packing correlations and DeCoursey enhancement, the oracle uses Tsai
  area and Billet–Schultes films.
* Liquid density, viscosity and surface tension are still constants, not
  Weiland-type correlations.
* The rate-based absorber is still API-only, not reachable from a case file.

---

## 0.3.0 — rate-based absorber

Finite-volume counter-current column with film resistances in series,
`E_∞`-bounded reaction enhancement with regime diagnostics, a closed water
balance and two coupled energy balances. Packing interface with Onda and lumped
implementations; three enhancement models; tabulated liquid properties.
Verification gates: analytic gas-film limit to 1 %, discrete conservation
invariant, observed order of accuracy 0.98–0.99 by Richardson extrapolation,
interior temperature bulge with a position.

## 0.2.0 — speciation VLE and a closed solvent loop

Reaction-network property package replacing the anchor-fitted correlation, with
`ΔH_abs` predicted rather than specified. Solvent regeneration loop predicting
reboiler duty and achievable lean loading. Multicomponent cross-flow membrane
cascade with interstage water knockout and retentate recycle.

## 0.1.0 — screening model

Transfer-unit absorber, Weller–Steiner single-stage permeator, ship energy and
CO₂ accounting, storage and voyage model, case files and reporting.
