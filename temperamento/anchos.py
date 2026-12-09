"""Diagnóstico de anchos modelo/base de Temperamento (MODEL.md §13.2, P-007).

Calcula el cociente entre el ancho de los intervalos del modelo y el de la
línea base ``"solo intercepto"`` para cada réplica, y resume su dispersión
por rasgo. No es un criterio pasa/no pasa: es el diagnóstico del resultado
no estricto de ``MODEL.md`` §13.2.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from anima_spine import predictions as P
from anima_spine.predictions import ContratoError

from . import calibrar, parametros, tabla

_COLUMNAS_COCIENTES: tuple[str, ...] = ("replica", "rasgo", "cociente")
_COLUMNAS_RESUMEN: tuple[str, ...] = (
    "rasgo",
    "n",
    "media",
    "desvio",
    "error_estandar",
    "ic_inf",
    "ic_sup",
    "minimo",
    "maximo",
    "objetivo",
)


def _exigir_capa() -> None:
    """Levanta un error si la capa de calibración no está en el paquete."""
    if not calibrar.capa_disponible():
        raise ContratoError(
            "calibracion: la capa no está en anima_spine; "
            "el diagnóstico de anchos queda en espera"
        )


def cocientes_modelo_base(
    replicas: int | None = None,
    *,
    escenario: str = "base",
    ruta=parametros.COHORTE,
) -> pd.DataFrame:
    """Calcula el cociente de anchos modelo/base por réplica y rasgo.

    En cada réplica ajusta la capa en modo modelo y en modo base, arma el
    ``coverage_report`` y toma ``ancho_medio / ancho_solo_intercepto`` en el
    nivel principal (``P.NIVEL_PRINCIPAL``).

    Args:
        replicas: cantidad de réplicas. Por defecto, ``P.REPLICAS``.
        escenario: escenario de señal simulado.
        ruta: ruta del CSV de la cohorte.

    Returns:
        ``pandas.DataFrame`` con una fila por réplica y rasgo, columnas
        ``replica``, ``rasgo`` y ``cociente``.

    Raises:
        ContratoError: si la capa no está o ``replicas`` no es positivo.

    @see MODEL.md §13.2
    """
    _exigir_capa()
    replicas = P.REPLICAS if replicas is None else int(replicas)
    if replicas <= 0:
        raise ContratoError("replicas: se esperaba un entero positivo")

    filas: list[dict[str, object]] = []
    for replica in range(replicas):
        df = tabla.construir_tabla(escenario, replica, ruta=ruta)
        cal = calibrar.ConformalCalibrator(niveles=P.NIVELES).fit(
            df, columnas=("mu", "sigma")
        )
        cal_base = calibrar.ConformalCalibrator(niveles=P.NIVELES).fit(
            df, columnas=("mu_base", "sigma_base")
        )
        reporte = calibrar.coverage_report(df, cal, cal_base)["cobertura"]
        principal = reporte[
            np.isclose(reporte["nivel"].to_numpy(dtype=float), P.NIVEL_PRINCIPAL)
        ]
        for fila in principal.itertuples(index=False):
            filas.append(
                {
                    "replica": replica,
                    "rasgo": fila.rasgo,
                    "cociente": fila.ancho_medio / fila.ancho_solo_intercepto,
                }
            )

    return pd.DataFrame(filas, columns=list(_COLUMNAS_COCIENTES))


def resumen_anchos(
    cocientes: pd.DataFrame,
    escenario: str = "base",
) -> pd.DataFrame:
    """Resume la media y la dispersión del cociente por rasgo.

    El objetivo de cada rasgo es ``sqrt(1 - h²_obs)`` según ``MODEL.md``
    §13.2. Con una sola réplica, el desvío y el intervalo salen como ``NaN``.

    Args:
        cocientes: tabla devuelta por ``cocientes_modelo_base``.
        escenario: escenario de señal usado para el objetivo.

    Returns:
        ``pandas.DataFrame`` con una fila por rasgo, en el orden canónico
        ``E, A, C, N, O``, y las columnas de ``_COLUMNAS_RESUMEN``.

    Raises:
        ContratoError: si faltan columnas o algún rasgo no tiene filas.

    @see MODEL.md §13.2
    """
    faltan = set(_COLUMNAS_COCIENTES) - set(cocientes.columns)
    if faltan:
        raise ContratoError(f"cocientes: faltan columnas {sorted(faltan)}")
    if cocientes.empty:
        raise ContratoError("cocientes: no hay filas")

    objetivo = dict(
        zip(
            parametros.RASGOS,
            np.sqrt(1.0 - parametros.h2_observada(escenario)),
            strict=True,
        )
    )

    filas: list[dict[str, object]] = []
    for rasgo in parametros.RASGOS:
        valores = cocientes.loc[
            cocientes["rasgo"] == rasgo, "cociente"
        ].to_numpy(dtype=float)
        if valores.size == 0:
            raise ContratoError(f"cocientes: no hay filas para rasgo={rasgo!r}")

        n = int(valores.size)
        media = float(np.mean(valores))
        if n > 1:
            desvio = float(np.std(valores, ddof=1))
            error = desvio / np.sqrt(n)
            t = float(stats.t.ppf(0.975, n - 1))
            ic_inf = media - t * error
            ic_sup = media + t * error
        else:
            desvio = error = ic_inf = ic_sup = float("nan")

        filas.append(
            {
                "rasgo": rasgo,
                "n": n,
                "media": media,
                "desvio": desvio,
                "error_estandar": error,
                "ic_inf": ic_inf,
                "ic_sup": ic_sup,
                "minimo": float(np.min(valores)),
                "maximo": float(np.max(valores)),
                "objetivo": float(objetivo[rasgo]),
            }
        )

    return pd.DataFrame(filas, columns=list(_COLUMNAS_RESUMEN))
