"""Tabulate the reboiler duty per kg/s of solvent from occs.loop.solve_loop and
fit a quadratic surface g(alpha_rich, alpha_lean, T_rich) used by sim.py.
Run after tab.py.  Output: tabq.npz, gfit.npy."""
from pathlib import Path
import numpy as np
from occs.case import Case
from occs import loop
HERE = Path(__file__).resolve().parent
CASE = HERE.parents[1] / "cases" / "small_vessel_500kW.json"
SP = Case.from_json(str(CASE)).stripper
T = np.load(str(HERE / "tab.npz")); al0 = float(T["al0"])
k = float(T["nmea"][8] / T["L"][8])          # mol MEA per kg solvent (constant)
aRs = np.linspace(0.33, 0.50, 9); als = np.linspace(al0, 0.42, 7); Trs = np.array([314., 320., 327.])
g = np.full((9, 7, 3), np.nan)
for i, aR in enumerate(aRs):
    for j, al in enumerate(als):
        if al < aR - 1e-3:
            for m, Tr in enumerate(Trs):
                g[i, j, m] = loop.solve_loop(SP, solvent_mass_flow=1.0, n_mea=k, rich_loading=aR,
                                             T_rich=Tr, lean_loading=al).reboiler_duty
np.savez(str(HERE / "tabq.npz"), aRs=aRs, als=als, Trs=Trs, g=g, k=k)
A, B, C = np.meshgrid(aRs, als, Trs, indexing="ij"); msk = ~np.isnan(g)
a, b, c = A[msk], B[msk], C[msk]
F = np.c_[np.ones(msk.sum()), a, b, c, a*c, b*c, a**2, b**2, a*b]
cf, *_ = np.linalg.lstsq(F, g[msk], rcond=None)
print("max relative residual of the fit:", np.abs((F @ cf - g[msk]) / g[msk]).max())
np.save(str(HERE / "gfit.npy"), cf)
