"""Fixtures compartidas de los tests de Temperamento."""

from __future__ import annotations

import pytest

from anima_spine import spine
from temperamento import calibrar, parametros, tabla


@pytest.fixture(scope="session")
def cohorte():
    """Carga la cohorte compartida o saltea los tests si no está."""
    if not parametros.COHORTE.exists():
        pytest.skip("falta la cohorte compartida")
    return spine.cargar(parametros.COHORTE)


@pytest.fixture(scope="session")
def tabla_base():
    """Tabla del contrato para la réplica 0 del escenario base."""
    return tabla.construir_tabla("base", 0)


@pytest.fixture(scope="session")
def tabla_permutada():
    """Tabla permutada de la réplica 0 del escenario base."""
    return tabla.construir_tabla_permutada("base", 0)


@pytest.fixture(scope="session")
def resultado_fase2(tmp_path_factory):
    """Corrida completa de la fase 2 sobre las réplicas del paquete."""
    if not calibrar.capa_disponible():
        pytest.skip("la capa de calibración no está en anima_spine")
    directorio = tmp_path_factory.mktemp("temperamento_fase2")
    return calibrar.ejecutar_replicas(directorio=directorio)
