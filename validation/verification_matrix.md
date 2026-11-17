# Verification and validation matrix (0.7 → 1.0)

Companion to `validation/datasets.md` (which registers *data*; this file registers *cases*).
Every case states what it checks, its source, whether the target is **measured** or
**modelled**, the gate, and its status. Plan: `docs/PLAN_0.7_mientras_cliente.md` §3.

Sources are collected in `L1_h2_maritime_transport/refs_litrev/occs/`
(outside the repository; PDFs are not committed). Column **In hand** refers to that folder.

Status: `todo` · `in progress` · `pass` · `deviation documented` · `blocked (source)`.

---

## 1. Internal verification (no external source)

| ID | Case | Gate | Task | Status |
|---|---|---|---|---|
| I1 | `occs.dynamics` at constant load vs `occs profile` | capture, Q_reb within 0.1 % | 0.7-T1 | **pass** (7 oct): capture exact; heat within 3 % (linear duty table) |
| I2 | CO₂ and MEA inventory in the loop conserved over a transient | invariant to solver tolerance | 0.7-T1 | **deviation documented** (7 oct): books close to 3 %; the column table's gas-side capture and liquid-side loading differ by a steady 2.4 %, to be traced |
| I3 | Start-up heat vs analytic M·c_p·ΔT | < 0.5 % | 0.7-T5 | **pass** (7 oct) |
| I4 | Step 50 → 90 % load: `occs dynamic` vs NHB block | < 1 capture point | 0.7-T4 | todo |
| I5 | 2-D table vs direct rate-based solve; 1-D map vs direct | ≤ 0.15 / ≤ 0.45 points (prototype values) | 0.7-T1/T3 | todo |
| I6 | Exact-exponential step vs fine-step reference; observed order by Richardson | order as designed | 0.7-T1 | **partial** (7 oct): dt 20 s vs 10 s within 0.2 %; Richardson order not yet run |
| I7 | Scale family: monotone trends, D/d_p and turndown warnings where expected | structural | 0.8-T2/T3 | todo |
| I8 | Monte Carlo with fixed seed: CI width vs N | reproducible; CI stable at chosen N | 0.9-T3 | todo |
| I9 | E114 lag no longer applied to capture; warning raised if requested | test | 0.7-T2 | **pass** (7 oct) |

## 2. External cases

| ID | What it checks | Source | Kind | Pri | In hand | Gate (proposed) | Task | Status |
|---|---|---|---|---|---|---|---|---|
| V1 | CO₂–MEA VLE 40–120 °C; replaces model target D1 | Aronu et al. 2011 + corrigendum 2012 (D4) | measured | A | **yes**, transcribed | within data scatter, reported by region (lean/rich × absorber/stripper T) | 0.8-T5 | **deviation documented** (25 Sep): lean −0.29, rich +0.39 in ln p\*; inter-set scatter ~0.25. **Adopted 25 Sep**: E67 refitted to D4–D5 at 30 wt% (rich bias −0.03, lean −0.21 remains) |
| V1b | Same, second data set | Jou, Mather & Otto 1995 (D5) | measured | B | **yes**, transcribed | as V1 | 0.8-T5 | **deviation documented**, with V1 |
| V2 | ΔH_abs vs loading (unfitted prediction) | Kim & Svendsen 2007 (D6) | measured | A | **yes**, transcribed | inside calorimetric data ± 5 kJ/mol | 0.8-T5 | **fails at 120 °C**: −14 kJ/mol (90 vs ~108 at the stripper loading) → reboiler duty optimistic; passes at 40 °C, α ≤ 0.45. **Resolved 25 Sep**: calorimetric E68 is the stripper default, E63 selectable |
| V3 | Liquid density, viscosity, surface tension | Weiland et al. 1998, *JCED* 43, 378; a surface-tension set | measured | B | no | < 2 % ρ, < 10 % μ | optional | todo |
| V4 | Kinetics and enhancement closure | Versteeg et al. 1996, *Chem. Eng. Commun.* 144, 113; wetted-wall flux data | measured | B | no | flux within data scatter | 0.8-T4 | todo |
| V5 | Packing a_e, k_L, k_G implementations | Onda 1968; Billet & Schultes 1999; Tsai et al. 2011, *AIChE J* 57, 1173; Wang et al. 2016, *IECR* 55, 5373 | measured correlations | A | **Tsai 2011 yes**; Billet & Schultes no | reproduce published worked values to 1 % | 0.8-T4 | todo |
| V6 | Rate-based absorber vs pilot, coal-like CO₂: capture, rich α, T profile, bulge position | Notz, Mangalapally & Hasse 2012, *IJGGC* 6, 84; Tobiesen et al. 2007; Dugas 2006 thesis | measured | A | **Notz 2012 yes** | capture ± 5 pts; bulge ± 5 K, ± 10 % height | 0.9-T1 | todo |
| V7 | Same at 3.5–4 vol % CO₂ (marine analogue) | TCM MEA baseline (Faramarzi et al. 2017, *Energy Procedia* 114); Tait et al. 2016, *IJGGC* 48 | measured | A | **Faramarzi 2017 and Tait 2016 yes** | as V6; defines validity envelope | 0.9-T1 | todo |
| V8 | Reboiler SRD vs lean loading | Mangalapally et al. 2012, *IJGGC* 8, 205 (MEA reference runs, Kaiserslautern pilot, file named `Mangalapally_Notz_2021…`); Notz 2012; TCM baseline | measured | A | **Mangalapally 2012, Notz 2012, Faramarzi 2017 yes** | SRD ± 10 % | 0.9-T1 | **Done 25 Sep** (D7–D8, `tests/test_loop_plants.py`): Notz exp 1/2 within 5 % with defaults; TCM +23 % with defaults, +4.6 % with the measured top (by compensation). Implied top approach 9 / 14 / ≤ 20 K → **default kept at 15 K**, band 9–20 K to 0.9-T3. Hard-stripping steam ~40 % low (E72 top pinch only). Mangalapally 2012 solvent series not used |
| V9 | Loop dynamics: settling time, step response; start-up/shut-down | Tait 2016; Montañés et al. 2017, *IJGGC* 63; Flø et al. (Tiller); the ~50 min study of theory.md §7.2 | measured | A/B | **Tait 2016 yes**; others no | settling time ± 25 %; order of magnitude for start-up | 0.9-T4 | todo |
| V10a | Marine system: cargo ship | Luo & Wang 2017, *Appl. Energy* 195, 402 | modelled | A | **yes** | published-vs-occs table, deviations explained, no tuning | 0.9-T1 | **done 25 Sep** (D9, `tests/test_marine_literature.py`): exhaust CO₂ −2 %; SRD +2 % with E68 at 5 K exchanger; **Case 1 net 60 % vs 71 % published** once 2.18 MWe shortfall is charged; their loadings × L/G miss captured CO₂ by ±10 % |
| V10b | Marine system: several ship types | Güler & Ergin 2021, *IJGGC* 110, 103438 | modelled | A | **yes** | as V10a | 0.9-T1 | **done 25 Sep** (D10): few checkable outputs (capture, loadings, duty not stated); implied capture 58.5 %; economizer heat inconsistent with a waste-heat limit; pump and liquefaction kWh/t recorded |
| V10c | Design vs off-design, container ship on LNG | Oh et al. 2024, *Chem. Eng. J.* 483, 149136 | modelled | A | **yes** (PDF + txt) | reproduce their profile trend with their load distribution | 0.9-T1 | todo |
| V10d | Small vessels / heat integration | Feenstra et al. 2019, *IJGGC* 85, 1; Einbu et al. 2022; Ros et al. 2022 (EverLoNG) | modelled | B | no | as V10a | 0.9-T1 | todo |
| V10e | Context / assumption check | Ahmed, Lazakis & Mallouppas 2025, *Mar. Syst. Ocean Technol.* 20:13 (review); "Onboard Carbon Capture Technologies.pdf" | review | C | **yes** | — (used for ranges, not gates) | 0.9-T3 | todo |
| V11 | Membrane cascade | Pan 1986, *AIChE J* 32; Merkel et al. 2010, *J. Membr. Sci.* 359, 126 | modelled | B | no | reproduce published stage results to 5 % | 0.8-T6 | todo |
| V12 | Small-engine exhaust vs load (E4, SFOC shape < 1 MW) | Manufacturer sheets in `data/engines/` (MAN D2676, MAN L16/24, Cat C18, Scania DI16, Cummins QSK19) | measured (vendor) | A | **yes** | flow, T_exh, CO₂ within 5 % | 0.8-T1a | **rated points done** (`tests/test_engine_datasheets.py`); part-load points still ESTIMATED |
| V13 | Costs E120–E125 | Cost-correlation text (Turton / Towler & Sinnott / Seider); CEPCI; ship-CCS cost studies; MGO price series | mixed | A | no | every value cited; no PLACEHOLDER in presented cases | 0.9-T2 | todo |
| V14 | LCA factors E130–E133 | FuelEU Maritime Annex II / IMO LCA guidelines; ecoinvent MEA and steel | mixed | A | no | every value cited | 0.9-T2 | todo |

## 3. Already closed (0.1–0.6), for reference

MARAD/META module reproductions (theory.md §6.2); analytic limits (§6.1); rate-based
gates 1–4 (§6.4); IDAES oracle D2 (§6.5, *modelled*); Ma'mun 2005 point check (datasets.md C2).
