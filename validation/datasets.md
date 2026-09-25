# Validation data register

Every external number occs is compared against is listed here, with what it is,
where it came from, whether it is *measured* or *modelled*, and what it is
allowed to be used for. The distinction between measured and modelled is the
point of this file: a model that agrees with another model has been checked for
consistency, not for truth, and the two must never be reported the same way.

---

## D1 — IDAES MEA solubility surface  *(modelled)*

| | |
|---|---|
| **File** | `validation/data/idaes_mea_vle.json` |
| **Generator** | `validation/reference/extract_idaes_vle.py` |
| **Kind** | **Model output.** Not experimental data. |
| **Source** | IDAES-PSE `idaes.models_extra.column_models.properties.MEA_solvent`, version recorded in the file. Equilibrium constants from Morgan et al. (2015), regressed against the Hilliard (2008) data set; Henry's constant from the N₂O analogy of Jiru et al. (2012). |
| **Content** | 243 points: p\*<sub>CO₂</sub> at MEA mass fractions 0.20 / 0.30 / 0.40, 313.15–393.15 K in 10 K steps, loading 0.10–0.50 in 0.05 steps. |
| **Used for** | Calibrating the two ln K offsets of the speciation VLE (§4.8, E67). |
| **Not used for** | Claiming agreement with experiment. |

### Why a model was used as the calibration target

Release 0.3 calibrated against five anchor points that were order-of-magnitude
placeholders invented in release 0.1, and the data file said so. The
release 0.4 oracle comparison showed that this was not a cosmetic weakness but
the **dominant error in the whole simulator**: the occs absorber pinched at
66 % capture where the IDAES rate-based column reached 98 %, and scaling both
film coefficients by a factor of ten moved occs only to 71 %. That is what
localised the error to the equilibrium rather than to transport.

Replacing the anchors with digitised literature isotherms would have been the
better target. It was not done, because digitising a figure by eye and
presenting the result as data is worse than using a documented model whose own
provenance is stated. The IDAES package is peer-reviewed, its parameters are
regressed against a published data set, and its column model is validated
against the NCCC pilot plant. Its limitations are inherited wholesale and are
recorded in `calibration._target_status` in `src/occs/data/mea_chemistry.json`.

**This remains the highest-value open item.** Replacing D1 with the measured
isotherms of Aronu et al. (2011) — 15/30/45/60 mass % MEA, 40–120 °C — is a
single-file change: regenerate `validation/data/idaes_mea_vle.json` in the same
schema and re-run `mea_speciation.fit_offsets()`.

### Checks applied before adopting it

| # | Check | Result |
|---|---|---|
| C1 | Monotonicity of p\* in loading and in temperature, at every mass fraction | passes at all 243 points (`_sanity_problems` empty). Loading 0.05 was **excluded** for exactly this reason: the IDAES solve is degenerate there and returns p\* non-monotone in T, and 1.8 × 10⁻¹⁵ Pa at 40 wt % / 40 °C. |
| C2 | Ma'mun et al. (2005), 30 wt % MEA at 120 °C: a CO₂ partial pressure of 100 kPa corresponds to a loading of 0.40 (**measured**) | the surface gives **0.374** (log-interpolated between its 0.35 and 0.40 points) and the calibrated occs model 0.371 — about **7 % low in loading**. *Corrected in 0.5: release 0.4 stated 0.385 and "under 4 %", which the committed data do not support.* |
| C3 | Heat of absorption, an independent quantity *not* fitted: the calibrated model predicts it by Gibbs–Helmholtz | 82–85 kJ/mol at low loading, inside the 82–90 kJ/mol calorimetric band; falls to ≈ 62 kJ/mol at α = 0.5, marginally below the 65–80 kJ/mol band there. *(Sep 2026: true at 40 °C only. Against Kim & Svendsen (2007), D6, the prediction is 14 kJ/mol low at 120 °C — see "What D4–D6 showed" below.)* |

C3 is the strongest of the three. The temperature dependence of the calibrated
offsets directly perturbs the predicted ΔH<sub>abs</sub>, so a fit that bought
its accuracy by distorting the enthalpy would have shown up here. It did not.

---

## D2 — IDAES rate-based absorber oracle  *(modelled)*

| | |
|---|---|
| **Files** | `validation/reference/idaes_oracle.py`, `validation/oracle_comparison.py`, results in `validation/results/oracle_comparison.json` |
| **Kind** | **Model output.** An independent implementation of the same physics, not a measurement. |
| **Source** | IDAES-PSE `MEAColumn` with the Tsai (2011) area correlation, Billet–Schultes film coefficients and the Chinen et al. (2018) regressed parameters. The scaling helpers are adapted from IDAES's own test suite, BSD-3 notice retained. |
| **Used for** | Cross-checking the occs rate-based absorber on capture fraction, rich loading, and the magnitude *and axial position* of the temperature bulge. |
| **Not used for** | Validation against reality. Two codes agreeing is consistency; both can be wrong the same way, and where they share a data lineage — as they now do through D1 — they will be. |

### Why the bulge position is part of the comparison

Capture fraction alone is a weak test: two models can agree on it for opposite
reasons — one pinched early with good transport, the other unpinched with poor
transport. The **position** of the temperature bulge is set by where the heat
release balances the liquid and gas heat capacities, so it probes the energy
balance and the mass transfer jointly. It also caught a real bug: the oracle's
axial coordinate runs from the vapour inlet upwards, and an early version of
the comparison assumed the opposite, which mirrors the bulge position — on the
marine case the oracle's 80 % would read as 20 %. The convention is now **asserted from the
solved liquid temperature profile**, not assumed, in
`oracle_comparison._check_axial_convention`.

### The circularity this creates, stated plainly

Since release 0.4 the occs VLE is calibrated to D1, which comes from the same
property package the D2 oracle uses. Agreement between occs and the oracle on
the **equilibrium** is therefore no longer independent evidence — it is close
to a check that the fit converged. What the comparison still tests
independently is everything occs does *differently*: the finite-volume
discretisation, the enhancement-factor closure, the Onda packing correlations,
and the energy balance. Read the comparison that way.

---

## D3 — Published figures reproduced  *(mixed)*

Listed in §6.2 of `docs/theory.md`. These were reproduced from the equations as
published, not digitised from the figures, and the register there states which
is which.

---

## D4 — Aronu et al. (2011) CO₂ solubility in 15/30/45 mass % MEA  *(measured)*

| | |
|---|---|
| **File** | `validation/data/measured_mea_vle.csv` (`source_id = A2011`) |
| **Kind** | **Measurement**, transcribed by hand from the tables, using the **corrigendum** (Chem. Eng. Sci. 78 (2012) 246–247) for Tables 3 and 5. |
| **Content** | 40–80 °C: p\*<sub>CO₂</sub> vs loading from the low-pressure apparatus (15/30/45 wt %, 106 points in the model's validity window). 100–120 °C, 30 wt %: **total pressure** vs loading (17 points). |
| **Caveat that matters** | In the high-pressure columns (all 100–120 °C data, and the upper part of the 60–80 °C data at 15 and 45 wt %) the paper measures **total pressure**; the p<sub>CO₂</sub> printed next to it is the authors' e-UNIQUAC model. Those values are therefore **not** in the p<sub>CO₂</sub> column of the CSV. occs is compared on total pressure there, with water from Raoult's law on the true water mole fraction — which is itself a model. |
| **Used for** | Cases V1 (`validation/measured_vle_comparison.py`). **Not** yet used for calibration. |

## D5 — Jou, Mather & Otto (1995) CO₂ solubility in 30 mass % MEA  *(measured)*

| | |
|---|---|
| **File** | `validation/data/measured_mea_vle.csv` (`source_id = J1995`) |
| **Kind** | **Measurement**: p<sub>CO₂</sub> from GC analysis of the vapour (solvent vapour pressure subtracted by Raoult's law), loading by GC or BaCO₃ precipitation (GC used where both are given; the other is in `note`). |
| **Content** | 40–120 °C, loadings 0.003–0.64, 39 points in the validity window. Rows with α > 0.65 (CO₂ pressures above ~1 MPa) are not transcribed. One 100 °C row (376 kPa, α 0.589) is omitted because it is out of order with its neighbours. |
| **Transcription** | From an OCR of the scanned table: the total-pressure column is garbled in places and is not used; p<sub>CO₂</sub> and loading were checked against the page. |

## D6 — Kim & Svendsen (2007) differential heat of absorption  *(measured)*

| | |
|---|---|
| **File** | `validation/data/measured_mea_dh_abs.csv` |
| **Kind** | **Measurement**, reaction calorimetry, 30 wt % MEA at 40, 80 and 120 °C, two runs each; stated uncertainty ±2.2 %. The first point of each 120 °C run is excluded, as the authors do. |
| **Used for** | Case V2: the Gibbs–Helmholtz heat of absorption that occs **predicts** (E63), and which the loop uses for the heat of desorption (E73). |

### What D4–D6 showed (25 Sep 2026, record `validation/results/measured_vle_comparison.json`)

Residuals are ln p<sub>model</sub> − ln p<sub>measured</sub> (positive = occs predicts too much back-pressure).

| Region | stored calibration (fitted to D1) | IDAES surface D1 itself | trial fit to D4–D5 |
|---|---|---|---|
| absorber lean (α ≤ 0.25, ≤ 70 °C) | **−0.29** (p\* ~25 % low) | −0.30 | −0.21 |
| absorber rich (α ≥ 0.30, ≤ 70 °C) | **+0.39** (p\* ~48 % high) | +0.36 | −0.03 |
| hot (> 70 °C) | −0.06 (median error 44 %) | +0.10 | −0.10 |
| total pressure, 100–120 °C | +0.24 | — | −0.22 |
| between the two data sets (Jou − Aronu) | ~0.25 | | |

| ΔH<sub>abs</sub> (model − calorimetry) | stored | trial |
|---|---|---|
| 40 °C, α ≤ 0.45 | −1.3 kJ/mol | +3.9 |
| 40 °C, α 0.45–0.55 | −16.6 | −20.9 |
| 80 °C, α ≤ 0.45 | −6.5 | −4.8 |
| 120 °C, α ≤ 0.45 | **−14.0** | −16.5 |

Three conclusions:

1. **The D1 target is biased in the same direction as occs** — p\* low at the lean end, high at the rich end. The circularity described under D2 was hiding a real error, not just making the check weak.
2. **Refitting the two offsets to measurement removes the rich-end bias but not the lean-end one** (−0.21 remains). That residual is structural: two ln K offsets on an ideal-activity network cannot bend the isotherm enough.
3. **The heat of absorption is right at 40 °C and too low at stripper temperature**: at the stripper mean loading (α 0.31, 120 °C) occs predicts 90 kJ/mol against ~108 measured. It is used for the heat of desorption in E73, so the **reboiler duty is optimistic** by that amount. The earlier statement that ΔH<sub>abs</sub> sits "inside the calorimetric band" (C3 above) holds only at 40 °C.

Effect on the regression figures (run in memory, nothing stored):

| | stored (0.6) | trial fit | calorimetric ΔH at 120 °C | both |
|---|---|---|---|---|
| reference ship, absorber net | 29.3 % | 30.5 % | 27.2 % | 27.8 % |
| 500 kW profile net, design 75 % | 58.9 % | 61.0 % | 55.7 % | 57.0 % |
| 500 kW reboiler heat over profile | 791 GJ | 747 GJ | 861 GJ | 835 GJ |
| lean loading at 120 °C, 1.9 bar | 0.240 | 0.229 | 0.240 | 0.229 |

The two corrections move the result in **opposite directions**, and the heat-of-absorption one is the larger. Adopting the refit alone would make the published figures more optimistic while a larger, known bias points the other way.

**Adopted together in 0.7** (25 Sep 2026): E67 refitted to D4–D5 at 30 wt % and the calorimetric E68 as the default heat of desorption. The final figures differ slightly from the in-memory estimate above because E68 is a fit (108.6 kJ/mol at 120 °C) rather than the round 108 used there: reference ship 27.7 %, 500 kW profile 56.9 %, reboiler heat 837 GJ. See `CHANGELOG.md`.

## D7 — TCM 2015 MEA baseline  *(measured, plant)*

| | |
|---|---|
| **Source** | Faramarzi, L., et al. (2017). Results from MEA testing at the CO₂ Technology Centre Mongstad: verification of baseline results in 2015. *Energy Procedia* 114, 1128–1145. Table 12 (period C3-4 process data), Table 5 (SRD, eight periods), Table 7. |
| **Kind** | **Plant measurement**, 30 wt % MEA, 24 m structured packing, CHP flue gas at **3.7 vol % CO₂** dry — the closest public analogue of marine diesel exhaust at scale. |
| **Content used** | lean/rich loading 0.20/0.48; lean flow 57 434 kg/h; stripper overhead 0.91 barg and 96.1 °C; sump 121.0 °C; rich to stripper 110.7 °C, lean from stripper 121.3 °C (hot-end approach 10.6 K); reflux 1 227 kg/h; product CO₂ 3 325 kg/h; SRD 3.62 GJ/t (3.58–3.66). Held as constants in `validation/loop_plant_comparison.py`. |
| **Used for** | Case V8: the loop duty model (E70–E76) with measured boundary conditions. The absorber axial temperature profile in Table 12 is kept for V7. |
| **Caveat** | The loadings are plant analyses; `n_MEA (α_rich − α_lean)` gives 3 480 kg/h of CO₂ against 3 325 kg/h of product, a 5 % inconsistency in the source that bounds how precisely the duty can be checked. |

## D8 — Kaiserslautern pilot, reference experiments 1 and 2  *(measured, pilot; energy split modelled)*

| | |
|---|---|
| **Source** | Notz, R., Mangalapally, H. P., Hasse, H. (2012). Post combustion CO₂ capture by reactive absorption: pilot plant description and results of systematic studies with MEA. *IJGGC* 6, 84–112. Table 5 and Section 4.3. |
| **Content used** | 200 kg/h solvent, 28.8 / 30.3 wt % MEA (CO₂-free), lean/rich 1.26/1.81 and 1.53/2.30 mol CO₂ per kg CO₂-free solvent (α 0.267/0.384 and 0.308/0.464), desorber 2.0 bar, rich–lean exchanger hot side "about 5–10 K"; SRD after heat-loss correction 5.01 and 3.98 GJ/t. |
| **Modelled part** | The split into desorption (2.35 / 2.27 GJ/t) and stripping steam (1.76 / 0.94 GJ/t) is the authors' desorber energy balance, not a direct measurement. |
| **Not available in the paper** | Desorber temperatures (figures only; the 47-experiment tables are in the supplementary data, not in hand). The reboiler temperature is therefore solved so that the equilibrium lean loading equals the measured one — the equilibrium-bottom assumption the authors make. |
| **Used for** | Case V8 with D7: the loop duty, term by term, and the stripper-top approach each plant implies (9 and 14 K here; ≤ 20 K at TCM). |

## D9 — Luo & Wang (2017), cargo ship  *(modelled)*

| | |
|---|---|
| **Source** | Luo, X., Wang, M. (2017). Study of solvent-based carbon capture for cargo ships through process modelling and simulation. *Applied Energy* 195, 402–413 (accepted manuscript, White Rose eprint 114402). Tables 2, 3, 6, 8, 9. |
| **Kind** | **Model output** (Aspen Plus, rate-based MEA 35 wt %, Mellapak 250Y). Two Wärtsilä 9L46 at 85 % load on diesel; Case 1 73 % capture on the ship's own utilities, Case 2 90 % with an added diesel gas turbine. |
| **Used for** | Case V10a (`validation/marine_literature_comparison.py`): exhaust, published balances, exhaust heat, loop SRD at their loadings, net reduction on the occs basis, specific energies. The column itself is not re-solved (structured packing is task 0.8-T4). |
| **What it showed** | Exhaust CO₂ 5.57 % (occs) vs 5.69 %; SRD 3.84 GJ/t with E68 (extrapolated to 35 wt %) vs 3.77, 3.20 with E63; Case 1 needs the exhaust cooled to 144 °C to supply its 7.8 MW reboiler; **Case 1's 73 % capture is a 60 % net reduction** once its 2.18 MWe shortfall is charged (published 71 %); loadings × L/G miss the captured CO₂ by ±10 %. |

## D10 — Güler & Ergin (2021), VLCC  *(modelled)*

| | |
|---|---|
| **Source** | Güler, E., Ergin, S. (2021). An investigation on the solvent based carbon capture and storage system by process modeling and comparisons with another carbon control methods for different ships. *IJGGC* 110, 103438. Tables 2, 4, 5. |
| **Kind** | **Model output** (Aspen HYSYS, equilibrium stages, MEA 35 wt %). MAN 8S70ME-C10.5 at 75 % MCR on HFO 380. Mostly a cost study: capture fraction, loadings and reboiler duty for the VLCC are not stated. |
| **Used for** | Case V10b: the capture fraction its numbers imply (58.5 %), the economizer heat available (13.2 MW, i.e. 7.8 GJ/t at their capture — inconsistent with a waste-heat-limited capture unless most of it is used elsewhere), and per-tonne pump (7.3 kWh/t) and liquefaction (134.5 kWh/t at 17.5 bar / −24 °C) energies. |

---

## References

- Aronu, U. E., Gondal, S., Hessen, E. T., Haug-Warberg, T., Hartono, A.,
  Hoff, K. A., Svendsen, H. F. (2011). Solubility of CO₂ in 15, 30, 45 and
  60 mass % MEA from 40 to 120 °C and model representation using the extended
  UNIQUAC framework. *Chemical Engineering Science* 66(24), 6393–6406.
  Corrigendum: *Chemical Engineering Science* 78 (2012) 246–247.
- Güler, E., Ergin, S. (2021). An investigation on the solvent based carbon
  capture and storage system by process modeling and comparisons with
  another carbon control methods for different ships. *International
  Journal of Greenhouse Gas Control* 110, 103438.
- Luo, X., Wang, M. (2017). Study of solvent-based carbon capture for cargo
  ships through process modelling and simulation. *Applied Energy* 195,
  402–413.
- Faramarzi, L., et al. (2017). Results from MEA
  testing at the CO₂ Technology Centre Mongstad: verification of baseline
  results in 2015. *Energy Procedia* 114, 1128–1145.
- Notz, R., Mangalapally, H. P., Hasse, H. (2012). Post combustion CO₂
  capture by reactive absorption: pilot plant description and results of
  systematic studies with MEA. *International Journal of Greenhouse Gas
  Control* 6, 84–112.
- Jou, F.-Y., Mather, A. E., Otto, F. D. (1995). The solubility of CO₂ in a
  30 mass percent monoethanolamine solution. *Canadian Journal of Chemical
  Engineering* 73(1), 140–147.
- Kim, I., Svendsen, H. F. (2007). Heat of absorption of carbon dioxide (CO₂)
  in monoethanolamine (MEA) and 2-(aminoethyl)ethanolamine (AEEA) solutions.
  *Industrial & Engineering Chemistry Research* 46(17), 5803–5809.
- Chinen, A. S., Morgan, J. C., Omell, B., Bhattacharyya, D., Tong, C.,
  Miller, D. C. (2018). Development of a rigorous modeling framework for
  solvent-based CO₂ capture. Part 1. *Industrial & Engineering Chemistry
  Research* 57(1), 24–39.
- Hilliard, M. D. (2008). *A predictive thermodynamic model for an aqueous
  blend of potassium carbonate, piperazine, and monoethanolamine for carbon
  dioxide capture from flue gas.* PhD thesis, University of Texas at Austin.
- Jiru, Y., Eimer, D. A., Wenjuan, Y. (2012). Measurements and correlation of
  physical solubility of carbon dioxide in (monoethanolamine + water) by a
  modified technique. *Industrial & Engineering Chemistry Research* 51(19),
  6958–6966.
- Ma'mun, S., Nilsen, R., Svendsen, H. F., Juliussen, O. (2005). Solubility of
  carbon dioxide in 30 mass % monoethanolamine and 50 mass %
  methyldiethanolamine solutions. *Journal of Chemical & Engineering Data*
  50(2), 630–634.
- Morgan, J. C., Bhattacharyya, D., Tong, C., Miller, D. C. (2015). Uncertainty
  quantification of property models: methodology and its application to
  CO₂-loaded aqueous MEA solutions. *AIChE Journal* 61(6), 1822–1839.
- Tsai, R. E. (2010). *Mass transfer area of structured packing.* PhD thesis,
  University of Texas at Austin.

---

## Reproducing the calibration

```bash
pip install -e ".[dev,validation]"
idaes get-extensions                      # prebuilt IPOPT; see the note below

python validation/reference/extract_idaes_vle.py   # regenerates D1
python -c "from occs.properties import mea_speciation as s; print(s.fit_offsets())"
python validation/oracle_comparison.py             # regenerates D2
pytest -m slow                                     # the refit and oracle gates
```

The committed `validation/data/idaes_mea_vle.json` and
`validation/results/oracle_comparison.json` make the fast test suite
reproducible **without** IDAES installed: the tests that need it skip, and the
tests that check the recorded numbers still run.

`idaes get-extensions` downloads a prebuilt IPOPT that includes the HSL linear
solvers. Work that uses it must acknowledge:

> HSL, a collection of Fortran codes for large-scale scientific computation.

IDAES-PSE is BSD-3-Clause, Copyright (c) 2018–2026 by the software owners (The
Regents of the University of California through Lawrence Berkeley National
Laboratory, National Technology & Engineering Solutions of Sandia LLC, Carnegie
Mellon University, West Virginia University Research Corporation, et al.). occs
uses its public API only; the scaling helpers in
`validation/reference/idaes_oracle.py` are adapted from its test suite with the
notice retained.
