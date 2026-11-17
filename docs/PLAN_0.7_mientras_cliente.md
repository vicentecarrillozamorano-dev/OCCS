# occs 0.6 → 0.7+ : plan while waiting for the client's data

## Context

occs 0.6.0 is a steady-state, ship-coupled OCCS simulator (MEA screening/rate-based absorber, membrane single stage/cascade, loop, liquefaction, net-CO₂ books, profile/series/maps, placeholder econ/LCA). The v1.0 roadmap (`occs/docs/PLAN_hacia_1.0.md`, identical copy at `OCCS/PLAN_occs_hacia_1.0.md`) budgets ~60–70 h until 13 Nov. Several [D] tasks depend on the client (partner): engine map, load/start-stop record, utilities, space/weight, and cost quotations. This plan (1) re-sequences the roadmap so that nothing waits on the client, (2) turns verification into a concrete matrix of cases with the sources/papers Felipe can supply, and (3) classifies open challenges into **model assumptions**, **uncertainty of results**, and **specific costs**, so each one has an owner task and a way of being reported.

Documents read: `occs/README.md`, `CHANGELOG.md`, `docs/theory.md` (§0–3, §4.15–4.20, §5–9), `docs/PLAN_hacia_1.0.md`, `validation/datasets.md`, `prototypes/loop_dynamics/README.md`, `examples/README.md`.

---

## 1. What blocks on the client, and what does not

| Blocked on client | Why | Stand-in while waiting |
|---|---|---|
| 0.8-T1 real-vessel case | engine map, load record, utilities, space | **Public-proxy vessel** from a manufacturer datasheet (see V12) + a data-intake template so the real data drops in |
| Starts/stops per year (5–17 % of annual capture) | only an operating record gives it | Treat `starts_per_year` and `standby_policy` as inputs; report a sensitivity band |
| Waste-heat / EGHRU assumption (up to ⅔ carbon-free reboiler heat) | ship-specific | Report both `waste_heat_credit = true/false` |
| Cost quotations (0.9-T2 partly) | vendor/yard data | Literature-sourced costs with per-item citation + intervals (0.9-T3) |

Not blocked (can proceed now): 0.7-T1/T2/T3/T5, 0.7-T4 (needs N. Estay, not the client), 0.8-T2..T6, 0.9-T1/T3, 1.0-T1..T4.

## 2. Re-sequenced work (client-independent first)

**Step 0 — housekeeping (0.5 h).** Branch `0.7-dynamics`; run `pytest -m "not slow"` (baseline 340); re-run `prototypes/loop_dynamics` and diff against `metrics.json`. Fix doc drift found while reading: README says "319 tests, ~6 min" (plan says 340, ~4 min); README example `occs series … --tau 3000` promotes the lag the plan says is wrong; theory.md §9 row 0.7 is older than the plan; §6.8 precedes §6.7.

**Week 7–8 — occs 0.7 (≈16 h without client, +6 h with N. Estay)**
1. **0.7-T2 first** (2 h): E114 lag applied only to `Q_reb`/heats; warning if requested on capture; update README/notebook §9. Stops misleading figures immediately.
2. **0.7-T1** `occs.dynamics` (8 h), E140–E144, reusing `export.py` (2-D table), `loop.solve_loop` (tabulated regenerator heat, replacing the prototype's quadratic fit), `timeseries.windows_from_rows`/`lag` (E113–E114) for input handling.
3. **0.7-T3** `occs map --dynamic` (3 h) on top of `export.write_map`.
4. **0.7-T5** start-up/stop (3 h), E145–E146, with `starts_per_year` a case input and detection from CSV (load ≈ 0) — so it works with synthetic data now and client data later.
5. **0.7-T4** NHB block (6 h) when N. Estay is available; fallback: ship `.mat` + minimal Simulink test model.

**Week 9–10 — occs 0.8 (≈19 h without client)**
6. **0.8-T1a (new, 2 h)**: public-proxy small vessel (400–800 kW high-speed marine diesel from a manufacturer project guide) in the **measured-exhaust** engine-map form, plus `docs/data_request_client.md` (fields, units, CSV columns of `examples/README.md`) so the client's data replace the proxy in one file. 0.8-T1 proper shrinks to ~1 h when data arrive.
7. **0.8-T5 pulled forward** (3 h): Aronu 2011 VLE — highest-value item per `datasets.md`; single-file change (`validation/data/…json` + `mea_speciation.fit_offsets()`).
8. **0.8-T3** scale rules + packing-dependent K_Ga via E116 (4 h); **0.8-T2** scale family + `occs scale` (5 h); **0.8-T4** Tsai/Billet–Schultes (4 h); **0.8-T6** membrane fixed-plant sweep (3 h).

**Week 11 — occs 0.9 (≈13 h)**
9. **Verification suite** (0.9-T1 expanded, 6 h): `validation/verification_matrix.md` + one script/test per case below, each registered in `datasets.md` as *measured* or *modelled*.
10. **0.9-T2** literature costs/LCA factors with citations (3 h), **0.9-T3** Monte Carlo over the uncertainty list of §4 (3 h).

**Week 12 — 1.0 (≈10 h)**: T1 API freeze + `schema_version`, T2 docs, T3 `make_report_figures.py`, T4 CI. [P] optimisation/DOI after 13 Nov.

Total client-independent ≈ 58 h → fits the 60–70 h; client data then cost ~1–2 h + regression re-run.

## 3. Verification cases and the sources I need from you

Priority A = needed to close 0.7–0.9 gates; B = strengthens them; C = nice to have. "Measured" vs "modelled" is recorded for each, per `datasets.md` rules. Citations marked (confirm) — please send the PDF (and supplementary tables where noted), which is what I actually need.

### 3.1 Internal verification (no papers needed)
| ID | Case | Metric / gate |
|---|---|---|
| I1 | `occs.dynamics` at steady state vs `occs profile` | < 0.1 % |
| I2 | CO₂ and MEA inventory conservation in the loop | invariant, machine precision |
| I3 | Start-up heat vs analytic M·c_p·ΔT | exact to tolerance |
| I4 | Step 50→90 % : `occs dynamic` vs NHB block | < 1 point |
| I5 | 2-D table vs direct rate-based solve; 1-D map error | ≤ 0.15 / ≤ 0.45 points (prototype values) |
| I6 | Exponential-per-step integrator vs fine-step reference (order check, as in §6.4) | observed order as designed |
| I7 | Scale family monotonicity / D/d_p warnings firing where expected | structural |
| I8 | Monte Carlo convergence (seeded) | CI width vs N |

### 3.2 External cases — please provide
| ID | What it verifies | Source(s) | Kind | Pri |
|---|---|---|---|---|
| V1 | CO₂–MEA VLE 40–120 °C (replaces model target D1) | **Aronu et al. 2011**, Chem. Eng. Sci. 66, 6393 (+ data tables); Jou, Mather & Otto 1995, Can. J. Chem. Eng. 73, 140; Hilliard 2008 thesis tables | measured | A |
| V2 | ΔH_abs vs loading (currently 62 vs 65–80 kJ/mol at α=0.5) | Kim & Svendsen 2007, IECR 46, 5803 | measured | A |
| V3 | Liquid density/viscosity/surface tension (now constants) | Weiland et al. 1998, JCED 43, 378; a surface-tension set (e.g. Jayarathna et al. 2013, confirm) | measured | B |
| V4 | Kinetics + enhancement (DeCoursey closure) | Versteeg, van Dijck & van Swaaij 1996, Chem. Eng. Commun. 144, 113; wetted-wall flux data, e.g. Dugas & Rochelle 2011, JCED (confirm) | measured | B |
| V5 | Packing a_e, k_L, k_G implementations | Onda et al. 1968; Billet & Schultes 1999, Trans IChemE 77A; Tsai et al. 2011, AIChE J 57, 1173; Wang et al. 2016, IECR 55, 5373 | measured correlations | A (for 0.8-T4) |
| V6 | Rate-based absorber vs pilot: capture, rich α, **T profile & bulge position** (coal-like CO₂) | Dugas 2006 MS thesis (UT SRP pilot); Tobiesen et al. 2007, AIChE J 53, 846; **Notz, Mangalapally & Hasse 2012**, IJGGC 6, 84 | measured | A |
| V7 | Same at **3.5–4 vol % CO₂** (closest public analogue to marine exhaust) | TCM MEA baseline campaigns (Faramarzi et al. 2017, Energy Procedia 114; Gjernes et al., confirm); Tait et al. 2016, IJGGC 48 (PACT, NGCC-like) | measured | A |
| V8 | Stripper/reboiler SRD vs lean loading (occs 4.4–4.7 GJ/t vs pilot ~3.6–4.0) | Notz 2012; TCM baseline | measured | A |
| V9 | Loop dynamics: settling time, capture after load step; start-up/shut-down | Tait et al. 2016; Montañés et al. 2017, IJGGC 63 (TCM load change); Flø et al. (dynamic validation, Tiller, confirm); the "~50 min" pilot study cited in theory.md §7.2 (please identify); any start-up/shut-down pilot test | measured | A for 0.9-T4 / B |
| V10 | Marine system-level (net reduction, SRD, size) | **Luo & Wang 2017**, Appl. Energy 195, 402; **Güler et al. (exact reference?)**; Feenstra et al. 2019, IJGGC 85, 1 (includes a small ~1.3 MW vessel); Einbu et al. 2022, IJGGC 113 (confirm); Ros et al. 2022 / EverLoNG (confirm); Oh et al. 2024 load-distribution values (to *reproduce*, not only exercise) | modelled (published models) | A |
| V11 | Membrane cascade | Pan 1986, AIChE J 32 (cross-flow, confirm); Merkel et al. 2010, J. Membr. Sci. 359, 126; Zhai & Rubin 2013 (confirm) | modelled | B |
| V12 | Small-engine exhaust vs load (E4, IMO SFOC shape at < 1 MW) | Manufacturer project guides / spec sheets for 400–800 kW marine diesels (flow, T_exh, SFOC per load); ideally the same engine family as the client's | measured (vendor) | A (proxy vessel) |
| V13 | Costs (E120–E125) | Equipment cost correlations (Turton/CAPCOST, Towler & Sinnott, or Seider); CEPCI series; ship-based capture cost studies (Feenstra 2019; Roussanaly et al. 2021, confirm; GCMD/OGCI OCCS reports); Chilean MGO price series | mixed | A for 0.9-T2 |
| V14 | LCA factors (E130–E133) | FuelEU Maritime Annex II / IMO LCA Guidelines default WtT factors; ecoinvent (or equivalent) MEA and steel; worldsteel | mixed | A for 0.9-T2 |

Gates per case (to write in `verification_matrix.md`): V1 within data scatter or documented deviation by region; V6/V7 capture within ±5 points, bulge within ±5 K and ±10 % height (proposed — to agree); V8 SRD within ±10 %; V10 "published vs occs" table with explained deviations, no tuning.

## 4. Challenges classified

### 4.1 Model assumptions (structural — can only be removed by changing the model)
| Assumption | Effect / evidence | Handled by |
|---|---|---|
| Pseudo-steady column; perfectly mixed tanks; equilibrium-limited regenerator; no packing holdup or equipment thermal mass | load-following error 0.1–0.9 % (prototype) | 0.7-T1; declared validity §7.2 |
| E114 lag on capture | peak error 8–14 points (worse than none) | 0.7-T2 |
| Start-up/shut-down not modelled | 5–17 % of annual capture | 0.7-T5 |
| Lumped K_Ga = 5×10⁻⁴ in screening | 2.5× optimistic (E116) | 0.8-T3 |
| Onda random packing only; DeCoursey enhancement | residual 12–15 pt gap vs IDAES | 0.8-T4, V4–V6 |
| Constant liquid properties | unquantified | V3 (optional correlation swap) |
| Screening absorber water treated inert | large at marine conditions | use rate-based for reported numbers |
| Membranes sized per load (envelope) | not a real plant | 0.8-T6 |
| Scale rules (D/d_p, min D, distributor turndown 2.5:1) not enforced | small-scale diameters | 0.8-T3 |
| Out of scope: ship motion, MEA degradation, aerosols | unknown | declared (§7.1); degradation feeds make-up cost (4.3) |

### 4.2 Uncertainty of results (parametric / data — reported as intervals)
| Source | Size today | Handled by |
|---|---|---|
| VLE calibration is a model (circular with oracle) | Ma'mun check 7 % low in α; ΔH 3 kJ/mol below band at α=0.5 | V1, V2 (0.8-T5) |
| Transport gap vs oracle | 12–15 capture points | V5–V7 |
| No measured absorber data at 4–6 % CO₂ | extrapolation from coal pilots | V7 as validity envelope |
| Engine map, profile hours (placeholders) | drives 54.9–60.5 % net | V12 proxy → client data |
| Starts/yr, inventory (25–75 min), τ_Q, turndown | 5–17 % capture; small for load following | MC inputs (0.9-T3) |
| Stripper-top approach (E72) | implied 9–20 K by Notz 2012 and TCM (default 15 K); ±~10 % on SRD | MC input (0.9-T3); V8 |
| Heat of desorption E68 | ±3.8 kJ/mol fit error; 28–32 wt % assumed | MC input (0.9-T3) |
| Waste-heat credit / EGHRU assumption | up to ⅔ of reboiler heat | reported both ways |
| Henry constant of solution | ~5 % | absorbed in E67; propagate |
| Mass allowances (E54) | added-mass indicative | declared placeholder |
| Dynamic model unvalidated | order of magnitude | V9 |

0.9-T3 Monte Carlo draws exactly from this table (plus 4.3), with distributions justified by the V-sources; output: intervals for net reduction and USD/t avoided.

### 4.3 Specific costs (economics/LCA — each value needs a citation)
| Item | Issue at small scale | Source |
|---|---|---|
| Reference equipment costs (absorber, stripper package, HX, pumps, blower, liquefaction, tank, compressors, EGHRU, membranes) | all PLACEHOLDER; scaling from large references extrapolates exponent n | V13; per-item exponent with source |
| Installation factor, contingency, CEPCI year | Lang-type factors from onshore plants | V13 |
| Fuel price (MGO, Chile), carbon price | market-dependent | price series; scenario ranges |
| MEA price and make-up rate | degradation not modelled → make-up is an assumption | literature make-up (kg/t) range |
| Membrane price and life | exploratory route | V11/V13 |
| CO₂ offloading/liquefaction at small t/d | few data | V10 studies |
| Hours/year, discount rate, life | financial assumptions | explicit scenarios |
| LCA factors (WtT, MEA, steel, membrane) | PLACEHOLDER | V14 |

Rule kept: nothing presented as a result depends on an undeclared placeholder (convention 4 of the plan).

## 5. Deliverables of this planning step (on approval)

1. Save this plan in the repo as `occs/docs/PLAN_0.7_mientras_cliente.md` (link from `PLAN_hacia_1.0.md` §5).
2. Create `occs/validation/verification_matrix.md` (cases I1–I8, V1–V14, gates, status, measured/modelled).
3. Create `occs/docs/data_request_client.md` (engine map per load, CSV record with columns from `examples/README.md`, starts/stops, utilities, space/weight, fuel).
4. Start Step 0 and 0.7-T2 on branch `0.7-dynamics`.

## 6. Verification of this plan's execution

- `pytest -m "not slow"` passes after each task (baseline 340 tests); `tests/test_documentation.py` catches unregistered E-tags (E140–E146, E150–E153 reserved).
- Regression table of plan §1 unchanged unless explained in CHANGELOG (0.7-T2 changes only series figures with lag).
- 0.7 gates I1–I4; 0.8 gates: 5-scale family runs, V1 within scatter; 0.9: `verification_matrix.md` filled with deviations for V1, V6–V8, V10; MC intervals reported.
- `make_report_figures.py` regenerates all figures before 1.0.

## 7. What I need from you now (short list)
Sources go in `L1_h2_maritime_transport/refs_litrev/occs/`. Already there (25 Sep): Aronu 2011, Luo & Wang 2017, Oh et al. 2024, **Güler & Ergin 2021** (*IJGGC* 110, 103438 — this is the "Güler et al." of 0.9-T1), Ahmed et al. 2025 review, "Onboard Carbon Capture Technologies". Status per case is tracked in `validation/verification_matrix.md`.

Added later (25 Sep): Jou et al. 1995, Kim & Svendsen 2007, Mangalapally et al. 2012 (IJGGC 8, 205), and public engine sheets in `data/engines/`. V1/V2 done as a comparison (`theory.md` §6.9).

1. PDFs/data still missing from the folder: **Notz, Mangalapally & Hasse 2012 (IJGGC 6, 84 — axial profiles)**, **TCM MEA baseline (Faramarzi 2017)**, **Tait 2016**, Tsai 2011, Billet & Schultes 1999.
2. One public datasheet/project guide for a 400–800 kW marine diesel similar to the client's engine.
3. Identification of the "~50 min settling" pilot study cited in theory.md §7.2.
4. Any cost reference the group already trusts (cost-correlation book or ship-CCS cost study).
