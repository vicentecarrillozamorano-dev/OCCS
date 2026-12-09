"""Parche H2 (V. Carrillo, dic. 2026): factor de mejora con la cinética y el E_inf
recomendados por el modelo 2D de película reactiva (proyecto MCFT, IIQ3003).

Este archivo es NUEVO; no reemplaza nada de ``enhancement.py`` (código original de
F. Huerta). El modelo por defecto de occs sigue siendo ``DeCourseyEnhancement``
(E95, k2 de Hikita E66, E_inf de película E93). Este parche se activa solo si se pasa
explícitamente, por ejemplo con ``OffDesignSpec(enhancement=MCFTEnhancement())``.

Qué cambia respecto de E95 (etiquetas del parche: P1-P3, ver ``docs/parche_H2.md``)
-----------------------------------------------------------------------------------
P1  Constante cinética intrínseca de MEA 30 % en peso (≈ 5 M):

        k2(T) = f * 4,396e6 * exp(-3693 / T)          [m3 mol-1 s-1]

    con la forma "soft" de Luo et al. (2015, ecs. 27-28) y el factor f = 1,63
    (IC95 1,43-1,86) re-ajustado con la EDP 2D contra 72 experimentos de pared
    mojada de Luo et al. (2015) (Carrillo 2026, informe MCFT, §7.2, ec. M35).
    occs usa Hikita et al. (1977) (E66), medida en MEA diluida: a 40-60 °C el k2 de
    P1 es 3,2-4,1 veces mayor.

P2  Techo de reacción instantánea según la teoría de PENETRACIÓN (Danckwerts 1970),
    forma aproximada M75 del informe MCFT:

        E_inf,pen = sqrt(D_A/D_B) + (D_B C_B / (nu D_A C_A,i)) * sqrt(D_A/D_B)
                  = sqrt(D_A/D_B) + (C_B / (nu C_A,i)) * sqrt(D_B/D_A)

    E93 (película) usa 1 + D_B C_B/(nu D_A C_A,i). El modelo 2D mostró que DeCoursey
    con E_inf de película subestima el flujo hasta 29 % cerca de Ha ≈ E_inf, y con
    E_inf de penetración el error baja a ≤ 5 % (Carrillo 2026, MCFT, §8.1).

P3  Misma interpolación de DeCoursey (1974) que E95, evaluada con P1 y P2.

Cada pieza se puede activar por separado (``k2_source`` y ``e_inf_theory``) para
separar sus efectos en el análisis de resultados.

Límites de validez (heredados del ajuste MCFT): MEA 5 M, 298-343 K, carga
alpha ≤ 0,42 (por encima, el bicarbonato no está en el modelo MCFT). En la columna de
diseño del remolcador la carga máxima es alpha ≈ 0,39 (fondo): dentro del rango, cerca
del borde.
"""

from __future__ import annotations

import math

from .enhancement import (
    EnhancementModel,
    EnhancementResult,
    e_infinity,
    hatta,
)

#: P1: ajuste de la EDP 2D (informe MCFT, M35). IC95: 1,43-1,86.
K2_FACTOR_MCFT = 1.63
K2_FACTOR_MCFT_CI95 = (1.43, 1.86)

#: forma "soft" de Luo et al. (2015), ecs. 27-28, MEA 5 M. k2 en m3/(mol s).
_LUO_SOFT_A = 4.396e6
_LUO_SOFT_EA_R = 3693.0


def k2_mcft(T: float, factor: float = K2_FACTOR_MCFT) -> float:
    """P1: constante cinética intrínseca, m3/(mol s)."""
    return factor * _LUO_SOFT_A * math.exp(-_LUO_SOFT_EA_R / T)


def e_infinity_penetration(
    d_amine: float, c_amine_free: float, d_co2: float,
    c_co2_interface: float, nu: float = 2.0,
) -> float:
    """P2: E_inf de penetración, aproximación de Danckwerts (informe MCFT, M75)."""
    if c_co2_interface <= 0.0:
        return math.inf
    r = d_co2 / d_amine                       # D_A / D_B
    return math.sqrt(r) + c_amine_free / (nu * c_co2_interface) / math.sqrt(r)


def decoursey(ha: float, e_inf: float) -> float:
    """P3 = E95 (DeCoursey 1974), escrita igual que en enhancement.py."""
    if not math.isfinite(e_inf) or e_inf <= 1.0 + 1e-12:
        return ha / math.tanh(ha) if ha > 1e-8 else 1.0
    m = e_inf - 1.0
    e = -ha ** 2 / (2.0 * m) + math.sqrt(
        ha ** 4 / (4.0 * m ** 2) + e_inf * ha ** 2 / m + 1.0)
    return max(e, 1.0)


class MCFTEnhancement(EnhancementModel):
    """DeCoursey con k2 intrínseco (P1) y E_inf de penetración (P2).

    Parameters
    ----------
    k2_source : "mcft" | "hikita"
        "mcft" usa P1; "hikita" deja el k2 que entrega el absorbedor (E66).
    e_inf_theory : "penetration" | "film"
        "penetration" usa P2; "film" usa E93 como el original.
    k2_factor : float
        f de P1 (1,63 por defecto; usar los extremos del IC95 para la
        sensibilidad).
    """

    def __init__(self, k2_source: str = "mcft",
                 e_inf_theory: str = "penetration",
                 k2_factor: float = K2_FACTOR_MCFT):
        if k2_source not in ("mcft", "hikita"):
            raise ValueError("k2_source debe ser 'mcft' o 'hikita'")
        if e_inf_theory not in ("penetration", "film"):
            raise ValueError("e_inf_theory debe ser 'penetration' o 'film'")
        if k2_factor <= 0.0:
            raise ValueError("k2_factor debe ser positivo")
        self.k2_source = k2_source
        self.e_inf_theory = e_inf_theory
        self.k2_factor = k2_factor
        self.kind = (f"DeCoursey; k2 {k2_source}"
                     f"{f' x{k2_factor:g}' if k2_source == 'mcft' else ''}; "
                     f"E_inf {e_inf_theory} [parche H2]")

    # Gancho que lee absorber_rate._local (2 líneas agregadas por el parche):
    # si el modelo de mejora define k2_of_T, el absorbedor usa ese k2 en vez de E66.
    def k2_of_T(self, T: float) -> float | None:
        """k2 en m3/(mol s) a la temperatura del líquido, o None para usar E66."""
        if self.k2_source == "hikita":
            return None
        return k2_mcft(T, self.k2_factor)

    def evaluate(self, *, k2, c_amine_free, d_co2, d_amine, k_l,
                 c_co2_interface, nu=2.0) -> EnhancementResult:
        ha = hatta(k2, c_amine_free, d_co2, k_l)
        if self.e_inf_theory == "penetration":
            e_inf = e_infinity_penetration(
                d_amine, c_amine_free, d_co2, c_co2_interface, nu)
        else:
            e_inf = e_infinity(d_amine, c_amine_free, d_co2, c_co2_interface, nu)
        e = decoursey(ha, e_inf)
        regime, ok = self._regime(ha, e_inf)
        return EnhancementResult(
            e=e, hatta=ha, e_infinity=e_inf, regime=regime, pfo_valid=ok,
            detail={"bounded_by_e_inf": e_inf < 1e12 and e > 0.9 * e_inf,
                    "k2": k2, "patch": self.kind},
        )
