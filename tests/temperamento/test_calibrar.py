"""Pruebas de la conexión con la capa de calibración (TM-20 a TM-24)."""

from __future__ import annotations

import numpy as np
import pytest

from anima_spine import predictions as P
from temperamento import calibrar, parametros

pytestmark = pytest.mark.skipif(
    not calibrar.capa_disponible(), reason="la capa de calibración no está"
)


@pytest.fixture(scope="module")
def calibradores(tabla_base, tabla_permutada):
    """Ajusta la capa en modo modelo y base sobre la réplica 0."""
    from anima_spine.calibracion import ConformalCalibrator, control_permutacion, coverage_report

    cal = ConformalCalibrator(niveles=P.NIVELES).fit(tabla_base, columnas=("mu", "sigma"))
    iv = cal.predict(tabla_base)
    barrido = cal.contar(
        tabla_base, iv, replica=0, semilla=parametros.SEMILLA_BASE
    )
    cal_base = ConformalCalibrator(niveles=P.NIVELES).fit(
        tabla_base, columnas=("mu_base", "sigma_base")
    )
    return {
        "cal": cal,
        "iv": iv,
        "barrido": barrido,
        "cal_base": cal_base,
        "reporte": coverage_report(tabla_base, cal, cal_base),
        "control": control_permutacion(tabla_permutada, cal_base),
    }


def test_TM20_la_capa_corre_sobre_la_tabla(calibradores):
    """TM-20: fit, predict, contar y los diagnósticos corren sin error."""
    assert len(calibradores["iv"]) == 500 * 5 * len(P.NIVELES)
    assert len(calibradores["barrido"]) == 5 * len(P.NIVELES)
    assert set(calibradores["reporte"]) >= {"cobertura", "crps"}
    assert set(calibradores["control"]) == {"por_rasgo", "por_nivel"}


def test_TM21_n_efectivo(calibradores):
    """TM-21: en modo modelo cada persona de calibración cuenta una sola vez."""
    assert (calibradores["cal"].qhat_["n"] == 500).all()
    assert (calibradores["cal_base"].qhat_["n"] == 500).all()


def test_TM22_columnas_y_verificadores_del_paquete(resultado_fase2, cohorte):
    """TM-22: intervalos y barrido tienen las columnas del paquete y lo pasan."""
    iv = resultado_fase2["intervalos"]
    barrido = resultado_fase2["barrido"]
    assert list(iv.columns) == list(P.CAMPOS_INTERVALOS)
    assert list(barrido.columns) == list(P.CAMPOS_BARRIDO)

    rutas = resultado_fase2["rutas"]
    intervalos = P.cargar_intervalos(rutas["intervalos"])
    predicciones = P.cargar(rutas["predicciones"])
    barrido_csv = P.cargar_barrido(rutas["barrido"])
    ids_prueba = set(cohorte.ids("prueba"))
    P.verificar_intervalos(intervalos, predicciones, ids_prueba, parametros.DOMINIO)
    P.verificar_barrido(
        barrido_csv, intervalos, predicciones, ids_prueba, parametros.DOMINIO
    )


def test_TM23_predicciones_toman_el_intervalo_al_90(resultado_fase2):
    """TM-23: el lo/hi al 90 % de las predicciones coincide con iv al 0.90."""
    iv = resultado_fase2["intervalos"]
    principal = iv[np.isclose(iv["nivel"].to_numpy(dtype=float), P.NIVEL_PRINCIPAL)]
    tabla_iv = {
        (int(fila.individuo_id), fila.rasgo): (fila.lo, fila.hi)
        for fila in principal.itertuples(index=False)
    }
    rutas = resultado_fase2["rutas"]
    predicciones = P.cargar(rutas["predicciones"])
    for fila in predicciones:
        lo, hi = tabla_iv[(fila["individuo_id"], fila["rasgo"])]
        assert fila["lo"] == lo
        assert fila["hi"] == hi


def test_TM24_control_permutacion_por_nivel(calibradores):
    """TM-24: por_nivel tiene 6 filas y cada una promedia los 5 rasgos."""
    por_nivel = calibradores["control"]["por_nivel"]
    assert len(por_nivel) == len(P.NIVELES)
    assert (por_nivel["n_rasgos"] == 5).all()
    por_rasgo = calibradores["control"]["por_rasgo"]
    promedios = por_rasgo.groupby("nivel")["cociente"].mean()
    for fila in por_nivel.itertuples(index=False):
        assert fila.cociente_medio == pytest.approx(promedios[fila.nivel])


def test_regresion_P001_modo_base_usa_mu_base(tabla_base):
    """P-001: en modo base lo/hi se centran en mu_base y escalan por sigma_base."""
    from anima_spine.calibracion import ConformalCalibrator

    assert (tabla_base["mu"] != tabla_base["mu_base"]).any()
    cal_base = ConformalCalibrator(niveles=P.NIVELES).fit(
        tabla_base, columnas=("mu_base", "sigma_base")
    )
    iv = cal_base.predict(tabla_base)
    qhat = cal_base.qhat_[["linea_base", "rasgo", "nivel", "qhat"]]
    base = tabla_base[
        ["individuo_id", "rasgo", "linea_base", "mu_base", "sigma_base"]
    ]
    referencia = (
        iv[["individuo_id", "rasgo", "linea_base", "nivel"]]
        .merge(
            base,
            on=["individuo_id", "rasgo", "linea_base"],
            how="left",
            validate="many_to_one",
        )
        .merge(
            qhat,
            on=["linea_base", "rasgo", "nivel"],
            how="left",
            validate="many_to_one",
        )
    )
    esperado_lo = referencia["mu_base"] - referencia["qhat"] * referencia["sigma_base"]
    esperado_hi = referencia["mu_base"] + referencia["qhat"] * referencia["sigma_base"]
    assert np.allclose(iv["lo"].to_numpy(), esperado_lo.to_numpy())
    assert np.allclose(iv["hi"].to_numpy(), esperado_hi.to_numpy())
