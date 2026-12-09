"""Pruebas de la tabla de ΔR² por escenario (MODEL.md §9 y §14)."""

from __future__ import annotations

import numpy as np
import pytest

from anima_spine import compare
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
    """limite_superior y las columnas de dominio solo se llenan en ldsc."""
    equivalencia = resultado["escenario"] == parametros.ESCENARIO_EQUIVALENCIA
    assert np.isfinite(resultado.loc[equivalencia, "limite_superior"]).all()
    assert np.isfinite(resultado.loc[equivalencia, "limite_superior_dominio"]).all()
    assert resultado.loc[equivalencia, "pasa_equivalencia_dominio"].notna().all()
    resto = ~equivalencia
    assert resultado.loc[resto, "limite_superior"].isna().all()
    assert resultado.loc[resto, "limite_superior_dominio"].isna().all()
    assert resultado.loc[resto, "pasa_equivalencia_dominio"].isna().all()


def test_equivalencia_dominio_constante_por_replica_y_linea(resultado):
    """La decisión de dominio es la misma en las cinco filas de su grupo."""
    equivalencia = resultado[resultado["escenario"] == parametros.ESCENARIO_EQUIVALENCIA]
    for _, grupo in equivalencia.groupby(["replica", "linea_base"]):
        assert len(grupo) == len(parametros.RASGOS)
        assert grupo["limite_superior_dominio"].nunique() == 1
        assert grupo["pasa_equivalencia_dominio"].nunique() == 1
        limite = float(grupo["limite_superior_dominio"].iloc[0])
        esperado = limite < parametros.DELTA
        assert bool(grupo["pasa_equivalencia_dominio"].iloc[0]) == esperado


def test_la_permutada_no_tiene_senal(resultado):
    """La tabla permutada deja el ΔR² parcial cerca de cero."""
    permutada = resultado[resultado["escenario"] == "permutada"]
    assert len(permutada) == len(parametros.RASGOS) * len(P.LINEAS_BASE)
    assert (permutada["delta_r2_parcial"].abs() < 0.1).all()


def test_delta_r2_boot_coincide_con_compare():
    """La versión vectorizada del bootstrap reproduce compare.delta_r2."""
    rng = np.random.default_rng(0)
    for _ in range(5):
        n, b = 60, 9
        y = rng.standard_normal(n)
        mu = 0.3 * y + rng.standard_normal(n) * 0.1
        mu_base = rng.standard_normal(n) * 0.5
        indices = rng.integers(0, n, size=(b, n))
        total, parcial = deltar2._delta_r2_boot(y, mu, mu_base, indices)
        esperado = np.array(
            [compare.delta_r2(y[i], mu[i], mu_base[i]) for i in indices]
        )
        np.testing.assert_allclose(total, esperado[:, 0], rtol=1e-12, atol=1e-12)
        np.testing.assert_allclose(parcial, esperado[:, 1], rtol=1e-12, atol=1e-12)


def test_delta_r2_boot_falla_si_la_base_explica_todo():
    """La versión vectorizada falla fuerte si el R² base llega a 1."""
    y = np.array([1.0, 2.0, 3.0, 4.0])
    indices = np.arange(4).reshape(1, 4)
    with pytest.raises(AssertionError, match="no está definido"):
        deltar2._delta_r2_boot(y, y, y, indices)
