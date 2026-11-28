"""Simulación del genotipo y del fenotipo de Temperamento.

El esquema es el de la sección 4 de ``MODEL.md``::

    g ~ N(0, G)
    e ~ N(0, Sigma_E), independiente de g
    t = g + e
    y_real = sqrt(alpha) * t + sqrt(1 - alpha) * epsilon

``g`` es el puntaje genético que ve el predictor, ``t`` el rasgo latente e
``y_real`` la respuesta observada en el IPIP-NEO-120 (escala z). La verdad
simulada permite construir las columnas oráculo de la tabla del contrato.

Cada paso aleatorio usa un flujo de semilla separado. Así, agregar o quitar
un paso no cambia los números de los demás.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from anima_spine.predictions import ContratoError

from . import matrices, parametros


@dataclass(frozen=True)
class Simulacion:
    """Resultado de simular una muestra.

    Attributes:
        escenario: escenario de señal usado.
        g: puntaje genético que ve el predictor, forma ``(n, 5)``.
        t: rasgo latente, forma ``(n, 5)``.
        y_real: puntaje observado del IPIP-NEO-120, forma ``(n, 5)``.
        epsilon: error de medición independiente, forma ``(n, 5)``.
        mu_oraculo: media verdadera dado el genotipo, forma ``(n, 5)``.
        sigma_oraculo: desvío verdadero por rasgo, forma ``(5,)``.
    """

    escenario: str
    g: np.ndarray
    t: np.ndarray
    y_real: np.ndarray
    epsilon: np.ndarray
    mu_oraculo: np.ndarray
    sigma_oraculo: np.ndarray


def simular(n: int, escenario: str, replica: int = 0) -> Simulacion:
    """Simula ``n`` personas para un escenario de señal y una réplica.

    La semilla se deriva de forma determinística de
    ``SEMILLA_BASE + replica``. Los flujos de ``g``, ``e``, ``epsilon`` y la
    permutación se generan con ``SeedSequence.spawn`` y son independientes
    entre sí. El orden fijo de los ``spawn`` está documentado en
    ``_flujos`` y en ``flujo_permutacion``.

    Args:
        n: cantidad de personas. Debe ser un entero positivo.
        escenario: uno de ``parametros.ESCENARIOS``.
        replica: índice de réplica del barrido. La réplica 0 es la principal.

    Returns:
        ``Simulacion`` con ``g``, ``t``, ``y_real``, ``epsilon`` y el oráculo.

    Raises:
        ContratoError: si ``n`` no es positivo o el escenario no existe.
    """
    if not isinstance(n, (int, np.integer)) or int(n) <= 0:
        raise ContratoError("n debe ser un entero positivo")
    if escenario not in parametros.ESCENARIOS:
        raise ContratoError(
            f"escenario desconocido: {escenario!r}; "
            f"se esperaba uno de {parametros.ESCENARIOS}"
        )

    n = int(n)
    m = matrices.construir(escenario)
    rng_g, rng_e, rng_epsilon = _flujos(escenario, int(replica))

    k = len(parametros.RASGOS)
    g = rng_g.standard_normal((n, k)) @ np.linalg.cholesky(m.G).T
    e = rng_e.standard_normal((n, k)) @ np.linalg.cholesky(m.Sigma_E).T
    t = g + e
    epsilon = rng_epsilon.standard_normal((n, k))

    alpha = parametros.vector(parametros.ALPHA)
    y_real = np.sqrt(alpha) * t + np.sqrt(1.0 - alpha) * epsilon

    mu_oraculo = np.sqrt(alpha) * g
    sigma_oraculo = np.sqrt(1.0 - alpha * m.h2_latente)

    return Simulacion(
        escenario=escenario,
        g=g,
        t=t,
        y_real=y_real,
        epsilon=epsilon,
        mu_oraculo=mu_oraculo,
        sigma_oraculo=sigma_oraculo,
    )


def aplicar_test(t: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Aplica el IPIP-NEO-120 otra vez al mismo rasgo latente.

    Sirve para verificar la confiabilidad: dos aplicaciones comparten ``t``
    pero tienen errores de medición independientes.

    Args:
        t: rasgo latente, forma ``(n, 5)``.
        rng: generador de números aleatorios para el nuevo error.

    Returns:
        Nueva respuesta observada, forma ``(n, 5)``.
    """
    t = np.asarray(t, dtype=float)
    alpha = parametros.vector(parametros.ALPHA)
    epsilon = rng.standard_normal(t.shape)
    return np.sqrt(alpha) * t + np.sqrt(1.0 - alpha) * epsilon


def simular_cohorte(
    escenario: str,
    replica: int = 0,
    ruta=parametros.COHORTE,
) -> tuple[object, Simulacion]:
    """Carga la cohorte compartida y simula sus rasgos.

    La cohorte solo aporta los individuos y sus particiones; no se modifica.

    Args:
        escenario: uno de ``parametros.ESCENARIOS``.
        replica: índice de réplica del barrido.
        ruta: ruta del CSV de la cohorte.

    Returns:
        Tupla ``(spine, simulacion)``.
    """
    from anima_spine import spine as spine_mod

    sp = spine_mod.cargar(ruta)
    return sp, simular(len(sp.filas), escenario, replica)


def mascara_particion(spine: object, particion: str) -> np.ndarray:
    """Devuelve una máscara booleana de las filas de una partición.

    Args:
        spine: objeto ``anima_spine.spine.Spine`` cargado.
        particion: ``entrenamiento``, ``calibracion`` o ``prueba``.

    Returns:
        Array booleano de forma ``(n,)``.
    """
    return np.array([fila["particion"] == particion for fila in spine.filas], dtype=bool)


def flujo_permutacion(replica: int = 0) -> np.random.Generator:
    """Devuelve el flujo de permutación de una réplica.

    El flujo es el cuarto hijo de ``SeedSequence(SEMILLA_BASE + replica)``.
    Se crea una raíz nueva en cada llamada, de modo que pedir la permutación
    no altera los flujos de ``g``, ``e`` ni ``epsilon``.

    Args:
        replica: índice de réplica del barrido.

    Returns:
        Generador de números aleatorios independiente.

    Raises:
        ContratoError: si la réplica no es un entero no negativo.
    """
    if not isinstance(replica, (int, np.integer)) or int(replica) < 0:
        raise ContratoError("replica debe ser un entero no negativo")
    hijos = _raiz(int(replica)).spawn(6)
    return np.random.default_rng(hijos[3])


def _raiz(replica: int) -> np.random.SeedSequence:
    """Crea la secuencia raíz de una réplica."""
    return np.random.SeedSequence(parametros.SEMILLA_BASE + replica)


def _flujos(
    escenario: str, replica: int
) -> tuple[np.random.Generator, np.random.Generator, np.random.Generator]:
    """Crea los tres flujos independientes de una simulación.

    Orden fijo de ``spawn(6)`` sobre la raíz de la réplica:
    ``[g_base, e_base, epsilon_base, permutacion, ldsc, pgi]``.
    El escenario ``base`` usa los tres primeros; ``ldsc`` y ``pgi`` usan su
    propio hijo y lo vuelven a abrir en tres flujos. Agregar escenarios no
    cambia los números de ``base``.
    """
    hijos = _raiz(replica).spawn(6)
    if escenario == "base":
        return tuple(np.random.default_rng(hijo) for hijo in hijos[:3])
    indice = 4 if escenario == "ldsc" else 5
    return tuple(np.random.default_rng(hijo) for hijo in hijos[indice].spawn(3))
