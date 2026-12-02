"""Pruebas de las matrices de covarianza (TM-01 y TM-02)."""

from __future__ import annotations

import numpy as np
import pytest

from anima_spine.predictions import ContratoError
from temperamento import matrices, parametros

AUTOVALORES_G_BASE = np.array([0.0695, 0.0801, 0.1104, 0.1690, 0.2211])
AUTOVALORES_E_BASE = np.array([0.4951, 0.5619, 0.6952, 0.9028, 1.6950])


@pytest.mark.parametrize("escenario", parametros.ESCENARIOS)
def test_TM01_matrices_simetricas_y_definidas_positivas(escenario):
    """TM-01: G y Sigma_E son simétricas y definidas positivas en los 3 escenarios."""
    m = matrices.construir(escenario)
    assert m.G.shape == (5, 5)
    assert m.Sigma_E.shape == (5, 5)
    np.testing.assert_allclose(m.G, m.G.T)
    np.testing.assert_allclose(m.Sigma_E, m.Sigma_E.T)
    assert np.all(np.linalg.eigvalsh(m.G) > 0.0)
    assert np.all(np.linalg.eigvalsh(m.Sigma_E) > 0.0)


def test_TM01_autovalores_de_control_en_base():
    """TM-01: los autovalores de base coinciden con MODEL.md, tolerancia 1e-3."""
    m = matrices.construir("base")
    np.testing.assert_allclose(np.linalg.eigvalsh(m.G), AUTOVALORES_G_BASE, atol=1e-3)
    np.testing.assert_allclose(
        np.linalg.eigvalsh(m.Sigma_E), AUTOVALORES_E_BASE, atol=1e-3
    )


def test_TM01_correlacion_latente_de_control():
    """TM-01: la corrección de atenuación de RP coincide con la matriz de control."""
    m = matrices.construir("base")
    esperada = np.array(
        [
            [1.000, 0.171, 0.179, -0.268, 0.330],
            [0.171, 1.000, 0.330, -0.273, 0.168],
            [0.179, 0.330, 1.000, -0.322, 0.094],
            [-0.268, -0.273, -0.322, 1.000, -0.094],
            [0.330, 0.168, 0.094, -0.094, 1.000],
        ]
    )
    np.testing.assert_allclose(m.correlacion_latente, esperada, atol=1e-3)


def test_TM02_sigma_e_no_definida_positiva_lanza_error():
    """TM-02: si Sigma_E deja de ser definida positiva, no se corrige en silencio."""
    rg = parametros.RG.copy()
    rg[0, 1] = rg[1, 0] = 0.18
    with pytest.raises(ContratoError, match="Sigma_E"):
        matrices.construir("base", h2_latente=np.full(5, 0.9), rg=rg)


def test_TM02_g_no_definida_positiva_lanza_error():
    """TM-02: una G no definida positiva también lanza error."""
    rg = parametros.RG.copy()
    rg[0, 1] = rg[1, 0] = 3.0
    with pytest.raises(ContratoError, match="G"):
        matrices.construir("base", rg=rg)


def test_escenario_desconocido_lanza_error():
    """Un escenario fuera de parametros.ESCENARIOS no se acepta."""
    with pytest.raises(ContratoError, match="escenario desconocido"):
        matrices.construir("otro")
