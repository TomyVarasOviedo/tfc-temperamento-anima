"""Fase 2: conexión de Temperamento con la capa de calibración.

Orquesta las réplicas del escenario ``base``, llama a
``anima_spine.calibracion`` y exporta intervalos, predicciones y barrido con
las funciones de ``anima_spine.predictions``. El módulo no calcula q̂ ni
intervalos: solo arma la tabla y delega en la capa común.

@see MODEL.md §8 y §10
@see CONTRACT.md §7.7
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from anima_spine import predictions as P
from anima_spine.predictions import ContratoError

from . import exportar, parametros, tabla

try:
    from anima_spine.calibracion import (
        ConformalCalibrator,
        control_permutacion,
        coverage_report,
    )
except ImportError:  # pragma: no cover - depende de la versión del paquete
    ConformalCalibrator = None
    control_permutacion = None
    coverage_report = None

_DIAGNOSTICOS = {
    "cobertura": "diagnostico_cobertura_temperamento.csv",
    "crps": "diagnostico_crps_temperamento.csv",
    "cobertura_por_sexo": "diagnostico_cobertura_sexo_temperamento.csv",
}


def capa_disponible() -> bool:
    """Indica si la capa de calibración se pudo importar.

    @return  ``True`` si ``anima_spine.calibracion`` está disponible.
    """
    return ConformalCalibrator is not None


def _exigir_capa() -> None:
    """Levanta un error si la capa de calibración no está en el paquete.

    @raises ContratoError  si la capa no está disponible.
    """
    if not capa_disponible():
        raise ContratoError(
            "calibracion: la capa no está en anima_spine; la fase 2 queda en espera"
        )


def construir_predicciones(df: pd.DataFrame, iv: pd.DataFrame) -> list[dict]:
    """Arma las filas de ``predicciones_temperamento.csv`` para la prueba.

    Toma ``lo`` y ``hi`` del nivel principal de ``iv``; nunca los recalcula.
    Cada individuo de prueba aparece una vez por rasgo y línea base.

    @param  df  tabla larga del contrato.
    @param  iv  intervalos devueltos por ``ConformalCalibrator.predict`` en
                modo modelo, sin ``linea_base``.
    @return     lista de diccionarios con las columnas de ``P.CAMPOS``.
    @raises ContratoError  si falta algún intervalo del nivel principal.
    """
    prueba = df[df["particion"] == "prueba"].copy()
    principal = iv[np.isclose(iv["nivel"].to_numpy(dtype=float), P.NIVEL_PRINCIPAL)]
    principal = principal[["individuo_id", "rasgo", "lo", "hi"]]
    datos = prueba.merge(
        principal,
        on=["individuo_id", "rasgo"],
        how="left",
        validate="many_to_one",
    )
    if datos[["lo", "hi"]].isna().any().any():
        raise ContratoError("iv: faltan intervalos del nivel principal en prueba")
    datos = datos.sort_values(
        ["individuo_id", "rasgo", "linea_base"], kind="mergesort"
    ).reset_index(drop=True)
    return datos[list(P.CAMPOS)].to_dict("records")


def _guardar_diagnosticos(
    reporte: dict[str, pd.DataFrame],
    control: dict[str, pd.DataFrame],
    directorio: Path,
) -> dict[str, Path]:
    """Escribe los diagnósticos de la réplica 0 sin pisar los archivos del paquete.

    @param  reporte     salida de ``coverage_report``.
    @param  control     salida de ``control_permutacion``.
    @param  directorio  carpeta de salida.
    @return             mapa de nombre lógico a ruta escrita.
    """
    directorio.mkdir(parents=True, exist_ok=True)
    rutas: dict[str, Path] = {}
    for clave, nombre in _DIAGNOSTICOS.items():
        if clave not in reporte:
            continue
        ruta = directorio / nombre
        reporte[clave].to_csv(ruta, index=False)
        rutas[clave] = ruta
    for clave, nombre in (
        ("por_rasgo", "diagnostico_permutacion_por_rasgo_temperamento.csv"),
        ("por_nivel", "diagnostico_permutacion_por_nivel_temperamento.csv"),
    ):
        ruta = directorio / nombre
        control[clave].to_csv(ruta, index=False)
        rutas[clave] = ruta
    return rutas


def ejecutar_replicas(
    replicas: int | None = None,
    *,
    escenario: str = "base",
    ruta=parametros.COHORTE,
    directorio: str | Path = "outputs",
    exportar_salidas: bool = True,
) -> dict[str, object]:
    """Corre las réplicas de Temperamento y exporta las salidas de la fase 2.

    @param  replicas         cantidad de réplicas; por defecto ``P.REPLICAS``.
    @param  escenario        escenario de señal que pasa por la capa.
    @param  ruta             ruta del CSV de la cohorte.
    @param  directorio       carpeta de salida.
    @param  exportar_salidas  si es ``False`` no escribe archivos.
    @return                  diccionario con barrido, cobertura, diagnósticos y
                             rutas de las salidas.
    @raises ContratoError    si la capa no está o una tabla viola el contrato.
    """
    _exigir_capa()
    replicas = P.REPLICAS if replicas is None else int(replicas)
    if replicas <= 0:
        raise ContratoError("replicas: se esperaba un entero positivo")
    directorio = Path(directorio)
    barras: list[pd.DataFrame] = []
    diagnosticos: dict[str, object] = {}
    rutas: dict[str, Path] = {}
    iv_principal: pd.DataFrame | None = None
    df_principal: pd.DataFrame | None = None

    for replica in range(replicas):
        semilla = parametros.SEMILLA_BASE + replica
        df = tabla.construir_tabla(escenario, replica, ruta=ruta)
        # fit valida la tabla completa (CONTRACT.md §6.3); no se repite acá.
        cal = ConformalCalibrator(niveles=P.NIVELES).fit(
            df, columnas=("mu", "sigma")
        )
        iv = cal.predict(df)
        barras.append(cal.contar(df, iv, replica=replica, semilla=semilla))

        if replica == 0:
            cal_base = ConformalCalibrator(niveles=P.NIVELES).fit(
                df, columnas=("mu_base", "sigma_base")
            )
            reporte = coverage_report(df, cal, cal_base)
            control = control_permutacion(
                tabla.construir_tabla_permutada(escenario, replica, ruta=ruta),
                cal_base,
            )
            diagnosticos = {"coverage_report": reporte, "control_permutacion": control}
            iv_principal = iv
            df_principal = df
            if exportar_salidas:
                rutas["intervalos"] = P.exportar_intervalos(
                    iv.to_dict("records"),
                    dominio=parametros.DOMINIO,
                    directorio=directorio,
                )
                rutas["predicciones"] = exportar.exportar_predicciones(
                    construir_predicciones(df, iv), directorio=directorio
                )
                rutas.update(_guardar_diagnosticos(reporte, control, directorio))

    barrido = pd.concat(barras, ignore_index=True)
    cobertura = P.cobertura_promedio(barrido.to_dict("records"))
    if exportar_salidas:
        rutas["barrido"] = P.exportar_barrido(
            barrido.to_dict("records"),
            dominio=parametros.DOMINIO,
            directorio=directorio,
        )
        rutas["leeme"] = exportar.exportar_leeme(
            directorio=directorio, comando="python -m temperamento.calibrar"
        )

    return {
        "barrido": barrido,
        "cobertura": cobertura,
        "diagnosticos": diagnosticos,
        "intervalos": iv_principal,
        "tabla": df_principal,
        "rutas": rutas,
    }


def main() -> None:
    """Corre la fase 2 y escribe las salidas de Temperamento."""
    resultado = ejecutar_replicas()
    print("Cobertura promedio por rasgo y nivel:")
    for rasgo, por_nivel in resultado["cobertura"].items():
        valores = ", ".join(
            f"{nivel:.2f}={valor:.3f}" for nivel, valor in por_nivel.items()
        )
        print(f"  {rasgo}: {valores}")
    for nombre, ruta in resultado["rutas"].items():
        print(f"  {nombre}: {ruta}")


if __name__ == "__main__":
    main()
