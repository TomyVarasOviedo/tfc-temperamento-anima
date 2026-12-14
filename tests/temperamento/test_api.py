"""Pruebas de la API del módulo Temperamento (API-01 a API-11)."""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from statistics import NormalDist

import numpy as np
import pytest

from anima_spine import predictions as P
from anima_spine.calibracion import ConformalCalibrator
from temperamento import api, parametros

CLAVES_SALIDA = {
    "dominio",
    "individuo_id",
    "particion",
    "cobertura_garantizada",
    "replica",
    "semilla",
    "niveles",
    "nivel_por_omision",
    "escala",
    "rasgos",
}

CLAVES_RASGO = {
    "rasgo",
    "nombre",
    "centro",
    "valor_real",
    "intervalos",
    "ancho",
    "ancho_base_intercepto",
    "ancho_base_ancestria_sexo_edad",
    "nivel_declarado",
    "orden",
    "percentil_centro",
    "percentil_valor_real",
}


@pytest.fixture(autouse=True)
def estado_limpio():
    """Deja la API sin preparar antes y después de cada prueba."""
    api._reiniciar()
    yield
    api._reiniciar()


def test_API01_personas(tabla_base):
    """API-01: personas devuelve exactamente los 500 ids de prueba, ordenados."""
    esperados = sorted(
        int(ident)
        for ident in tabla_base.loc[
            tabla_base["particion"] == "prueba", "individuo_id"
        ].unique()
    )
    assert api.personas() == esperados
    assert len(esperados) == 500
    assert all(isinstance(ident, int) for ident in api.personas())


def test_API02_estructura_y_orden():
    """API-02: claves de la salida, orden E, O, N, C, A y claves de nivel."""
    salida = api.predecir_temperamento(api.personas()[0])
    assert set(salida) == CLAVES_SALIDA
    assert salida["dominio"] == parametros.DOMINIO
    assert salida["particion"] == "prueba"
    assert salida["cobertura_garantizada"] is True
    assert salida["replica"] == 0
    assert salida["semilla"] == parametros.SEMILLA_BASE
    assert salida["niveles"] == list(P.NIVELES)
    assert salida["nivel_por_omision"] == P.NIVEL_PRINCIPAL
    assert salida["escala"] == "puntaje z"

    esperados = ["E", "O", "N", "C", "A"]
    assert [rasgo["rasgo"] for rasgo in salida["rasgos"]] == esperados
    assert [rasgo["orden"] for rasgo in salida["rasgos"]] == [1, 2, 3, 4, 5]

    declarados = parametros.h2_observada("base")
    declarado_por_rasgo = dict(zip(parametros.RASGOS, declarados, strict=True))
    claves_nivel = [format(nivel, "g") for nivel in P.NIVELES]

    for rasgo in salida["rasgos"]:
        assert set(rasgo) == CLAVES_RASGO
        assert rasgo["nombre"] == parametros.NOMBRES[rasgo["rasgo"]]
        assert rasgo["nivel_declarado"] == declarado_por_rasgo[rasgo["rasgo"]]
        assert list(rasgo["intervalos"]) == claves_nivel
        assert list(rasgo["ancho"]) == claves_nivel
        assert list(rasgo["ancho_base_intercepto"]) == claves_nivel
        assert list(rasgo["ancho_base_ancestria_sexo_edad"]) == claves_nivel


def test_API03_intervalos_coinciden_con_csv(tabla_base, tmp_path):
    """API-03: lo y hi coinciden con intervalos_temperamento.csv de la réplica 0."""
    cal = ConformalCalibrator(niveles=P.NIVELES).fit(
        tabla_base, columnas=("mu", "sigma")
    )
    iv = cal.predict(tabla_base)
    ruta = P.exportar_intervalos(
        iv.to_dict("records"),
        dominio=parametros.DOMINIO,
        directorio=tmp_path,
    )
    filas = P.cargar_intervalos(ruta)

    referencia: dict[tuple[int, str], dict[float, tuple[float, float]]] = {}
    for fila in filas:
        clave = (fila["individuo_id"], fila["rasgo"])
        referencia.setdefault(clave, {})[round(fila["nivel"], 6)] = (
            fila["lo"],
            fila["hi"],
        )

    for ident in api.personas():
        salida = api.predecir_temperamento(ident)
        for rasgo in salida["rasgos"]:
            for nivel in P.NIVELES:
                lo, hi = referencia[(ident, rasgo["rasgo"])][round(nivel, 6)]
                assert rasgo["intervalos"][format(nivel, "g")] == [lo, hi]


def test_API04_intervalos_anidados():
    """API-04: al subir el nivel, lo no sube y hi no baja."""
    salida = api.predecir_temperamento(api.personas()[0])
    for rasgo in salida["rasgos"]:
        for menor, mayor in zip(P.NIVELES, P.NIVELES[1:]):
            lo_menor, hi_menor = rasgo["intervalos"][format(menor, "g")]
            lo_mayor, hi_mayor = rasgo["intervalos"][format(mayor, "g")]
            assert lo_mayor <= lo_menor + 1e-12
            assert hi_mayor >= hi_menor - 1e-12


def test_API05_ancho_constante_por_rasgo_y_nivel():
    """API-05: el ancho es el mismo para todas las personas en cada rasgo y nivel."""
    salidas = [api.predecir_temperamento(ident) for ident in api.personas()]
    for rasgo in parametros.RASGOS:
        for nivel in P.NIVELES:
            clave = format(nivel, "g")
            anchos = [
                salida_rasgo["ancho"][clave]
                for salida in salidas
                for salida_rasgo in salida["rasgos"]
                if salida_rasgo["rasgo"] == rasgo
            ]
            assert np.allclose(anchos, anchos[0], rtol=1e-12, atol=0.0)


def test_API06_percentiles():
    """API-06: los percentiles están entre 0 y 100 y son 100 · Φ(z)."""
    normal = NormalDist()
    salida = api.predecir_temperamento(api.personas()[0])
    for rasgo in salida["rasgos"]:
        for campo in ("percentil_centro", "percentil_valor_real"):
            assert 0.0 <= rasgo[campo] <= 100.0
            z = rasgo["centro"] if campo == "percentil_centro" else rasgo["valor_real"]
            assert rasgo[campo] == pytest.approx(100.0 * normal.cdf(z), abs=1e-9)


def test_API07_errores(tabla_base):
    """API-07: id no entero, fuera de rango y fuera de la partición de prueba."""
    with pytest.raises(TypeError):
        api.predecir_temperamento("1501")
    with pytest.raises(TypeError):
        api.predecir_temperamento(1501.0)
    with pytest.raises(TypeError):
        api.predecir_temperamento(True)

    with pytest.raises(ValueError, match="fuera de la cohorte"):
        api.predecir_temperamento(0)
    with pytest.raises(ValueError, match="fuera de la cohorte"):
        api.predecir_temperamento(2500)

    fuera = sorted(
        set(int(ident) for ident in tabla_base["individuo_id"])
        - set(api.personas())
    )[0]
    with pytest.raises(ValueError, match="no pertenece a la partición de prueba"):
        api.predecir_temperamento(fuera)

    ident = np.int64(api.personas()[0])
    assert api.predecir_temperamento(ident)["individuo_id"] == int(ident)


def test_API08_determinismo():
    """API-08: dos llamadas y dos arranques dan exactamente la misma salida."""
    ident = api.personas()[0]
    primera = api.predecir_temperamento(ident)
    segunda = api.predecir_temperamento(ident)
    assert primera == segunda

    api._reiniciar()
    tras_arranque = api.predecir_temperamento(ident)
    assert tras_arranque == primera


def test_API09_hilos_preparan_una_sola_vez(tabla_base, monkeypatch):
    """API-09: llamadas en paralelo sin calentar preparan una sola vez."""
    ident = int(
        tabla_base.loc[tabla_base["particion"] == "prueba", "individuo_id"].min()
    )
    cuenta = {"preparaciones": 0}
    original = api._construir_estado

    def contador():
        cuenta["preparaciones"] += 1
        return original()

    monkeypatch.setattr(api, "_construir_estado", contador)
    with ThreadPoolExecutor(max_workers=8) as ejecutor:
        salidas = list(
            ejecutor.map(api.predecir_temperamento, [ident] * 32)
        )

    assert cuenta["preparaciones"] == 1
    assert all(salida == salidas[0] for salida in salidas)


def test_API10_json_sin_conversion():
    """API-10: la salida pasa a JSON sin conversión y sin NaN."""
    salida = api.predecir_temperamento(api.personas()[0])
    texto = json.dumps(salida, ensure_ascii=False, allow_nan=False)
    assert json.loads(texto)["individuo_id"] == salida["individuo_id"]


def test_API11_rendimiento(tabla_base):
    """API-11: después de calentar, una consulta tarda menos de 50 ms."""
    ids = sorted(
        int(ident)
        for ident in tabla_base.loc[
            tabla_base["particion"] == "prueba", "individuo_id"
        ].unique()
    )
    api.calentar()
    api.predecir_temperamento(ids[0])

    inicio = time.perf_counter()
    for ident in ids[:50]:
        api.predecir_temperamento(ident)
    promedio = (time.perf_counter() - inicio) / 50
    assert promedio < 0.05
