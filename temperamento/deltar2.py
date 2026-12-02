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

    En el escenario de equivalencia, ``limite_superior`` es el percentil 95
    del bootstrap del ΔR² parcial de cada rasgo. La bandera
    ``pasa_equivalencia`` es la decisión del promedio del dominio: se
    remuestrean personas de forma pareada para los cinco rasgos, se promedia
    el ΔR² parcial en cada remuestreo y se compara su percentil 95 con
    ``DELTA`` (MODEL.md §14.2). La bandera se repite en las cinco filas del
    dominio.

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
            for linea_base in P.LINEAS_BASE:
                datos = {
                    rasgo: _datos_prueba(df, rasgo, linea_base)
                    for rasgo in parametros.RASGOS
                }
                limites: dict[str, float] = {}
                decision: bool | None = None
                if escenario == parametros.ESCENARIO_EQUIVALENCIA:
                    limites, limite_dominio = _bootstrap_dominio(datos)
                    decision = bool(limite_dominio < parametros.DELTA)
                for rasgo in parametros.RASGOS:
                    y, mu, mu_base = datos[rasgo]
                    total, parcial = delta_r2(y, mu, mu_base)
                    filas.append(
                        {
                            "replica": replica,
                            "semilla": semilla,
                            "escenario": escenario,
                            "rasgo": rasgo,
                            "linea_base": linea_base,
                            "delta_r2_total": total,
                            "delta_r2_parcial": parcial,
                            "limite_superior": limites.get(rasgo, np.nan),
                            "pasa_equivalencia": decision,
                        }
                    )

    df = pd.DataFrame(filas, columns=list(_COLUMNAS))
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


def _bootstrap_dominio(
    datos: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]
) -> tuple[dict[str, float], float]:
    """Bootstrap pareado por rasgo y para el promedio del dominio.

    Los cinco rasgos comparten los mismos individuos de prueba, así que cada
    remuestreo usa los mismos índices para todos. El límite del dominio es
    el percentil 95 de la distribución del promedio de los cinco ΔR²
    parciales (MODEL.md §14.2).

    Args:
        datos: por rasgo, las tuplas ``(y_real, mu, mu_base)`` de prueba.

    Returns:
        Tupla con el límite superior por rasgo y el del promedio del dominio.

    Raises:
        ContratoError: si los rasgos no cubren la misma cantidad de personas.
    """
    largos = {len(y) for y, _, _ in datos.values()}
    if len(largos) != 1:
        raise ContratoError(
            f"prueba: los rasgos tienen largos distintos {sorted(largos)}"
        )
    n = largos.pop()
    rng = np.random.default_rng(parametros.SEMILLA_BOOTSTRAP)
    parciales = {
        rasgo: np.empty(parametros.N_BOOTSTRAP, dtype=float) for rasgo in datos
    }
    dominio = np.empty(parametros.N_BOOTSTRAP, dtype=float)
    cuantil = 100.0 * (1.0 - parametros.ALPHA_BOOTSTRAP)

    for b in range(parametros.N_BOOTSTRAP):
        indices = rng.integers(0, n, n)
        valores = []
        for rasgo, (y, mu, mu_base) in datos.items():
            _, parcial = delta_r2(y[indices], mu[indices], mu_base[indices])
            parciales[rasgo][b] = parcial
            valores.append(parcial)
        dominio[b] = float(np.mean(valores))

    limites = {
        rasgo: float(np.percentile(muestras, cuantil))
        for rasgo, muestras in parciales.items()
    }
    return limites, float(np.percentile(dominio, cuantil))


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
