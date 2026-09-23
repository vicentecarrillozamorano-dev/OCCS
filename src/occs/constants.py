"""Physical constants, species data and regulatory emission factors.

Every value carries its source. Values with no defensible public source are
NOT placed here -- they belong in a case file as a user input.

Equation / data references are keyed to docs/theory.md.
"""

from __future__ import annotations

# --- universal ------------------------------------------------------------
R_GAS = 8.31446261815324      # J/(mol K)   -- SI defining constants (CODATA)
T_REF = 298.15                # K           -- enthalpy reference temperature
P_ATM = 101325.0              # Pa

# --- molar masses, kg/mol -------------------------------------------------
# Atomic weights: IUPAC standard atomic weights (2021).
#
# Compound molar masses are DERIVED from the atomic ones rather than quoted
# independently. Quoting both separately leaves them inconsistent at the 1e-5
# level, which is physically irrelevant but breaks exact elemental closure in
# the combustion mass balance (E4) -- and a mass balance that closes only to
# 1e-5 cannot be used to detect a real 1e-5 bug later. Exactness is worth more
# here than the seventh significant figure.
_M_C = 12.011e-3
_M_H = 1.008e-3
_M_O = 31.9988e-3 / 2.0
_M_N = 28.0134e-3 / 2.0
_M_S = 32.06e-3

MW = {
    "C": _M_C,
    "H": _M_H,
    "O": _M_O,
    "N": _M_N,
    "S": _M_S,
    "O2": 2.0 * _M_O,
    "N2": 2.0 * _M_N,
    "CO2": _M_C + 2.0 * _M_O,
    "H2O": 2.0 * _M_H + _M_O,
    "SO2": _M_S + 2.0 * _M_O,
    # C2H7NO, monoethanolamine
    "MEA": 2.0 * _M_C + 7.0 * _M_H + _M_N + _M_O,
}

# --- dry air composition (mole fractions) --------------------------------
# Simplified two-component air. Argon is lumped into N2, which shifts the
# apparent N2 molar mass slightly; the error on exhaust CO2 mole fraction is
# well below 0.1 % absolute and is documented in docs/theory.md (E4).
AIR_O2 = 0.21
AIR_N2 = 0.79

# --- marine fuel carbon factors, kg CO2 per kg fuel ----------------------
# Source: IMO MARPOL Annex VI / EEDI-EEXI framework fuel carbon factors (C_F).
# These are the values used in statutory carbon-intensity calculations, so
# using them keeps model output directly comparable with CII / EEXI reporting.
CF_FUEL = {
    "HFO": 3.114,
    "LFO": 3.151,
    "MDO": 3.206,
    "MGO": 3.206,
    "LNG": 2.750,
    # VLSFO (0.5 % S residual) has no C_F of its own: the IMO guidelines assign
    # a residual fuel by viscosity grade, RMA-RMD to LFO (3.151) and RME-RMK to
    # HFO (3.114). The LFO value is used as the default; override per bunker.
    "VLSFO": 3.151,
}

# --- lower heating values, J/kg ------------------------------------------
# Representative values; a specific bunker analysis should override these in
# the case file. Ranges are given in docs/theory.md (E2).
LHV_FUEL = {
    "HFO": 40.2e6,
    "LFO": 41.0e6,
    "MDO": 42.7e6,
    "MGO": 42.7e6,
    "LNG": 48.0e6,
    "VLSFO": 41.0e6,
}

# --- representative marine residual/distillate elemental composition -----
# Mass fractions. Sulphur content is regulation- and bunker-dependent and
# should normally be set per case; these defaults are typical of the fuels
# named. docs/theory.md (E4) discusses sensitivity.
FUEL_COMPOSITION = {
    # w_C, w_H, w_S  (remainder treated as inert ash/oxygen and ignored)
    "HFO": {"C": 0.860, "H": 0.105, "S": 0.025},
    "VLSFO": {"C": 0.865, "H": 0.125, "S": 0.005},
    "MGO": {"C": 0.865, "H": 0.134, "S": 0.001},
    "MDO": {"C": 0.865, "H": 0.130, "S": 0.005},
    # LNG: methane with a little ethane. w_C is DERIVED from the statutory
    # C_F = 2.750 (w_C = C_F * M_C / M_CO2 = 0.7505), so the stoichiometric and
    # statutory carbon factors agree by construction; pure methane would give
    # 0.7487. Through release 0.4 LNG silently used the MGO composition, which
    # put 15 % too much CO2 and far too little water in its exhaust.
    "LNG": {"C": 0.7505, "H": 0.2495, "S": 0.0},
}

# --- ideal-gas heat capacities -------------------------------------------
# cp(T) = a + b T + c T^2 + d T^3  [J/(mol K)], T in K.
# Source: Kobe and co-workers (Petroleum Refiner, 1949-1954), as tabulated in
# Cengel & Boles, "Thermodynamics: An Engineering Approach", Table A-2c;
# stated validity 273-1800 K, maximum error about 1 % for these species.
#
# Release 0.5 correction. Through 0.4 these coefficients carried only a, b and
# c -- the cubic d term was dropped -- and the comment claimed they had been
# fitted to NIST Shomate data, which they had not. The truncation was harmless
# near room temperature and grew with T: against NIST Shomate at 800 K it gave
# CO2 7 % low and N2 4 % high, and marine exhaust enters the quench at
# 550-650 K, so the quench energy balance (E22) inherited it. The full
# four-term form is asserted against Shomate in tests/test_properties.py.
CP_GAS_POLY = {
    "CO2": (22.26, 5.981e-2, -3.501e-5, 7.469e-9),
    "H2O": (32.24, 1.923e-3, 1.055e-5, -3.595e-9),
    "N2": (28.90, -1.571e-3, 8.081e-6, -2.873e-9),
    "O2": (25.48, 1.520e-2, -7.155e-6, 1.312e-9),
    "SO2": (25.78, 5.795e-2, -3.812e-5, 8.612e-9),
}
CP_GAS_VALID_K = (273.0, 1800.0)

# Latent heat of vaporisation of water at 298.15 K, J/mol.
# Source: NIST Chemistry WebBook.
DHVAP_H2O_298 = 43.99e3
