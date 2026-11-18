"""
mcft.solver — Película líquida reactiva 2D (y, z): método de líneas.

Problema (MODELO_MCFT.md, M01–M08), para k = A (CO2 libre), B (MEA libre), C (carbamato = MEAH+):

    u(y) dC_k/dz = D_k d2C_k/dy2 + s_k r(A, B, C)          0 < y < L,  0 < z < h
    s_A = -1,  s_B = -nu (= -2),  s_C = +1

    y = 0 (interfase):   -D_A dA/dy = k_g (P_b - H A)   (Robin; Dirichlet A = P_b/H si k_g = inf)
                          dB/dy = dC/dy = 0            (MEA e iones no volátiles)
    y = L (pared o seno): dC_k/dy = 0                  (pared impermeable; en flujo pistón L >> penetración)
    z = 0 (entrada):      C_k = C_k,b                  (líquido en equilibrio a su carga)

Hidrodinámica:
    'nusselt': u(y) = u_s [1 - (y/delta)^2], L = delta     (película laminar de Nusselt, pared mojada)
    'plug'   : u(y) = u_s,                   L >> sqrt(D t) (chorro laminar / teoría de penetración)

Discretización (M50–M54): volúmenes finitos centrados en celda en y, malla estirada exponencial
hacia la interfase, flujo interfacial con gradiente de 3 puntos (2.º orden) y z tratado como
"tiempo" con BDF implícito de orden variable (scipy solve_ivp) y Jacobiano disperso en banda.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.integrate import solve_ivp
from scipy.sparse import lil_matrix

from . import model as mdl


# --------------------------------------------------------------------------------------
# Datos de un caso
# --------------------------------------------------------------------------------------
@dataclass
class Case:
    """Parámetros de una simulación (todo en SI)."""
    T: float                      # K
    H: float                      # Pa m3/mol
    D_A: float                    # m2/s
    D_B: float                    # m2/s
    D_C: float                    # m2/s (carbamato y MEAH+, supuesto D_C = D_B)
    A_b: float                    # mol/m3, CO2 libre en el seno
    B_b: float                    # mol/m3, MEA libre en el seno
    C_b: float                    # mol/m3, carbamato en el seno
    P_b: float                    # Pa, presión parcial de CO2 en el seno del gas
    h: float                      # m, largo de contacto
    u_s: float                    # m/s, velocidad superficial
    hydro: str = "nusselt"        # 'nusselt' | 'plug'
    delta: float = np.nan         # m, espesor de película (nusselt)
    k_gas: float = np.inf         # mol/(m2 s Pa); inf -> Dirichlet
    K: float = np.inf             # m3/mol (M42); inf -> irreversible
    water: float = 4.0e4          # mol/m3 (solo cinética 'termo')
    kinetics: str = "soft"        # 'soft' | 'termo' | 'k2' | 'k1'
    conc: str = "5M"              # juego de correlaciones de Luo
    k_const: float | None = None  # k1 [1/s] o k2 [m3/(mol s)] para verificación
    k_mult: float = 1.0           # multiplicador de k2 (re-ajuste de cinética, M35)

    @property
    def tau(self) -> float:
        """Tiempo de contacto de la superficie, t = h / u_s [s]."""
        return self.h / self.u_s


@dataclass
class Result:
    z: np.ndarray                 # puntos de salida en z [m]
    y: np.ndarray                 # centros de celda [m]
    A: np.ndarray                 # (Nz, Ny) mol/m3
    B: np.ndarray
    C: np.ndarray
    N_local: np.ndarray           # flujo interfacial local en cada z [mol/(m2 s)]
    A_i: np.ndarray               # concentración interfacial de CO2 en cada z
    N_mean: float                 # flujo medio (1/h) int N dz  (integrado en el sistema de EDO)
    N_mean_balance: float         # flujo medio por balance de CO2 total a la salida (M60)
    stats: dict = field(default_factory=dict)


# --------------------------------------------------------------------------------------
# Malla
# --------------------------------------------------------------------------------------
def stretched_grid(L: float, N: int, beta: float):
    """M50 — Malla exponencial y(xi) = L (e^{beta xi} - 1)/(e^{beta} - 1), xi = j/N.
    beta = 0 -> uniforme. Para refinamiento sistemático se fija beta y se duplica N:
    la función de mapeo es la misma, por lo que el orden formal (2) se conserva."""
    xi = np.linspace(0.0, 1.0, N + 1)
    if beta == 0:
        yf = L * xi
    else:
        yf = L * np.expm1(beta * xi) / np.expm1(beta)
    yc = 0.5 * (yf[1:] + yf[:-1])
    dy = np.diff(yf)
    return yf, yc, dy


def beta_for_first_cell(L: float, N: int, dy0: float) -> float:
    """Busca beta tal que la primera celda mida dy0 (bisección)."""
    if dy0 >= L / N:
        return 0.0
    lo, hi = 1e-6, 60.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        first = L * np.expm1(mid / N) / np.expm1(mid)
        if first > dy0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def cell_velocity(case: Case, yf: np.ndarray) -> np.ndarray:
    """M51 — Velocidad promediada en cada celda. Nusselt: u_s[1 - (y_hi^3 - y_lo^3)/(3 delta^2 dy)]."""
    if case.hydro == "plug":
        return np.full(len(yf) - 1, case.u_s)
    lo, hi = yf[:-1], yf[1:]
    return case.u_s * (1.0 - (hi**3 - lo**3) / (3.0 * case.delta**2 * (hi - lo)))


def default_domain(case: Case) -> float:
    """Ancho del dominio en y: delta (Nusselt) o 8 sqrt(D_max tau) (flujo pistón)."""
    if case.hydro == "nusselt":
        return case.delta
    dmax = max(case.D_A, case.D_B, case.D_C)
    return 8.0 * np.sqrt(dmax * case.tau)


def reaction_length(case: Case) -> float:
    """Espesor de la zona de reacción sqrt(D_A / k_app) en el seno [m] (para dimensionar la malla)."""
    if case.kinetics == "k1":
        k = case.k_const
    elif case.kinetics == "k2":
        k = case.k_const * case.B_b
    elif case.kinetics == "soft":
        k = case.k_mult * mdl.k2_soft(case.T, case.conc) * case.B_b
    else:
        k = mdl.k_app(case.T, case.B_b, case.water)
    k = max(float(k), 1e-12)
    return np.sqrt(case.D_A / k)


# --------------------------------------------------------------------------------------
# Solver
# --------------------------------------------------------------------------------------
def solve(case: Case, N: int = 160, beta: float | None = None, dy0: float | None = None,
          L: float | None = None, nz_out: int = 60, rtol: float = 1e-7, atol_rel: float = 1e-9,
          z_out: np.ndarray | None = None) -> Result:
    """Resuelve el caso. N = celdas en y. Si beta es None se elige para que la primera celda
    sea min(reaction_length/10, sqrt(D_A tau)/50) (resolución de la capa de reacción)."""
    L = default_domain(case) if L is None else L
    if beta is None:
        if dy0 is None:
            dy0 = min(reaction_length(case) / 10.0, np.sqrt(case.D_A * case.tau) / 50.0)
        beta = beta_for_first_cell(L, N, dy0)
    yf, yc, dy = stretched_grid(L, N, beta)
    u = cell_velocity(case, yf)
    dist = np.diff(yc)                               # distancia entre centros

    # pesos del gradiente de 3 puntos en y = 0 con nodos (0, y1, y2)   (M52)
    x1, x2 = yc[0], yc[1]
    c0 = -(1.0 / x1 + 1.0 / x2)
    c1 = x2 / (x1 * (x2 - x1))
    c2 = -x1 / (x2 * (x2 - x1))

    D = np.array([case.D_A, case.D_B, case.D_C])
    nu = mdl.NU
    kg = case.k_gas

    def interface(A1, A2):
        """M53 — Concentración interfacial A0 y flujo N a partir de la CB de Robin/Dirichlet."""
        if np.isinf(kg):
            A0 = case.P_b / case.H
            Nflux = -case.D_A * (c0 * A0 + c1 * A1 + c2 * A2)
        else:
            A0 = (kg * case.P_b + case.D_A * (c1 * A1 + c2 * A2)) / (kg * case.H - case.D_A * c0)
            Nflux = kg * (case.P_b - case.H * A0)
        return A0, Nflux

    def rhs(z, X):
        Cm = X[:-1].reshape(N, 3)
        A, B, C = Cm[:, 0], Cm[:, 1], Cm[:, 2]
        _, Nflux = interface(A[0], A[1])
        # flujos difusivos en caras interiores (+y), M54
        F = -D[None, :] * np.diff(Cm, axis=0) / dist[:, None]          # (N-1, 3)
        div = np.zeros_like(Cm)
        div[:-1] -= F                                                   # sale por la cara derecha
        div[1:] += F                                                    # entra por la cara izquierda
        div[0, 0] += Nflux                                              # flujo interfacial de CO2
        div /= dy[:, None]
        r = mdl.rate(A, B, C, case.T, case.water, case.K, case.kinetics, case.conc, case.k_const,
                     k_mult=case.k_mult)
        src = np.stack([-r, -nu * r, r], axis=1)
        dX = np.empty_like(X)
        dX[:-1] = ((div + src) / u[:, None]).ravel()
        dX[-1] = Nflux                                                  # dQ/dz = N(z)
        return dX

    # patrón de dispersión del Jacobiano (banda de ±1 celda + acoplamientos interfaciales)
    n = 3 * N + 1
    S = lil_matrix((n, n), dtype=np.int8)
    for j in range(N):
        for s in range(3):
            row = 3 * j + s
            for jj in (j - 1, j, j + 1):
                if 0 <= jj < N:
                    for ss in range(3):
                        S[row, 3 * jj + ss] = 1
    S[0, 3] = 1; S[0, 6] = 1           # A1 depende de A2 vía A0 (y de A3 por la banda)
    S[n - 1, 0] = 1; S[n - 1, 3] = 1   # Q depende de A1, A2
    S = S.tocsr()

    X0 = np.empty(n)
    X0[:-1] = np.tile([case.A_b, case.B_b, case.C_b], N)
    X0[-1] = 0.0
    A_scale = max(case.P_b / case.H, case.A_b, 1e-12)
    atol = np.empty(n)
    atol[:-1] = np.tile([A_scale * atol_rel, max(case.B_b, 1.0) * atol_rel, max(case.B_b, 1.0) * atol_rel], N)
    atol[-1] = A_scale * atol_rel * 1e-3

    if z_out is None:
        z_out = case.h * np.concatenate([[0.0], np.geomspace(1e-6, 1.0, nz_out - 1)])
    sol = solve_ivp(rhs, (0.0, case.h), X0, method="BDF", jac_sparsity=S, rtol=rtol, atol=atol,
                    t_eval=z_out, first_step=case.h * 1e-10)
    if not sol.success:
        raise RuntimeError(f"solve_ivp falló: {sol.message}")

    Y = sol.y[:-1].T.reshape(len(sol.t), N, 3)
    A, B, C = Y[..., 0], Y[..., 1], Y[..., 2]
    Ai = np.empty(len(sol.t)); Nl = np.empty(len(sol.t))
    for k in range(len(sol.t)):
        Ai[k], Nl[k] = interface(A[k, 0], A[k, 1])
    N_mean = sol.y[-1, -1] / case.h
    # M60 — balance de CO2 total (libre + carbamato) entre entrada y salida
    tot_out = np.sum(u * dy * ((A[-1] - case.A_b) + (C[-1] - case.C_b)))
    N_bal = tot_out / case.h
    stats = dict(nfev=sol.nfev, njev=sol.njev, nlu=sol.nlu, N=N, beta=beta, L=L,
                 dy0=dy[0], steps=len(sol.t))
    return Result(sol.t, yc, A, B, C, Nl, Ai, N_mean, N_bal, stats)
