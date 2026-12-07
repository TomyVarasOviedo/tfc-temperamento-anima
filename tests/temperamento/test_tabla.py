"""Pruebas de la tabla larga del contrato (TM-08 a TM-18)."""

from __future__ import annotations

import dataclasses
import hashlib

import numpy as np
import pandas as pd
import pytest

from anima_spine import predictions as P
from anima_spine.predictions import ContratoError
from temperamento import parametros, simulacion, tabla

CLAVE = ["individuo_id", "rasgo", "linea_base"]


def _ordenada(df: pd.DataFrame) -> pd.DataFrame:
    return df.sort_values(CLAVE, kind="mergesort").reset_index(drop=True)


def test_TM08_forma_y_valores_de_columnas(tabla_base):
    """TM-08: 20.000 filas, un dominio, los cinco rasgos y las dos líneas base."""
    df = tabla_base
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 20_000
    assert set(df["dominio"]) == {parametros.DOMINIO}
    assert set(df["rasgo"]) == set(parametros.RASGOS)
    assert set(df["linea_base"]) == set(P.LINEAS_BASE)


def test_TM09_ids_y_particiones_de_la_cohorte(tabla_base, cohorte):
    """TM-09: individuo_id es entero y coincide con la cohorte 2.0."""
    df = tabla_base
    assert pd.api.types.is_integer_dtype(df["individuo_id"])
    ids = {f["individuo_id"] for f in cohorte.filas}
    assert set(df["individuo_id"]) == ids
    mapa = df.drop_duplicates("individuo_id").set_index("individuo_id")["particion"]
    for fila in cohorte.filas:
        assert mapa[fila["individuo_id"]] == fila["particion"]


def test_TM10_clave_unica_y_dos_lineas_base(tabla_base):
    """TM-10: la clave es única y cada individuo × rasgo tiene las dos líneas."""
    df = tabla_base
    assert not df.duplicated(subset=CLAVE).any()
    conteo = df.groupby(["individuo_id", "rasgo"])["linea_base"].nunique()
    assert (conteo == len(P.LINEAS_BASE)).all()


def test_TM11_v10_columnas_iguales_entre_lineas(tabla_base):
    """TM-11: V10 se cumple con igualdad exacta, sin tolerancia."""
    df = tabla_base
    izquierda, derecha = P.LINEAS_BASE
    for columna in (
        "mu",
        "sigma",
        "y_real",
        "particion",
        "mu_oraculo",
        "sigma_oraculo",
        "sexo",
    ):
        pares = df.pivot(
            index=["individuo_id", "rasgo"],
            columns="linea_base",
            values=columna,
        )
        assert (pares[izquierda].astype(object) == pares[derecha].astype(object)).all()


def test_TM12_sin_nan_ni_sigmas_no_positivas(tabla_base):
    """TM-12: sin NaN ni infinitos, sigmas positivas y sexo en {0, 1}."""
    df = tabla_base
    for columna in (
        "y_real",
        "mu",
        "sigma",
        "mu_base",
        "sigma_base",
        "mu_oraculo",
        "sigma_oraculo",
        "edad",
    ):
        valores = df[columna].to_numpy(dtype=float)
        assert np.all(np.isfinite(valores)), columna
    for columna in ("sigma", "sigma_base", "sigma_oraculo"):
        assert (df[columna] > 0).all(), columna
    assert set(df["sexo"]) <= {0, 1}


def test_TM13_sin_fuga_de_calibracion_ni_prueba(tabla_base, monkeypatch):
    """TM-13: alterar y_real fuera de entrenamiento no cambia ningún ajuste."""
    sp, sim = simulacion.simular_cohorte("base", 0)
    train = simulacion.mascara_particion(sp, parametros.PARTICION_ENTRENAMIENTO)
    y_alterada = sim.y_real.copy()
    y_alterada[~train] += 100.0
    sim_alterada = dataclasses.replace(sim, y_real=y_alterada)

    monkeypatch.setattr(
        simulacion, "simular_cohorte", lambda *args, **kwargs: (sp, sim_alterada)
    )
    df_alterada = tabla.construir_tabla("base", 0)

    a = _ordenada(tabla_base)
    b = _ordenada(df_alterada)
    for columna in ("mu", "sigma", "mu_base", "sigma_base"):
        np.testing.assert_array_equal(a[columna], b[columna])
    assert not np.array_equal(a["y_real"], b["y_real"])


def test_TM14_sigma_constante_por_rasgo(tabla_base):
    """TM-14: sigma es constante por rasgo y sigma_base por rasgo y línea."""
    df = tabla_base
    for _, grupo in df.groupby("rasgo"):
        assert grupo["sigma"].nunique() == 1
    for _, grupo in df.groupby(["rasgo", "linea_base"]):
        assert grupo["sigma_base"].nunique() == 1


def test_TM15_tabla_permutada_solo_cambia_mu_y_sigma(tabla_base, tabla_permutada):
    """TM-15: la tabla permutada conserva todo salvo mu y sigma."""
    a = _ordenada(tabla_base)
    b = _ordenada(tabla_permutada)
    assert a.shape == b.shape
    for columna in a.columns:
        if columna in ("mu", "sigma"):
            continue
        assert a[columna].equals(b[columna]), columna
    assert not np.array_equal(a["mu"], b["mu"])
    assert not np.array_equal(a["sigma"], b["sigma"])


def test_TM16_tabla_valida_para_la_capa(tabla_base):
    """TM-16: la tabla pasa el validador local y el de la capa de calibración."""
    pytest.importorskip("anima_spine.calibracion")
    from anima_spine.calibracion import _validar

    tabla.validar_tabla(tabla_base)
    _validar(tabla_base)


def test_TM17_la_cohorte_no_se_modifica():
    """TM-17: construir la tabla no altera la huella de la cohorte."""
    if not parametros.COHORTE.exists():
        pytest.skip("falta la cohorte compartida")
    antes = hashlib.sha256(parametros.COHORTE.read_bytes()).hexdigest()
    tabla.construir_tabla("base", 0)
    despues = hashlib.sha256(parametros.COHORTE.read_bytes()).hexdigest()
    assert antes == despues


def test_TM18_misma_semilla_tabla_identica(tabla_base):
    """TM-18: misma semilla da la misma tabla; otra réplica da g distinto."""
    repetida = tabla.construir_tabla("base", 0)
    assert tabla_base.equals(repetida)
    otra = tabla.construir_tabla("base", 1)
    assert not tabla_base.equals(otra)


@pytest.mark.parametrize(
    "columna",
    [
        "mu",
        "sigma",
        "y_real",
        "particion",
        "mu_oraculo",
        "sigma_oraculo",
        "sexo",
    ],
)
def test_validar_tabla_detecta_columna_distinta_entre_lineas(tabla_base, columna):
    """La validación sin pivotes sigue detectando diferencias entre líneas base."""
    alterada = tabla_base.copy()
    fila = alterada.index[alterada["linea_base"] == P.LINEAS_BASE[1]][0]
    if columna == "particion":
        actual = alterada.at[fila, columna]
        alterada.at[fila, columna] = (
            "prueba" if actual != "prueba" else "entrenamiento"
        )
    elif columna == "sexo":
        alterada.at[fila, columna] = 1 - int(alterada.at[fila, columna])
    else:
        alterada.at[fila, columna] = float(alterada.at[fila, columna]) + 1.0
    with pytest.raises(ContratoError, match="distintos entre las dos líneas base"):
        tabla.validar_tabla(alterada)
