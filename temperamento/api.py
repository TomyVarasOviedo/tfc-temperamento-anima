"""API del módulo Temperamento para la web.

Expone la réplica 0 del escenario ``base`` en memoria, sin reimplementar la
simulación, los modelos ni la capa de calibración. La salida sigue la sección
3.3 de ``docs/API_TEMPERAMENTO.md``.

@see docs/API_TEMPERAMENTO.md §3
@see MODEL.md §10
@see CONTRACT.md §6
"""

from __future__ import annotations

import copy
import math
import threading
from dataclasses import dataclass

import numpy as np

from anima_spine import predictions as P

from . import calibrar, parametros, tabla

ESCALA = "puntaje z"

_ANCHO_BASE = {
    "solo intercepto": "ancho_base_intercepto",
    "ancestria sexo edad": "ancho_base_ancestria_sexo_edad",
}

_lock = threading.Lock()
_estado: _Estado | None = None


@dataclass(frozen=True)
class _Estado:
    """Estado preparado de la API, compartido entre consultas.

    @atributo ids     individuo_id de prueba, ordenados.
    @atributo id_min  menor individuo_id de la cohorte.
    @atributo id_max  mayor individuo_id de la cohorte.
    @atributo por_id  salida completa por individuo_id.
    """

    ids: tuple[int, ...]
    id_min: int
    id_max: int
    por_id: dict[int, dict]


def calentar() -> None:
    """Prepara la tabla de la réplica 0 y los dos calibradores.

    Idempotente: si el estado ya está preparado, no hace nada. La primera
    llamada tarda alrededor de 2 s con los imports incluidos; en caliente
    tarda cerca de 0,3 s.

    @raises ContratoError  si la capa de calibración no está disponible.
    """
    _asegurar()


def personas() -> list[int]:
    """Devuelve los individuo_id de la partición de prueba, ordenados.

    @return  los 500 ids de prueba como enteros nativos.
    @raises ContratoError  si la capa de calibración no está disponible.
    """
    return list(_asegurar().ids)


def predecir_temperamento(individuo_id: int) -> dict:
    """Devuelve la salida de una persona de prueba, lista para JSON.

    @param  individuo_id  id de la partición de prueba de la cohorte.
    @return               diccionario con la forma de la sección 3.3.
    @raises TypeError     si el id no es un entero.
    @raises ValueError    si el id está fuera de la cohorte o no es de prueba.
    @raises ContratoError  si la capa de calibración no está disponible.
    @see    docs/API_TEMPERAMENTO.md §3.3
    """
    _exigir_entero(individuo_id)
    estado = _asegurar()
    ident = int(individuo_id)
    if ident < estado.id_min or ident > estado.id_max:
        raise ValueError(
            f"individuo_id: {ident} fuera de la cohorte "
            f"({estado.id_min} a {_miles(estado.id_max)})"
        )
    if ident not in estado.por_id:
        raise ValueError(
            f"individuo_id: {ident} no pertenece a la partición de prueba"
        )
    return copy.deepcopy(estado.por_id[ident])


def _asegurar() -> _Estado:
    """Devuelve el estado preparado, construyéndolo una sola vez."""
    global _estado
    with _lock:
        if _estado is None:
            _estado = _construir_estado()
        return _estado


def _reiniciar() -> None:
    """Descarta el estado preparado. Solo para pruebas."""
    global _estado
    with _lock:
        _estado = None


def _exigir_entero(individuo_id: object) -> None:
    """Comprueba que el id sea un entero y no un booleano.

    @raises TypeError  si el id no es entero o es un bool.
    """
    if isinstance(individuo_id, bool) or not isinstance(
        individuo_id, (int, np.integer)
    ):
        raise TypeError(
            "individuo_id: se esperaba un entero, "
            f"se recibió {type(individuo_id).__name__}"
        )


def _construir_estado() -> _Estado:
    """Arma la tabla, ajusta los calibradores y precalcula la salida."""
    calibrar._exigir_capa()
    df = tabla.construir_tabla("base", semilla=parametros.SEMILLA_BASE)
    cal = calibrar.ConformalCalibrator(niveles=P.NIVELES).fit(
        df, columnas=("mu", "sigma")
    )
    cal_base = calibrar.ConformalCalibrator(niveles=P.NIVELES).fit(
        df, columnas=("mu_base", "sigma_base")
    )
    iv = cal.predict(df)
    iv_base = cal_base.predict(df)

    declarados = parametros.h2_observada("base")
    declarado_por_rasgo = {
        rasgo: float(valor)
        for rasgo, valor in zip(parametros.RASGOS, declarados, strict=True)
    }
    ordenados = sorted(
        parametros.RASGOS,
        key=lambda rasgo: declarado_por_rasgo[rasgo],
        reverse=True,
    )
    orden_por_rasgo = {
        rasgo: posicion for posicion, rasgo in enumerate(ordenados, start=1)
    }

    modelo: dict[tuple[int, str], dict[float, tuple[float, float]]] = {}
    for fila in iv.itertuples(index=False):
        clave = (int(fila.individuo_id), str(fila.rasgo))
        modelo.setdefault(clave, {})[float(fila.nivel)] = (
            float(fila.lo),
            float(fila.hi),
        )

    base: dict[tuple[str, int, str], dict[float, tuple[float, float]]] = {}
    for fila in iv_base.itertuples(index=False):
        clave = (str(fila.linea_base), int(fila.individuo_id), str(fila.rasgo))
        base.setdefault(clave, {})[float(fila.nivel)] = (
            float(fila.lo),
            float(fila.hi),
        )

    prueba = df[df["particion"] == "prueba"]
    centros: dict[tuple[int, str], tuple[float, float]] = {}
    referencia = prueba[prueba["linea_base"] == P.LINEAS_BASE[0]]
    for fila in referencia.itertuples(index=False):
        centros[(int(fila.individuo_id), str(fila.rasgo))] = (
            float(fila.mu),
            float(fila.y_real),
        )

    ids = tuple(sorted(int(ident) for ident in prueba["individuo_id"].unique()))
    por_id: dict[int, dict] = {}
    for ident in ids:
        rasgos: list[dict] = []
        for rasgo in ordenados:
            intervalos: dict[str, list[float]] = {}
            ancho: dict[str, float] = {}
            for nivel in P.NIVELES:
                lo, hi = modelo[(ident, rasgo)][float(nivel)]
                clave = _clave_nivel(nivel)
                intervalos[clave] = [lo, hi]
                ancho[clave] = hi - lo

            anchos_base: dict[str, dict[str, float]] = {}
            for linea_base, campo in _ANCHO_BASE.items():
                valores: dict[str, float] = {}
                for nivel in P.NIVELES:
                    lo, hi = base[(linea_base, ident, rasgo)][float(nivel)]
                    valores[_clave_nivel(nivel)] = hi - lo
                anchos_base[campo] = valores

            centro, valor_real = centros[(ident, rasgo)]
            rasgos.append(
                {
                    "rasgo": rasgo,
                    "nombre": parametros.NOMBRES[rasgo],
                    "centro": centro,
                    "valor_real": valor_real,
                    "intervalos": intervalos,
                    "ancho": ancho,
                    "ancho_base_intercepto": anchos_base["ancho_base_intercepto"],
                    "ancho_base_ancestria_sexo_edad": anchos_base[
                        "ancho_base_ancestria_sexo_edad"
                    ],
                    "nivel_declarado": declarado_por_rasgo[rasgo],
                    "orden": orden_por_rasgo[rasgo],
                    "percentil_centro": _percentil(centro),
                    "percentil_valor_real": _percentil(valor_real),
                }
            )

        por_id[ident] = {
            "dominio": parametros.DOMINIO,
            "individuo_id": ident,
            "particion": "prueba",
            "cobertura_garantizada": True,
            "replica": 0,
            "semilla": int(parametros.SEMILLA_BASE),
            "niveles": [float(nivel) for nivel in P.NIVELES],
            "nivel_por_omision": float(P.NIVEL_PRINCIPAL),
            "escala": ESCALA,
            "rasgos": rasgos,
        }

    return _Estado(
        ids=ids,
        id_min=int(df["individuo_id"].min()),
        id_max=int(df["individuo_id"].max()),
        por_id=por_id,
    )


def _clave_nivel(nivel: float) -> str:
    """Devuelve la clave de texto del nivel, igual que ``formato.py``."""
    return format(nivel, "g")


def _percentil(valor: float) -> float:
    """Convierte un puntaje z en percentil con la normal estándar.

    @param  valor  puntaje z.
    @return        100 · Φ(valor), entre 0 y 100.
    """
    return 100.0 * 0.5 * (1.0 + math.erf(float(valor) / math.sqrt(2.0)))


def _miles(valor: int) -> str:
    """Formatea un entero con punto de miles."""
    return f"{valor:,}".replace(",", ".")
