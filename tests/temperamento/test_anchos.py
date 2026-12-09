"""Pruebas del diagnóstico de anchos modelo/base (MODEL.md §13.2, P-007)."""

from __future__ import annotations

import numpy as np
import pytest

from temperamento import anchos, calibrar, parametros

pytestmark = pytest.mark.skipif(
    not calibrar.capa_disponible() or not parametros.COHORTE.exists(),
    reason="falta la capa de calibración o la cohorte compartida",
)


def test_cocientes_forma_y_determinismo():
    """El cociente tiene forma, rasgos y valores válidos, y es reproducible."""
    cocientes = anchos.cocientes_modelo_base(replicas=2)
    assert list(cocientes.columns) == list(anchos._COLUMNAS_COCIENTES)
    assert set(cocientes["replica"]) == {0, 1}
    assert set(cocientes["rasgo"]) == set(parametros.RASGOS)
    valores = cocientes["cociente"].to_numpy(dtype=float)
    assert np.all(np.isfinite(valores))
    assert np.all(valores > 0.0)

    repetida = anchos.cocientes_modelo_base(replicas=2)
    assert cocientes.equals(repetida)


def test_resumen_ordena_y_calcula_objetivo():
    """El resumen respeta el orden canónico y el objetivo de §13.2."""
    cocientes = anchos.cocientes_modelo_base(replicas=2)
    resumen = anchos.resumen_anchos(cocientes)

    assert list(resumen.columns) == list(anchos._COLUMNAS_RESUMEN)
    assert list(resumen["rasgo"]) == list(parametros.RASGOS)
    assert (resumen["n"] == 2).all()
    assert (resumen["ic_inf"] <= resumen["media"]).all()
    assert (resumen["media"] <= resumen["ic_sup"]).all()

    esperado = np.sqrt(1.0 - parametros.h2_observada("base"))
    np.testing.assert_allclose(resumen["objetivo"].to_numpy(), esperado)
