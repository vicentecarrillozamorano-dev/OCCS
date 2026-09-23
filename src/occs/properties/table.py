"""Tabulated liquid properties for use inside a solver loop.

The speciation model (E61) solves an eight-equation system, which is fine when
called a few hundred times and far too slow when called inside the residual of a
finite-volume column: each cell needs the equilibrium pressure, the heat of
absorption (itself two speciation solves, by central difference), the water mole
fraction and the free amine, and the residual is evaluated hundreds of times per
Jacobian.

So the four quantities are tabulated once per solve on a (loading, temperature)
grid and interpolated bilinearly. Three reasons this is the right trade rather
than a shortcut:

* the functions are smooth in both arguments, so bilinear error is small and is
  MEASURED, not assumed -- :meth:`PropertyTable.verify` compares against direct
  evaluation and the tests assert the error. On the default 160 x 24 grid the
  worst error is about 0.7 % on p*_CO2 and about 0.1 % on the others, against a
  VLE calibration whose own residual is 5.6 % rms. The interpolation is well
  inside the model error it serves, which is the comparison that matters;
* interpolation gives consistent derivatives, which a rounding-based cache would
  not: a piecewise-constant property would corrupt the Jacobian and wreck the
  Newton convergence;
* building the table is one visible, auditable step with a stated grid, rather
  than a cache whose hit rate silently determines accuracy.

E101  Bilinear interpolation of p*_CO2, dH_abs, x_H2O and the free-amine mole
      fraction over a (loading, T) grid.

Two release 0.5 corrections:

* p*_CO2 and dH_abs now come from the SELECTED VLE model. Through 0.4 the
  table always took p*_CO2 from the speciation model and dH_abs from the
  selected one, so a "screening" run mixed two models and :meth:`verify`,
  which compared against the same mix, could not see it. x_H2O and free MEA
  still come from the speciation model whatever is selected, because the
  screening correlation does not provide them; that is stated in
  ``PropertyTable.species_source``.
* Evaluation outside the grid is clamped to the edge, which is harmless while
  a solver is iterating but wrong in a converged answer. :meth:`contains`
  lets the caller check the final state, and the rate-based absorber refuses
  a converged profile that leaves the table.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.interpolate import RectBivariateSpline

from . import mea_speciation, vle


@dataclass
class PropertyTable:
    """Tabulated liquid properties over a (loading, temperature) rectangle."""

    loadings: np.ndarray
    temperatures: np.ndarray
    p_co2: np.ndarray            # Pa
    dh_abs: np.ndarray           # J/mol
    x_h2o: np.ndarray            # mole fraction
    free_mea: np.ndarray         # mole fraction
    mea_mass_fraction: float
    model: str | None
    species_source: str = "speciation"
    smooth: bool = True
    _splines: dict = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        # Bicubic splines (C2) rather than bilinear patches (C0) [0.5]. The
        # bilinear table has a derivative jump at every grid line, and a
        # finite-difference Newton that straddles one sees an inconsistent
        # Jacobian: on a tall, near-pinch column the rate-based solve needed
        # 200-700 iterations from a warm start. The splines are built once;
        # ln p* is splined because p* spans four decades.
        if self.smooth and len(self.loadings) >= 4 and len(self.temperatures) >= 4:
            a, t = self.loadings, self.temperatures
            self._splines = {
                "lnp": RectBivariateSpline(a, t, np.log(self.p_co2), kx=3, ky=3),
                "dh": RectBivariateSpline(a, t, self.dh_abs, kx=3, ky=3),
                "xw": RectBivariateSpline(a, t, self.x_h2o, kx=3, ky=3),
                "fm": RectBivariateSpline(a, t, self.free_mea, kx=3, ky=3),
            }

    @classmethod
    def build(
        cls,
        mea_mass_fraction: float = 0.30,
        *,
        loading_range: tuple[float, float] = (0.02, 0.58),
        T_range: tuple[float, float] = (300.0, 360.0),
        n_loading: int = 160,
        n_T: int = 24,
        model: str | None = None,
    ) -> "PropertyTable":
        a = np.linspace(*loading_range, n_loading)
        t = np.linspace(*T_range, n_T)
        shape = (n_loading, n_T)
        p = np.empty(shape)
        dh = np.empty(shape)
        xw = np.empty(shape)
        fm = np.empty(shape)
        for i, ai in enumerate(a):
            for k, tk in enumerate(t):
                sp = mea_speciation.speciate(
                    tk, mea_mass_fraction, ai, strict=False
                )
                p[i, k] = vle.p_co2_equilibrium(
                    ai, tk, mea_mass_fraction, model=model, strict=False
                )
                xw[i, k] = sp.x_h2o
                fm[i, k] = sp.free_mea
                dh[i, k] = vle.dh_absorption(
                    ai, tk, mea_mass_fraction, model=model
                )
        return cls(
            loadings=a, temperatures=t, p_co2=p, dh_abs=dh, x_h2o=xw,
            free_mea=fm, mea_mass_fraction=mea_mass_fraction, model=model,
        )

    # --- interpolation ----------------------------------------------------
    def contains(self, loading: float, T: float, tol: float = 1e-9) -> bool:
        """True if (loading, T) lies inside the tabulated rectangle."""
        return (
            self.loadings[0] - tol <= loading <= self.loadings[-1] + tol
            and self.temperatures[0] - tol <= T <= self.temperatures[-1] + tol
        )

    def _weights(self, loading: float, T: float):
        a, t = self.loadings, self.temperatures
        ai = min(max(np.searchsorted(a, loading) - 1, 0), len(a) - 2)
        tk = min(max(np.searchsorted(t, T) - 1, 0), len(t) - 2)
        fa = (loading - a[ai]) / (a[ai + 1] - a[ai])
        ft = (T - t[tk]) / (t[tk + 1] - t[tk])
        fa = min(max(fa, 0.0), 1.0)
        ft = min(max(ft, 0.0), 1.0)
        return ai, tk, fa, ft

    def _interp(self, grid: np.ndarray, loading: float, T: float) -> float:
        ai, tk, fa, ft = self._weights(loading, T)
        return float(
            grid[ai, tk] * (1 - fa) * (1 - ft)
            + grid[ai + 1, tk] * fa * (1 - ft)
            + grid[ai, tk + 1] * (1 - fa) * ft
            + grid[ai + 1, tk + 1] * fa * ft
        )

    def _interp_log(self, grid: np.ndarray, loading: float, T: float) -> float:
        """Interpolate a quantity that varies over orders of magnitude.

        p*_CO2 spans four decades across the table, so interpolating it linearly
        would be badly inaccurate between nodes. In the logarithm it is close to
        bilinear, which is exactly the structure the speciation model gives it.
        """
        ai, tk, fa, ft = self._weights(loading, T)
        lg = np.log(grid[ai:ai + 2, tk:tk + 2])
        return float(np.exp(
            lg[0, 0] * (1 - fa) * (1 - ft) + lg[1, 0] * fa * (1 - ft)
            + lg[0, 1] * (1 - fa) * ft + lg[1, 1] * fa * ft
        ))

    def _clamp(self, loading: float, T: float) -> tuple[float, float]:
        a, t = self.loadings, self.temperatures
        return (min(max(loading, a[0]), a[-1]), min(max(T, t[0]), t[-1]))

    def _spline(self, key: str, loading: float, T: float) -> float:
        a, t = self._clamp(loading, T)
        return float(self._splines[key](a, t, grid=False))

    def p_co2_equilibrium(self, loading: float, T: float) -> float:
        if self._splines:
            return float(np.exp(self._spline("lnp", loading, T)))
        return self._interp_log(self.p_co2, loading, T)

    def dh_absorption(self, loading: float, T: float) -> float:
        if self._splines:
            return self._spline("dh", loading, T)
        return self._interp(self.dh_abs, loading, T)

    def water_mole_fraction(self, loading: float, T: float) -> float:
        if self._splines:
            return self._spline("xw", loading, T)
        return self._interp(self.x_h2o, loading, T)

    def free_amine(self, loading: float, T: float) -> float:
        if self._splines:
            return self._spline("fm", loading, T)
        return self._interp(self.free_mea, loading, T)

    # --- verification -----------------------------------------------------
    def verify(self, n: int = 40, seed: int = 0) -> dict:
        """Compare interpolation against direct evaluation at random points.

        Reported with every rate-based result, so the interpolation error is a
        stated number rather than an assumption.
        """
        rng = np.random.default_rng(seed)
        a = rng.uniform(self.loadings[0], self.loadings[-1], n)
        t = rng.uniform(self.temperatures[0], self.temperatures[-1], n)
        err_p, err_dh, err_x, err_f = [], [], [], []
        for ai, tk in zip(a, t):
            sp = mea_speciation.speciate(
                tk, self.mea_mass_fraction, ai, strict=False
            )
            p_ref = vle.p_co2_equilibrium(
                ai, tk, self.mea_mass_fraction, model=self.model, strict=False
            )
            dh_ref = vle.dh_absorption(
                ai, tk, self.mea_mass_fraction, model=self.model
            )
            err_p.append(abs(self.p_co2_equilibrium(ai, tk) / p_ref - 1.0))
            err_dh.append(abs(self.dh_absorption(ai, tk) / dh_ref - 1.0))
            err_x.append(abs(self.water_mole_fraction(ai, tk) / sp.x_h2o - 1.0))
            err_f.append(abs(self.free_amine(ai, tk) / sp.free_mea - 1.0))
        return {
            "max_rel_error_p_co2": float(max(err_p)),
            "max_rel_error_dh_abs": float(max(err_dh)),
            "max_rel_error_x_h2o": float(max(err_x)),
            "max_rel_error_free_mea": float(max(err_f)),
            "grid": (len(self.loadings), len(self.temperatures)),
        }
