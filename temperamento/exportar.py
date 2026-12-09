"""Salidas del módulo de Temperamento (MODEL.md §10).

La fase 1 escribe el ΔR² por escenario y el ``LEEME.md``. Las funciones de
fase 2 delegan en ``anima_spine.predictions`` para no escribir a mano los CSV
del contrato.
"""

from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path

import pandas as pd

import anima_spine
from anima_spine import predictions as P
from anima_spine.predictions import ContratoError

from . import parametros

_COLUMNAS_DELTAR2: tuple[str, ...] = (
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


def exportar_deltar2(
    df: pd.DataFrame, directorio: str | Path = "outputs"
) -> Path:
    """Escribe ``deltar2_escenarios_temperamento.csv``.

    Args:
        df: tabla devuelta por ``deltar2.calcular``.
        directorio: carpeta de salida.

    Returns:
        Ruta del archivo escrito.

    Raises:
        ContratoError: si faltan columnas obligatorias.
    """
    faltan = set(_COLUMNAS_DELTAR2) - set(df.columns)
    if faltan:
        raise ContratoError(f"deltar2: faltan columnas {sorted(faltan)}")
    directorio = Path(directorio)
    directorio.mkdir(parents=True, exist_ok=True)
    ruta = directorio / "deltar2_escenarios_temperamento.csv"
    df.loc[:, list(_COLUMNAS_DELTAR2)].to_csv(ruta, index=False)
    return ruta


def exportar_leeme(
    directorio: str | Path = "outputs",
    comando: str = "python -m temperamento.deltar2",
) -> Path:
    """Escribe el ``LEEME.md`` con la trazabilidad de la corrida.

    Args:
        directorio: carpeta de salida.
        comando: comando que regenera las salidas.

    Returns:
        Ruta del archivo escrito.
    """
    directorio = Path(directorio)
    directorio.mkdir(parents=True, exist_ok=True)
    ruta = directorio / "LEEME.md"
    huella = hashlib.sha256(parametros.COHORTE.read_bytes()).hexdigest()
    texto = (
        "# Temperamento · fase 1\n\n"
        f"- Versión de `anima_spine`: {anima_spine.__version__}\n"
        f"- Cohorte: `{parametros.COHORTE.name}`\n"
        f"- Huella SHA-256 de la cohorte: `{huella}`\n"
        f"- Fecha: {date.today().isoformat()}\n"
        f"- Semilla base: {parametros.SEMILLA_BASE}; "
        f"réplicas: 0 a {P.REPLICAS - 1}\n"
        f"- Comando de regeneración: `{comando}`\n"
    )
    ruta.write_text(texto, encoding="utf-8")
    return ruta


def exportar_intervalos(
    filas: list[dict], directorio: str | Path = "outputs"
) -> Path:
    """Escribe ``intervalos_temperamento.csv`` con la función del paquete."""
    return P.exportar_intervalos(
        filas, dominio=parametros.DOMINIO, directorio=directorio
    )


def exportar_predicciones(
    filas: list[dict], directorio: str | Path = "outputs"
) -> Path:
    """Escribe ``predicciones_temperamento.csv`` con la función del paquete."""
    return P.exportar(filas, dominio=parametros.DOMINIO, directorio=directorio)


def exportar_barrido(
    filas: list[dict], directorio: str | Path = "outputs"
) -> Path:
    """Escribe ``barrido_temperamento.csv`` con la función del paquete."""
    return P.exportar_barrido(
        filas, dominio=parametros.DOMINIO, directorio=directorio
    )
