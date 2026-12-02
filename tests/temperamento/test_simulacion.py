"""Pruebas de la simulación y de sus identidades (TM-03 a TM-07, TM-17, TM-19)."""

from __future__ import annotations

import hashlib

import numpy as np
import pytest

from temperamento import parametros, simulacion

N_GRANDE = 200_000


def _hash_cohorte() -> str:
    return hashlib.sha256(parametros.COHORTE.read_bytes()).hexdigest()


@pytest.mark.skipif(
    not parametros.COHORTE.exists(), reason="falta la cohorte compartida"
)
def test_TM17_la_cohorte_no_se_modifica():
    """TM-17: leer la cohorte y simular no cambia su huella SHA-256."""
    antes = _hash_cohorte()
    simulacion.simular_cohorte("base", replica=0)
    assert _hash_cohorte() == antes


@pytest.mark.skipif(
    not parametros.COHORTE.exists(), reason="falta la cohorte compartida"
)
def test_la_simulacion_de_la_cohorte_respeta_las_particiones():
    """La cohorte real se lee sin tocarla y conserva 1000/500/500."""
    sp, sim = simulacion.simular_cohorte("base", replica=0)
    assert len(sp.filas) == 2000
    assert sim.g.shape == (2000, 5)
    for particion, esperado in (
        ("entrenamiento", 1000),
        ("calibracion", 500),
        ("prueba", 500),
    ):
        assert int(simulacion.mascara_particion(sp, particion).sum()) == esperado


@pytest.mark.parametrize("escenario", parametros.ESCENARIOS)
def test_TM03_varianza_observada_es_uno(escenario):
    """TM-03: Var(y_real_k) = 1 ± 0,01."""
    sim = simulacion.simular(N_GRANDE, escenario)
    np.testing.assert_allclose(
        sim.y_real.var(axis=0, ddof=1), np.ones(5), atol=0.01
    )


def test_TM04_correlaciones_fenotipica_y_genetica():
    """TM-04: Corr(y_i, y_j) = RP ± 0,01 y Corr(g_i, g_j) = RG ± 0,02."""
    sim = simulacion.simular(N_GRANDE, "base")
    np.testing.assert_allclose(np.corrcoef(sim.y_real.T), parametros.RP, atol=0.01)
    np.testing.assert_allclose(np.corrcoef(sim.g.T), parametros.RG, atol=0.02)


@pytest.mark.parametrize("escenario", parametros.ESCENARIOS)
def test_TM05_heredabilidad_observada(escenario):
    """TM-05: Corr(g_k, y_real_k)² = alpha_k · h_k ± 0,005."""
    sim = simulacion.simular(N_GRANDE, escenario)
    observada = np.array(
        [
            np.corrcoef(sim.g[:, k], sim.y_real[:, k])[0, 1] ** 2
            for k in range(5)
        ]
    )
    np.testing.assert_allclose(observada, parametros.h2_observada(escenario), atol=0.005)


def test_TM06_confiabilidad_empirica():
    """TM-06: dos aplicaciones del test con el mismo t correlacionan alpha."""
    sim = simulacion.simular(N_GRANDE, "base", replica=0)
    y2 = simulacion.aplicar_test(sim.t, np.random.default_rng(123))
    confiabilidad = np.array(
        [np.corrcoef(sim.y_real[:, k], y2[:, k])[0, 1] for k in range(5)]
    )
    np.testing.assert_allclose(
        confiabilidad, parametros.vector(parametros.ALPHA), atol=0.01
    )


@pytest.mark.parametrize("escenario", parametros.ESCENARIOS)
def test_TM07_oraculo(escenario):
    """TM-07: la media del error oráculo es 0 y su desvío es sigma_oraculo."""
    sim = simulacion.simular(N_GRANDE, escenario)
    error = sim.y_real - sim.mu_oraculo
    np.testing.assert_allclose(error.mean(axis=0), np.zeros(5), atol=0.01)
    np.testing.assert_allclose(error.std(axis=0, ddof=1), sim.sigma_oraculo, atol=0.005)


def test_TM19_agregar_escenarios_no_cambia_base():
    """TM-19: los flujos de spawn separados dejan intacto el escenario base."""
    a = simulacion.simular(1000, "base", replica=3)
    simulacion.simular(1000, "ldsc", replica=3)
    simulacion.simular(1000, "pgi", replica=3)
    b = simulacion.simular(1000, "base", replica=3)
    np.testing.assert_array_equal(a.g, b.g)
    np.testing.assert_array_equal(a.y_real, b.y_real)
