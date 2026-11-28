"""ΔR² fuera de muestra por escenario de señal.

Implementa las secciones 9 y 14 de ``MODEL.md``. El ΔR² total y el parcial
salen de ``anima_spine.compare.delta_r2``; el módulo no reimplementa la
fórmula. El bootstrap pareado usa los parámetros de ``parametros.py``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from anima_spine import predictions as P
from anima_spine.compare import delta_r2
from anima_spine.predictions import ContratoError

from . import parametros, tabla

_COLUMNAS: tuple[str, ...] = (
    "replica",
    "semilla",
    "escenario",
    "rasgo",
    "linea_base",
    "delta_r2_total",
    "delta_r2_parcial",
    "limite_superior",
    "pasa_equivalencia",
)


def calcular(replicas: int | None = None, ruta=parametros.COHORTE) -> pd.DataFrame:
    """Calcula el ΔR² de los tres escenarios y de la tabla permutada.

    Args:
        replicas: cantidad de réplicas. Por defecto, ``P.REPLICAS``.
        ruta: ruta del CSV de la cohorte.

    Returns:
        ``pandas.DataFrame`` con una fila por réplica, escenario, rasgo y
        línea base, más la tabla permutada de la réplica 0.
    """
    replicas = P.REPLICAS if replicas is None else int(replicas)
    filas: list[dict] = []

    for escenario in parametros.ESCENARIOS:
        for replica in range(replicas):
            semilla = parametros.SEMILLA_BASE + replica
            df = tabla.construir_tabla(escenario, replica, ruta=ruta)
            tabla.validar_tabla(df)
            for rasgo in parametros.RASGOS:
                for linea_base in P.LINEAS_BASE:
                    y, mu, mu_base = _datos_prueba(df, rasgo, linea_base)
                    total, parcial = delta_r2(y, mu, mu_base)
                    limite = np.nan
                    if escenario == parametros.ESCENARIO_EQUIVALENCIA:
                        _, parciales = _bootstrap(y, mu, mu_base)
                        limite = float(
                            np.percentile(
                                parciales, 100.0 * (1.0 - parametros.ALPHA_BOOTSTRAP)
                            )
                        )
                    filas.append(
                        {
                            "replica": replica,
                            "semilla": semilla,
                            "escenario": escenario,
                            "rasgo": rasgo,
                            "linea_base": linea_base,
                            "delta_r2_total": total,
                            "delta_r2_parcial": parcial,
                            "limite_superior": limite,
                            "pasa_equivalencia": None,
                        }
                    )

    df = pd.DataFrame(filas, columns=list(_COLUMNAS))
    _marcar_equivalencia(df)
    return _agregar_permutada(df, ruta)


def _datos_prueba(
    df: pd.DataFrame, rasgo: str, linea_base: str
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Devuelve ``y_real``, ``mu`` y ``mu_base`` de prueba, ordenados por id."""
    seleccion = df[
        (df["particion"] == "prueba")
        & (df["rasgo"] == rasgo)
        & (df["linea_base"] == linea_base)
    ].sort_values("individuo_id")
    if seleccion.empty:
        raise ContratoError(
            f"prueba: no hay filas para rasgo={rasgo!r}, linea_base={linea_base!r}"
        )
    return (
        seleccion["y_real"].to_numpy(dtype=float),
        seleccion["mu"].to_numpy(dtype=float),
        seleccion["mu_base"].to_numpy(dtype=float),
    )


def _bootstrap(
    y: np.ndarray, mu: np.ndarray, mu_base: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Bootstrap pareado del ΔR² total y parcial."""
    rng = np.random.default_rng(parametros.SEMILLA_BOOTSTRAP)
    n = len(y)
    totales = np.empty(parametros.N_BOOTSTRAP, dtype=float)
    parciales = np.empty(parametros.N_BOOTSTRAP, dtype=float)
    for b in range(parametros.N_BOOTSTRAP):
        indices = rng.integers(0, n, n)
        totales[b], parciales[b] = delta_r2(
            y[indices], mu[indices], mu_base[indices]
        )
    return totales, parciales


def _marcar_equivalencia(df: pd.DataFrame) -> None:
    """Marca ``pasa_equivalencia`` con la decisión del promedio de dominio."""
    equivalencia = df["escenario"] == parametros.ESCENARIO_EQUIVALENCIA
    if not equivalencia.any():
        return
    promedio = (
        df[equivalencia]
        .groupby(["replica", "linea_base"])["limite_superior"]
        .mean()
    )
    decision = {
        clave: bool(valor < parametros.DELTA) for clave, valor in promedio.items()
    }
    indices = df.index[equivalencia]
    df.loc[indices, "pasa_equivalencia"] = [
        decision[(df.at[i, "replica"], df.at[i, "linea_base"])] for i in indices
    ]


def _agregar_permutada(df: pd.DataFrame, ruta) -> pd.DataFrame:
    """Agrega las filas de la tabla permutada de la réplica 0."""
    permutada = tabla.construir_tabla_permutada("base", 0, ruta=ruta)
    tabla.validar_tabla(permutada)
    filas: list[dict] = []
    for rasgo in parametros.RASGOS:
        for linea_base in P.LINEAS_BASE:
            y, mu, mu_base = _datos_prueba(permutada, rasgo, linea_base)
            total, parcial = delta_r2(y, mu, mu_base)
            filas.append(
                {
                    "replica": 0,
                    "semilla": parametros.SEMILLA_BASE,
                    "escenario": "permutada",
                    "rasgo": rasgo,
                    "linea_base": linea_base,
                    "delta_r2_total": total,
                    "delta_r2_parcial": parcial,
                    "limite_superior": np.nan,
                    "pasa_equivalencia": None,
                }
            )
    nuevas = pd.DataFrame(filas, columns=list(_COLUMNAS))
    return pd.concat([df, nuevas], ignore_index=True)


def main() -> None:
    """Calcula el ΔR² y escribe las salidas de la fase 1."""
    from . import exportar

    resultado = calcular()
    ruta = exportar.exportar_deltar2(resultado)
    exportar.exportar_leeme()
    print(f"ΔR² escrito en {ruta}")


if __name__ == "__main__":
    main()
