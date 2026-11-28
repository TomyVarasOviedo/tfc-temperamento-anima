"""Tabla larga del contrato y tabla permutada de Temperamento.

Implementa las secciones 5 y 6.4 de ``MODEL.md``. La tabla tiene una fila por
``individuo_id`` × ``rasgo`` × ``linea_base`` y es la entrada de la capa de
calibración. La tabla permutada cambia solo ``mu`` y ``sigma``: el resto de
las columnas queda idéntico a la tabla original.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from anima_spine import predictions as P
from anima_spine.predictions import ContratoError

from . import modelos, parametros, simulacion

_COLUMNAS: tuple[str, ...] = (
    "individuo_id",
    "dominio",
    "particion",
    "rasgo",
    "y_real",
    "mu",
    "sigma",
    "linea_base",
    "mu_base",
    "sigma_base",
    "mu_oraculo",
    "sigma_oraculo",
    "sexo",
    "edad",
)

_NUMERICAS: tuple[str, ...] = (
    "y_real",
    "mu",
    "sigma",
    "mu_base",
    "sigma_base",
    "mu_oraculo",
    "sigma_oraculo",
    "edad",
)

_POSITIVAS: tuple[str, ...] = ("sigma", "sigma_base", "sigma_oraculo")

_IGUALES_ENTRE_LINEAS: tuple[str, ...] = (
    "mu",
    "sigma",
    "y_real",
    "particion",
    "mu_oraculo",
    "sigma_oraculo",
    "sexo",
)


def construir_tabla(
    escenario: str = "base",
    replica: int = 0,
    *,
    semilla: int | None = None,
    ruta=parametros.COHORTE,
) -> pd.DataFrame:
    """Construye la tabla larga del contrato para un escenario y una réplica.

    Args:
        escenario: uno de ``parametros.ESCENARIOS``.
        replica: índice de réplica. Se ignora si se pasa ``semilla``.
        semilla: semilla de la réplica (``SEMILLA_BASE + replica``). Si se
            pasa, se deriva la réplica de ella.
        ruta: ruta del CSV de la cohorte.

    Returns:
        ``pandas.DataFrame`` con las columnas de la sección 5.2 de
        ``MODEL.md`` y 20.000 filas para la cohorte 2.0.

    Raises:
        ContratoError: si el escenario o la semilla no son válidos.
    """
    replica = _resolver_replica(replica, semilla)
    sp, sim = simulacion.simular_cohorte(escenario, replica, ruta)
    return _tabla_desde_simulacion(sp, sim)


def construir_tabla_permutada(
    escenario: str = "base",
    replica: int = 0,
    *,
    semilla: int | None = None,
    ruta=parametros.COHORTE,
) -> pd.DataFrame:
    """Construye la tabla del control de permutación (sección 6.4).

    Permuta los vectores ``g`` de los cinco rasgos juntos entre las personas
    de entrenamiento, ajusta el modelo de la sección 6.1 sobre esos pares y
    aplica el modelo a los ``g`` reales. Las demás columnas son idénticas a
    las de la tabla original.

    Args:
        escenario: uno de ``parametros.ESCENARIOS``.
        replica: índice de réplica. Se ignora si se pasa ``semilla``.
        semilla: semilla de la réplica. Si se pasa, se deriva la réplica.
        ruta: ruta del CSV de la cohorte.

    Returns:
        ``pandas.DataFrame`` con la misma forma que ``construir_tabla``.

    Raises:
        ContratoError: si el escenario o la semilla no son válidos.
    """
    replica = _resolver_replica(replica, semilla)
    sp, sim = simulacion.simular_cohorte(escenario, replica, ruta)
    train = simulacion.mascara_particion(sp, parametros.PARTICION_ENTRENAMIENTO)
    indices = np.flatnonzero(train)
    if len(indices) == 0:
        raise ContratoError("entrenamiento: la cohorte no tiene filas de entrenamiento")

    permutacion = simulacion.flujo_permutacion(replica).permutation(len(indices))
    mu = np.empty_like(sim.y_real)
    sigma = np.empty(len(parametros.RASGOS), dtype=float)
    for k in range(len(parametros.RASGOS)):
        g_permutado = sim.g[indices, k][permutacion]
        y_entrenamiento = sim.y_real[indices, k]
        ajuste = modelos.ajustar_genotipo(y_entrenamiento, g_permutado)
        mu[:, k] = ajuste.predecir(sim.g[:, k])
        sigma[k] = ajuste.sigma

    return _tabla_desde_simulacion(sp, sim, mu=mu, sigma=sigma)


def validar_tabla(df: pd.DataFrame) -> None:
    """Valida la tabla larga contra las reglas de la sección 5.3.

    Args:
        df: tabla larga del contrato.

    Raises:
        ContratoError: ante la primera violación de las reglas.
    """
    if not isinstance(df, pd.DataFrame):
        raise ContratoError(
            f"df: se esperaba pandas.DataFrame, se recibió {type(df).__name__}"
        )

    faltan = set(_COLUMNAS) - set(df.columns)
    if faltan:
        raise ContratoError(f"columnas: faltan {sorted(faltan)}")
    if len(df) == 0:
        raise ContratoError("df: la tabla está vacía")

    if df["dominio"].nunique(dropna=False) != 1:
        raise ContratoError("dominio: la tabla debe tener un único valor")
    if df["dominio"].iloc[0] != parametros.DOMINIO:
        raise ContratoError(
            f"dominio: se esperaba {parametros.DOMINIO!r}, "
            f"se encontró {df['dominio'].iloc[0]!r}"
        )

    if not pd.api.types.is_integer_dtype(df["individuo_id"]) or pd.api.types.is_bool_dtype(
        df["individuo_id"]
    ):
        raise ContratoError("individuo_id: dtype no entero")
    if not pd.api.types.is_integer_dtype(df["sexo"]) or pd.api.types.is_bool_dtype(
        df["sexo"]
    ):
        raise ContratoError("sexo: dtype no entero")

    if set(df["rasgo"]) != set(parametros.RASGOS):
        raise ContratoError(
            f"rasgo: se esperaba {sorted(parametros.RASGOS)}, "
            f"se encontró {sorted(set(df['rasgo']))}"
        )
    if set(df["linea_base"]) != set(P.LINEAS_BASE):
        raise ContratoError(
            f"linea_base: se esperaba {sorted(P.LINEAS_BASE)}, "
            f"se encontró {sorted(set(df['linea_base']))}"
        )

    particiones = set(df["particion"])
    if not particiones.issubset({"entrenamiento", "calibracion", "prueba"}):
        raise ContratoError(f"particion: valores no permitidos {sorted(particiones)}")

    esperadas = (
        df["individuo_id"].nunique()
        * len(parametros.RASGOS)
        * len(P.LINEAS_BASE)
    )
    if len(df) != esperadas:
        raise ContratoError(
            f"df: {len(df)} filas; se esperaban {esperadas} "
            "(una por individuo, rasgo y línea base)"
        )

    for columna in _NUMERICAS:
        valores = pd.to_numeric(df[columna], errors="coerce").to_numpy(
            dtype=float, na_value=np.nan
        )
        if not np.all(np.isfinite(valores)):
            raise ContratoError(f"{columna}: hay valores no finitos")

    for columna in _POSITIVAS:
        if (df[columna] <= 0).any():
            raise ContratoError(f"{columna}: hay valores menores o iguales a cero")

    if not df["sexo"].isin((0, 1)).all():
        raise ContratoError("sexo: hay valores distintos de 0 y 1")

    clave = ["individuo_id", "rasgo", "linea_base"]
    if df.duplicated(subset=clave).any():
        raise ContratoError(
            "individuo_id, rasgo, linea_base: hay filas duplicadas"
        )

    conteo = df.groupby(["individuo_id", "rasgo"])["linea_base"].nunique()
    if (conteo != len(P.LINEAS_BASE)).any():
        raise ContratoError(
            "linea_base: hay grupos con una cantidad distinta de dos líneas base"
        )

    izquierda, derecha = P.LINEAS_BASE
    for columna in _IGUALES_ENTRE_LINEAS:
        pares = df.pivot(
            index=["individuo_id", "rasgo"],
            columns="linea_base",
            values=columna,
        )
        if not (pares[izquierda] == pares[derecha]).all():
            raise ContratoError(
                f"{columna}: hay valores distintos entre las dos líneas base"
            )


def _resolver_replica(replica: int, semilla: int | None) -> int:
    """Deriva la réplica a partir de la semilla, si se pasó."""
    if semilla is None:
        if not isinstance(replica, (int, np.integer)) or int(replica) < 0:
            raise ContratoError("replica debe ser un entero no negativo")
        return int(replica)
    if not isinstance(semilla, (int, np.integer)):
        raise ContratoError("semilla debe ser un entero")
    diferencia = int(semilla) - parametros.SEMILLA_BASE
    if diferencia < 0:
        raise ContratoError(
            f"semilla: {semilla} es menor que la semilla base "
            f"{parametros.SEMILLA_BASE}"
        )
    return diferencia


def _tabla_desde_simulacion(
    sp: object,
    sim: simulacion.Simulacion,
    *,
    mu: np.ndarray | None = None,
    sigma: np.ndarray | None = None,
) -> pd.DataFrame:
    """Arma el DataFrame del contrato a partir de una simulación."""
    n = len(sp.filas)
    train = simulacion.mascara_particion(sp, parametros.PARTICION_ENTRENAMIENTO)
    ids = np.array([fila["individuo_id"] for fila in sp.filas], dtype=int)
    particiones = np.array([fila["particion"] for fila in sp.filas], dtype=object)
    sexo = np.array([fila["sexo"] for fila in sp.filas], dtype=int)
    edad = np.array([fila["edad"] for fila in sp.filas], dtype=float)
    subpoblacion = np.array([fila["subpoblacion"] for fila in sp.filas], dtype=object)
    categorias = tuple(sorted({str(valor) for valor in subpoblacion}))

    if mu is not None and np.asarray(mu).shape != (n, len(parametros.RASGOS)):
        raise ContratoError(
            f"mu: forma {np.asarray(mu).shape}; se esperaba "
            f"({n}, {len(parametros.RASGOS)})"
        )
    if sigma is not None and np.asarray(sigma).shape != (len(parametros.RASGOS),):
        raise ContratoError(
            f"sigma: forma {np.asarray(sigma).shape}; se esperaba "
            f"({len(parametros.RASGOS)},)"
        )

    filas: list[dict] = []
    for k, rasgo in enumerate(parametros.RASGOS):
        y = sim.y_real[:, k]
        y_train = y[train]
        if mu is None:
            ajuste = modelos.ajustar_genotipo(y_train, sim.g[train, k])
            mu_rasgo = ajuste.predecir(sim.g[:, k])
            sigma_rasgo = ajuste.sigma
        else:
            mu_rasgo = np.asarray(mu)[:, k]
            sigma_rasgo = float(np.asarray(sigma)[k])

        media = modelos.ajustar_solo_intercepto(y_train)
        ancestria = modelos.ajustar_ancestria_sexo_edad(
            y_train,
            sexo[train],
            edad[train],
            subpoblacion[train],
            categorias=categorias,
        )
        mu_base_solo_intercepto = media.predecir(n)
        mu_base_ancestria = ancestria.predecir(sexo, edad, subpoblacion)
        mu_oraculo = sim.mu_oraculo[:, k]
        sigma_oraculo = float(sim.sigma_oraculo[k])

        for i in range(n):
            comunes = {
                "individuo_id": int(ids[i]),
                "dominio": parametros.DOMINIO,
                "particion": str(particiones[i]),
                "rasgo": rasgo,
                "y_real": float(y[i]),
                "mu": float(mu_rasgo[i]),
                "sigma": float(sigma_rasgo),
                "mu_oraculo": float(mu_oraculo[i]),
                "sigma_oraculo": sigma_oraculo,
                "sexo": int(sexo[i]),
                "edad": float(edad[i]),
            }
            filas.append(
                {
                    **comunes,
                    "linea_base": P.LINEAS_BASE[0],
                    "mu_base": float(mu_base_solo_intercepto[i]),
                    "sigma_base": float(media.sigma),
                }
            )
            filas.append(
                {
                    **comunes,
                    "linea_base": P.LINEAS_BASE[1],
                    "mu_base": float(mu_base_ancestria[i]),
                    "sigma_base": float(ancestria.sigma),
                }
            )

    df = pd.DataFrame(filas, columns=list(_COLUMNAS))
    df["individuo_id"] = df["individuo_id"].astype(int)
    df["sexo"] = df["sexo"].astype(int)
    df["edad"] = df["edad"].astype(float)
    return df
