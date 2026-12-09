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
    "limite_superior_dominio",
    "pasa_equivalencia_dominio",
)


def calcular(replicas: int | None = None, ruta=parametros.COHORTE) -> pd.DataFrame:
    """Calcula el ΔR² de los tres escenarios y de la tabla permutada.

    En el escenario de equivalencia, ``limite_superior`` es el percentil 95
    del bootstrap del ΔR² parcial de cada rasgo. ``limite_superior_dominio``
    es el percentil 95 del promedio pareado de los cinco rasgos y
    ``pasa_equivalencia_dominio`` es la decisión de dominio:
    ``limite_superior_dominio < DELTA`` (MODEL.md §14.2). Ambos valores de
    dominio se repiten en las cinco filas del dominio; no hay bandera por
    rasgo.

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
                datos = _datos_prueba_por_rasgo(df, linea_base)
                limites: dict[str, float] = {}
                limite_dominio: float | None = None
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
                            "limite_superior_dominio": (
                                np.nan if limite_dominio is None else limite_dominio
                            ),
                            "pasa_equivalencia_dominio": decision,
                        }
                    )

    df = pd.DataFrame(filas, columns=list(_COLUMNAS))
    return _agregar_permutada(df, ruta)


def _datos_prueba_por_rasgo(
    df: pd.DataFrame, linea_base: str
) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Devuelve ``y_real``, ``mu`` y ``mu_base`` de prueba por rasgo, ordenados por id."""
    seleccion = df[
        (df["particion"] == "prueba") & (df["linea_base"] == linea_base)
    ].sort_values(["rasgo", "individuo_id"], kind="mergesort")
    datos: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    for rasgo, grupo in seleccion.groupby("rasgo", sort=False):
        datos[str(rasgo)] = (
            grupo["y_real"].to_numpy(dtype=float),
            grupo["mu"].to_numpy(dtype=float),
            grupo["mu_base"].to_numpy(dtype=float),
        )
    faltan = set(parametros.RASGOS) - set(datos)
    if faltan:
        raise ContratoError(
            f"prueba: no hay filas para rasgo={sorted(faltan)[0]!r}, "
            f"linea_base={linea_base!r}"
        )
    return datos


def _delta_r2_boot(
    y: np.ndarray,
    mu: np.ndarray,
    mu_base: np.ndarray,
    indices: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Versión vectorizada de ``compare.delta_r2`` para una matriz de remuestreos.

    Aplica la misma fórmula que ``compare.delta_r2`` a cada fila de
    ``indices``. Se usa solo en el bootstrap; el test de equivalencia la
    contrasta con la función del paquete.

    @param  y         respuestas, forma ``(n,)``.
    @param  mu        medias del modelo, forma ``(n,)``.
    @param  mu_base   medias de la línea base, forma ``(n,)``.
    @param  indices   índices de remuestreo, forma ``(B, n)``.
    @return           ΔR² total y parcial, cada uno de forma ``(B,)``.
    @raises AssertionError  si alguna réplica deja el R² base mayor o igual a 1.
    @see    anima_spine.compare.delta_r2
    """
    y = np.asarray(y, dtype=float)
    mu = np.asarray(mu, dtype=float)
    mu_base = np.asarray(mu_base, dtype=float)
    yb = y[indices]
    sst = np.sum((yb - yb.mean(axis=1, keepdims=True)) ** 2, axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        r2_completo = np.where(
            sst > 0.0,
            1.0 - np.sum((yb - mu[indices]) ** 2, axis=1) / sst,
            0.0,
        )
        r2_base = np.where(
            sst > 0.0,
            1.0 - np.sum((yb - mu_base[indices]) ** 2, axis=1) / sst,
            0.0,
        )
    total = r2_completo - r2_base
    denominador = 1.0 - r2_base
    if np.any(denominador <= 0.0):
        menor = float(np.min(r2_base))
        raise AssertionError(
            f"R² de la línea base = {menor:.4f}: el ΔR² parcial no está "
            "definido. Revisar mu_base del módulo."
        )
    return total, total / denominador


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
    indices = rng.integers(0, n, size=(parametros.N_BOOTSTRAP, n))
    parciales: dict[str, np.ndarray] = {}
    for rasgo, (y, mu, mu_base) in datos.items():
        _, parciales[rasgo] = _delta_r2_boot(y, mu, mu_base, indices)
    dominio = np.mean(np.stack(list(parciales.values())), axis=0)
    cuantil = 100.0 * (1.0 - parametros.ALPHA_BOOTSTRAP)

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
    for linea_base in P.LINEAS_BASE:
        datos = _datos_prueba_por_rasgo(permutada, linea_base)
        for rasgo in parametros.RASGOS:
            y, mu, mu_base = datos[rasgo]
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
                    "limite_superior_dominio": np.nan,
                    "pasa_equivalencia_dominio": None,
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
