# Data request to the partner (vessel operator)

Purpose: replace the ILLUSTRATIVE values of `cases/small_vessel_500kW.json` with the
partner's vessel, so that occs results can be quoted. Each item says **what** is needed,
**which case-file field** it fills, and **what occs does meanwhile**. Priority:
**A** = without it the result cannot be quoted; **B** = improves it; **C** = nice to have.

Units: any stated unit is fine; please state it. Partial data are useful — send what exists.

---

## 1. Engine (→ `engine_map`)

| # | Item | Pri | Field | Meanwhile |
|---|---|---|---|---|
| 1.1 | Engine make, model, rating (MCR, kW), number of engines, fuel (MGO / VLSFO / LNG / other) | A | `engine_map.mcr`, `fuel` | public-proxy engine (V12) |
| 1.2 | Project-guide table per load (25/50/75/85/100 %): SFOC (g/kWh), exhaust mass flow (kg/h) **or** excess-air ratio, exhaust temperature after turbocharger (°C) | A | `engine_map.points[]` | IMO GHG4 SFOC shape, assumed λ and T |
| 1.3 | **Or**, better: measured exhaust per load — mass flow, T, and composition (CO₂, O₂, H₂O; vol % dry or wet, say which) | B | `points[].exhaust` (measured form, E4b) | as above |
| 1.4 | Auxiliary generator(s): rating, SFOC, fuel | A | `utilities.sfoc_generator`, `aux_fuel` | 230 g/kWh assumed |

## 2. Operation (→ `operating_profile`, time series, start-ups)

| # | Item | Pri | Field | Meanwhile |
|---|---|---|---|---|
| 2.1 | Engine load record, ideally ≥ 1 month, 1-min to 15-min resolution. CSV columns: `time_s` and `load` (fraction) **or** `shaft_power_kW` (see `examples/README.md`) | A | `occs series` / `occs dynamic` input | synthetic 6 h record |
| 2.2 | If no record: hours per year in each mode (port, manoeuvre, transit, loiter) and typical load in each | A | `operating_profile.bins` | placeholder 1 000 h |
| 2.3 | **Engine starts and stops per day/year**, and time at berth between trips | A | `starts_per_year` (0.7-T5) | sensitivity 0–2 starts/day (5–17 % of annual capture) |
| 2.4 | Operating hours per year | A | economics `hours_per_year` | 4 000 h |
| 2.5 | Typical trip / voyage length and port of offloading | B | `storage.voyage_duration` | 3 d |

## 3. Ship services and constraints (→ `utilities`, sizing checks)

| # | Item | Pri | Field | Meanwhile |
|---|---|---|---|---|
| 3.1 | Spare electrical capacity (kW) at each mode | A | `utilities.electrical_margin` | 60 kW |
| 3.2 | Existing exhaust-gas boiler / economizer, steam capacity, or space for one (EGHRU) | A | `steam_capacity`, `waste_heat_credit` | plant brings its own EGHRU (up to ⅔ carbon-free heat) — reported both ways |
| 3.3 | Seawater cooling: temperature range, spare pump capacity | B | `auxiliaries` | defaults |
| 3.4 | Available deck/engine-room footprint and **height**, allowed added mass | A | checks on column height/diameter, E54 | 12 m max packed height, not checked vs ship |
| 3.5 | Allowed exhaust backpressure increase (mbar) | B | `conditioning.dP_total_allowable` | 30 mbar |
| 3.6 | Ambient: sea-water and air temperature ranges on the route | C | `ambient` | 25 °C, 30 % RH |

## 4. Costs (→ `economics`, 0.9-T2)

| # | Item | Pri | Meanwhile |
|---|---|---|---|
| 4.1 | Fuel price paid (MGO or other), USD/t, and trend | A | placeholder |
| 4.2 | Any yard/vendor quotation for scrubbers, EGHRU, tanks or similar retrofits | B | literature correlations (V13) |
| 4.3 | Discount rate / payback expected by the operator | B | placeholder CRF |
| 4.4 | Cost or availability of CO₂ reception at the offloading port | C | placeholder |

---

**How it enters occs.** Items 1.x and 2.2 go into a new `cases/<vessel>.json` (copy of the
proxy case); 2.1 is passed as a CSV to `occs series` / `occs dynamic`. Only that file
changes; the regression figures of the plan are then re-run and the case's `source`
field is changed from ILLUSTRATIVE to the data's provenance.
