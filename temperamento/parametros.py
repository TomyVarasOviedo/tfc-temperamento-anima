"""Parámetros del modelo de Temperamento.

Todas las cifras del módulo salen de este archivo y llevan su fuente al lado.
El orden de los rasgos es fijo en todo el código: ``E, A, C, N, O``.

Fuentes principales:
    - Schwaba, T. et al. (2026). *Robust inference and correlates from
      genetic associations with personality*. Nature. Tabla 1, Figura 1f y
      tablas suplementarias S4, S21 y S36.
    - Johnson, J. A. (2014). *Measuring thirty facets of the Five Factor
      Model with a 120-item public domain inventory*. J. Research in
      Personality, 51, 78-89. Tabla 2.
"""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

import numpy as np

from anima_spine.predictions import ContratoError
from anima_spine.spine import SEMILLA as SEMILLA_BASE

RASGOS: tuple[str, ...] = ("E", "A", "C", "N", "O")

# Único valor de la columna ``dominio`` (MODEL.md §3.1).
DOMINIO: str = "temperamento"

NOMBRES: dict[str, str] = {
    "E": "Extraversión",
    "A": "Amabilidad",
    "C": "Responsabilidad",
    "N": "Neuroticismo",
    "O": "Apertura a la experiencia",
}

# Johnson (2014), Tabla 2, muestra de internet (N = 619.150), IPIP-120.
ALPHA: dict[str, float] = {"E": 0.89, "A": 0.86, "C": 0.90, "N": 0.90, "O": 0.81}

# Schwaba et al. (2026), Tabla 1, columna "Disattenuated for measurement
# instrument error", valor "all" (alpha = 1). Coincide con la tabla S21.
H2_LATENTE_BASE: dict[str, float] = {
    "E": 0.158,
    "A": 0.108,
    "C": 0.112,
    "N": 0.120,
    "O": 0.152,
}

# Schwaba et al. (2026), Tabla S4, columna "LDSC h2", EUR-like. Son h²
# observados, es decir, medidos con el error del IPIP-NEO-120.
H2_OBSERVADA_LDSC: dict[str, float] = {
    "E": 0.0926,
    "A": 0.0480,
    "C": 0.0713,
    "N": 0.0832,
    "O": 0.0745,
}

# Schwaba et al. (2026), Tabla S36, "Population", EUR-like, cohortes HRS,
# GSOEP, TEDS, NTR y Add Health. Es el R² que logra un puntaje poligénico real.
H2_OBSERVADA_PGI: dict[str, float] = {
    "E": 0.0355,
    "A": 0.0094,
    "C": 0.0269,
    "N": 0.0302,
    "O": 0.0302,
}

# Schwaba et al. (2026), Figura 1f, debajo de la diagonal: correlaciones
# genéticas (LDSC, EUR-like). Orden E, A, C, N, O.
RG: np.ndarray = np.array(
    [
        [1.00, 0.16, 0.19, -0.27, 0.22],
        [0.16, 1.00, 0.20, -0.36, 0.05],
        [0.19, 0.20, 1.00, -0.20, -0.20],
        [-0.27, -0.36, -0.20, 1.00, -0.05],
        [0.22, 0.05, -0.20, -0.05, 1.00],
    ],
    dtype=float,
)

# Schwaba et al. (2026), Figura 1f, arriba de la diagonal: correlaciones
# fenotípicas meta-analíticas. No son específicas del IPIP-NEO-120.
RP: np.ndarray = np.array(
    [
        [1.00, 0.15, 0.16, -0.24, 0.28],
        [0.15, 1.00, 0.29, -0.24, 0.14],
        [0.16, 0.29, 1.00, -0.29, 0.08],
        [-0.24, -0.24, -0.29, 1.00, -0.08],
        [0.28, 0.14, 0.08, -0.08, 1.00],
    ],
    dtype=float,
)

# Escenarios de señal de MODEL.md §3.4. El control nulo no es un escenario:
# es la tabla permutada de §6.4.
ESCENARIOS: tuple[str, ...] = ("base", "ldsc", "pgi")

# Margen del criterio de equivalencia (MODEL.md §14).
DELTA: float = 0.0225
ESCENARIO_EQUIVALENCIA: str = "ldsc"

# Bootstrap pareado de compare.py (MODEL.md §9).
N_BOOTSTRAP: int = 2000
SEMILLA_BOOTSTRAP: int = 0
COLAS_BOOTSTRAP: int = 1
ALPHA_BOOTSTRAP: float = 0.05

# Partición usada para ajustar. Las otras dos no participan de ningún ajuste.
PARTICION_ENTRENAMIENTO: str = "entrenamiento"

# Parámetros de los ajustes por mínimos cuadrados.
DDOF_GENOTIPO: int = 2  # intercepto + pendiente
DDOF_MEDIA: int = 1

COHORTE: Path = Path(__file__).resolve().parents[1] / "data" / "cohorte_anima.csv"


def vector(valores: Mapping[str, float]) -> np.ndarray:
    """Convierte un diccionario por rasgo en un vector en el orden canónico.

    Args:
        valores: mapa con una entrada por cada código de ``RASGOS``.

    Returns:
        Array de forma ``(5,)`` en el orden ``E, A, C, N, O``.

    Raises:
        ContratoError: si falta algún rasgo en el diccionario.
    """
    faltan = set(RASGOS) - set(valores)
    if faltan:
        raise ContratoError(f"faltan rasgos en el diccionario: {sorted(faltan)}")
    return np.array([valores[rasgo] for rasgo in RASGOS], dtype=float)


def h2_observada(escenario: str) -> np.ndarray:
    """Devuelve la h² observada del escenario, en el orden canónico.

    En ``base`` se calcula como ``ALPHA * H2_LATENTE_BASE``; en ``ldsc`` y
    ``pgi`` se usan los valores publicados.

    Args:
        escenario: uno de ``ESCENARIOS``.

    Returns:
        Array de forma ``(5,)`` con la h² observada de cada rasgo.

    Raises:
        ContratoError: si el escenario no existe.
    """
    if escenario not in ESCENARIOS:
        raise ContratoError(
            f"escenario desconocido: {escenario!r}; se esperaba uno de {ESCENARIOS}"
        )
    alpha = vector(ALPHA)
    if escenario == "base":
        return alpha * vector(H2_LATENTE_BASE)
    if escenario == "ldsc":
        return vector(H2_OBSERVADA_LDSC)
    return vector(H2_OBSERVADA_PGI)


def h2_latente(escenario: str) -> np.ndarray:
    """Convierte la h² observada del escenario a h² latente.

    La corrección es ``h2_latente = h2_observada / alpha`` y deshace la
    atenuación por el error de medición del IPIP-NEO-120.

    Args:
        escenario: uno de ``ESCENARIOS``.

    Returns:
        Array de forma ``(5,)`` con la h² latente de cada rasgo.

    Raises:
        ContratoError: si el escenario no existe.
    """
    return h2_observada(escenario) / vector(ALPHA)
