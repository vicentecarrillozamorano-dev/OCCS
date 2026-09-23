# Examples

`load_record_illustrative.csv` — a SYNTHETIC 6 h engine-load record (transit at
75 %, manoeuvre down to ~28 %, idle, ramp to 90 %) in the time-series format of
`occs.timeseries`. It is not data from any vessel.

    occs series cases/small_vessel_500kW.json examples/load_record_illustrative.csv --window 900 --tau 3000 --out series.csv

A measured-exhaust record uses the columns `time_s`, `exhaust_mass_flow_kg_h`,
`T_exhaust_C`, `y_CO2`, `y_H2O`, `y_O2`, `y_N2` (fractions or per cent) and,
optionally, `load` or `shaft_power_kW`.
