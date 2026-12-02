"""Pruebas de la tabla de ΔR² por escenario (MODEL.md §9 y §14)."""

from __future__ import annotations

import numpy as np
import pytest

from anima_spine import predictions as P
from temperamento import deltar2, parametros

pytestmark = pytest.mark.skipif(
    not parametros.COHORTE.exists(), reason="falta la cohorte compartida"
)


@pytest.fixture(scope="module")
def resultado():
    """ΔR² de una sola réplica para probar la forma y las columnas."""
    return deltar2.calcular(replicas=1)


def test_forma_y_columnas(resultado):
    """Una fila por réplica, escenario, rasgo y línea base, más la permutada."""
    assert list(resultado.columns) == list(deltar2._COLUMNAS)
    esperadas = (
        len(parametros.ESCENARIOS) * len(parametros.RASGOS) * len(P.LINEAS_BASE)
        + len(parametros.RASGOS) * len(P.LINEAS_BASE)
    )
    assert len(resultado) == esperadas
    assert set(resultado["escenario"]) == set(parametros.ESCENARIOS) | {"permutada"}


def test_equivalencia_solo_en_el_escenario_declarado(resultado):
    """limite_superior y pasa_equivalencia solo se llenan en ldsc."""
    equivalencia = resultado["escenario"] == parametros.ESCENARIO_EQUIVALENCIA
    assert np.isfinite(resultado.loc[equivalencia, "limite_superior"]).all()
    assert resultado.loc[equivalencia, "pasa_equivalencia"].notna().all()
    resto = ~equivalencia
    assert resultado.loc[resto, "limite_superior"].isna().all()
    assert resultado.loc[resto, "pasa_equivalencia"].isna().all()


def test_la_permutada_no_tiene_senal(resultado):
    """La tabla permutada deja el ΔR² parcial cerca de cero."""
    permutada = resultado[resultado["escenario"] == "permutada"]
    assert len(permutada) == len(parametros.RASGOS) * len(P.LINEAS_BASE)
    assert (permutada["delta_r2_parcial"].abs() < 0.1).all()
