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
| C3 | Heat of absorption, an independent quantity *not* fitted: the calibrated model predicts it by Gibbs–Helmholtz | 82–85 kJ/mol at low loading, inside the 82–90 kJ/mol calorimetric band; falls to ≈ 62 kJ/mol at α = 0.5, marginally below the 65–80 kJ/mol band there |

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

## References

- Aronu, U. E., Gondal, S., Hessen, E. T., Haug-Warberg, T., Hartono, A.,
  Hoff, K. A., Svendsen, H. F. (2011). Solubility of CO₂ in 15, 30, 45 and
  60 mass % MEA from 40 to 120 °C and model representation using the extended
  UNIQUAC framework. *Chemical Engineering Science* 66(24), 6393–6406.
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
