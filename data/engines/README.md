# Engine data sheets, 200–600 kW (collected 25 Sep 2026)

These are public manufacturer data for marine diesels in the size class of the ANILLO target vessels (< 750 kW). They feed the engine maps and cases of occs. Everything comes from documents found on the web. **None of it comes from the project partner**, so a vessel-specific case still needs the partner's data (plan task 0.8-T1).

## 1. Files

| File | What it holds | Edit by hand? |
|---|---|---|
| `sources.csv` | One row per document: publisher, title, type, date, URL, access date, what it contains | Yes, add a row for every new document |
| `engines_450-500kW.csv` | One row per engine rating, with **only what the document states** (units in the column names) | Yes, but only with a `source_id` |
| `engine_prices.csv` | Asking prices found online | Yes, with a `source_id` |
| `derive.py` | Derived quantities and consistency checks; every assumption is a named constant at the top | Yes (assumptions live here, not in the CSVs) |
| `derived.csv` | Output of `derive.py`: λ, wet exhaust composition, closure checks | No, regenerate |
| `engines_450-500kW.json` | Output of `derive.py`: the same data in occs's `[value, "unit"]` convention, with `published` and `derived` kept separate, plus the full source record | No, regenerate |
| `../../cases/man_d2676_le425_478kW.json` | occs case built from the MAN D2676 LE425 sheet | Yes; see §4 |
| `../../tests/test_engine_datasheets.py` | Checks source ids, fuel-rate consistency and that the case reproduces the published exhaust | Extend when adding engines |

Regenerate the outputs and test (from the repository root, with occs installed):

```bash
python data/engines/derive.py
pytest tests/test_engine_datasheets.py
occs profile cases/man_d2676_le425_478kW.json --sweep 0.5 0.75 0.9
```

## 2. Engines

| engine_id | Rating | Type | Data quality | What is missing |
|---|---|---|---|---|
| `MAN_5L1624_1200` / `_1000` | 500 kW @ 1200 rpm / 450 kW @ 1000 rpm | Medium-speed auxiliary genset | Project guide, rated point | SFOC and part-load tables (the guide has them in section B 11 01 0; not yet extracted) |
| `MAN_D2676LE425` | 478 kW @ 2100 rpm, medium duty | High-speed main propulsion | Data sheet, rated point + minimum SFOC | Part-load exhaust; where the exhaust temperature is measured |
| `MAN_D2676LE451` | 210 kW @ 1800 rpm, continuous | High-speed main propulsion | Data sheet, rated point | Part-load exhaust |
| `CAT_C18_A_447` | 447 bkW @ 1800 rpm, A-rating | High-speed main propulsion | Dealer sheet, rated point "at maximum limits" | Nominal (not limit) values; exhaust mass flow |
| `SCANIA_DI16091M_1500` / `_1800` | 480 / 596 kW, prime power | High-speed marine | SFOC at full, ¾ and ½ load | All exhaust data |
| `CUMMINS_QSK19M_492` | 492 kW @ 1800 rpm, continuous | High-speed main propulsion | Ratings and mass only | Fuel and exhaust (listed as TBA; ask a distributor for the FR performance curve) |

Column units are in the column names (`_kW`, `_g_kWh`, `_kg_h`, `_m3_h`, `_C`, `_L_h`, `_kg`). Empty means the document does not give the value. `exhaust_T_location` is `turbine_outlet`, `stack` or `not_stated`.

## 3. Derived results (`derived.csv`)

| engine_id | SFOC g/kWh | λ | CO₂ wet % | Checks |
|---|---|---|---|---|
| MAN 5L16/24, 1200 rpm | 195 **assumed** | 2.47 | 5.6 | exhaust/(air + fuel) = 0.95 |
| MAN D2676 LE425 | 224 | 1.56 | 8.7 | closure 0.95; published volume matches the mass flow at 585 °C (ratio 1.02) |
| MAN D2676 LE451 | 213 | 2.07 | 6.7 | closure 0.95; volume ratio 1.02 |
| Cat C18 A-rating | 263 (from 140 L/h) | 1.48 | 9.2 | exhaust taken as air + fuel; published volume only 0.76 of that |

What this means:

- **The MAN sheets are internally consistent.** The 5 % closure gap on intake air is most likely an intake reference temperature above 25 °C.
- **The Cat sheet reports maximum limits.** Its fuel rate implies an implausible 263 g/kWh, and its exhaust volume does not close. Don't use it for an engine map without Cat's nominal performance data (TMI).
- **CO₂ concentration depends strongly on engine type.** High-output high-speed engines give 8.7–9.2 % CO₂, the continuous-duty rating of the same MAN block 6.7 %, and the medium-speed genset 5.6 %. The illustrative case `small_vessel_500kW.json` uses 6.3 % at 75 %, so it sits in the lean half of that range.
- **Two sheets swapped kW and PS** when first read (D2676 LE425 and LE451). The test `test_published_fuel_rate_matches_sfoc_times_power` catches this.

## 4. The case `man_d2676_le425_478kW.json`

**The published point is 100 % load:** 224 g/kWh and 585 °C, with λ = 1.562 derived from the published 2 540 kg/h (occs needs the same flow basis at every point, so λ is used throughout).

**The 25, 50 and 75 % points are ESTIMATED.** They scale the rated point with the shape of `small_vessel_500kW.json`:

- SFOC = 205 g/kWh (the published propeller-curve minimum, assigned to 75 %) × the illustrative case's ratio to its 75 % value: 1.127 / 1.035 / 1.000 at 25 / 50 / 75 %;
- λ = 1.562 × the illustrative ratio to rated: 1.8 / 1.3 / 1.1;
- T = 585 °C × the illustrative ratio to rated: 0.667 / 0.822 / 0.911.

Each point carries a `basis` field that says which values are published and which are estimated.

Everything else (operating profile, utilities, storage, plant) is copied from `small_vessel_500kW.json` and is still PLACEHOLDER.

**First results (25 Sep 2026, occs 0.6):**

| Design load | D | H | Capture over the profile | Net reduction over the profile |
|---|---|---|---|---|
| 50 % | 0.50 m | 10.35 m | 78.2 % | 59.8 % |
| 75 % | 0.55 m | 9.90 m | 88.0 % | 64.7 % |
| 90 % | 0.60 m | 9.75 m | 90.7 % | 66.7 % |

For comparison, the illustrative case gives 54.9 / 58.9 / 60.5 %. The gain comes from richer, hotter exhaust. With the 90 % design, 607 of the 740 GJ of reboiler heat over the profile comes from the exhaust. These numbers are only as good as the estimated part-load points and the 585 °C, whose measuring location is not stated.

## 5. Prices (`engine_prices.csv`)

- **New marine engine:** Scania DI16 070M, 405 kW, Lloyd's-classed, **€72 000** asking price (16 Sep 2026).
- **New Cat C18 (industrial variants):** **$85 000–115 500**; marine units are price on request.
- **Rule of thumb:** a new 400–500 kW marine diesel costs about $80 000–120 000 for the bare engine, before gearbox, installation and class approval.

These are listing prices, not quotes. They are not an input to `occs.economics`, which prices only the capture plant.

## 6. Open items for the plan (`docs/PLAN_hacia_1.0.md`)

- [ ] **0.8-T1:** replace these public data with the partner's engine. Minimum set per load point (25/50/75/100 %): shaft power, SFOC, exhaust mass flow, exhaust temperature *after the turbocharger*, and a gas analysis if available.
- [ ] **0.8-T1:** extract the SFOC and load-dependent tables of the L16/24 project guide (section B 11 01 0 and the load-specific values) and replace `SFOC_ASSUMED` in `derive.py`.
- [ ] **0.8-T1:** ask MAN for the D2676 LE425 propeller-curve table and replace the ESTIMATED points; confirm where the 585 °C is measured.
- [ ] **0.8-T2:** use `MAN_D2676LE451` (210 kW), `MAN_D2676LE425` (478 kW) and the medium-speed `MAN_5L1624` (500 kW) as the lower end of the scale family, one case each.
- [ ] **0.8-T2:** add a CO₂-concentration axis to `occs scale`. The data span 5.6–9.2 % at similar power, which is as large an effect as power itself.
- [ ] **0.9-T2:** get a dealer quote for the chosen engine if the vessel-level cost is needed; keep it out of the capture-plant CAPEX.

## 7. Rules for extending this folder

1. **The CSVs hold only what a document states.** Anything computed or assumed goes in `derive.py`, with a name.
2. **Every row needs a `source_id`** that exists in `sources.csv`, including the access date.
3. **Check units against a second quantity** (power × SFOC ≈ fuel rate; torque × speed ≈ power) before committing a row. Add the check to the tests if it is new.
4. **Mark every estimated value `ESTIMATED`** in the case files and state the rule used. The 0.6 convention for PLACEHOLDER applies.
5. After any change: `python data/engines/derive.py && pytest tests/test_engine_datasheets.py`.
