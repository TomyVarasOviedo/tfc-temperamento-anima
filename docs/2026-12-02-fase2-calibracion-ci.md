# Minuta: fase 2, corrección P-001 y propuestas de CI

| Campo | Valor |
|-------|-------|
| Fecha | 2026-12-02 |
| Tema | fase2-calibracion-ci |
| Lenguajes | Python 3.11 |
| Frameworks/Libs | numpy, pandas, scipy, pytest |
| Herramientas | uv, pytest, git, GitHub Actions (propuesto) |
| Versiones clave | anima_spine 2.2, MODEL.md v2, cohorte 2.0, numpy 2.4.6/2.5.4 |
| Estado final | exito; GitHub Actions queda como propuesta |

## Contexto
Se completó la fase 2 de Temperamento con `calibrar.py`, tests TM-01…TM-24 y salidas del contrato. En la verificación se detectó y corrigió un bug en el modo base de `anima_spine/calibracion.py` (P-001), se regeneraron los diagnósticos y se preparó el mensaje para Audrey y Diego. Las propuestas de GitHub Actions quedaron documentadas, sin decidir alcance.

## Decisiones
- Implementar `temperamento/calibrar.py` y usar la capa con `try/except ImportError`; la versión del paquete no se toca.
- Mantener un bootstrap pareado de dominio en `deltar2.py`: remuestrea personas, calcula los cinco rasgos y promedia antes del percentil 95.
- Corregir P-001 con autorización explícita de Tomás: `fit` guarda `_columnas` y `predict` calcula `lo`/`hi` con esas columnas.
- Poner la regresión de P-001 en `tests/temperamento/` para no modificar los tests del paquete, que son de Diego.
- Marcar P-001 resuelto y P-007 en consulta; P-006 sigue abierto.
- No fijar parámetros ni tolerancias para que los resultados coincidan con `MODEL.md` §13.2.
- GitHub Actions: proponer P0 (CI, contrato, reproducibilidad, gobernanza), P1 (ruff, Dependabot) y P2 (cobertura, CodeQL, cohorte reproducible); no implementar hasta decidir alcance y handles.

## Complicaciones y soluciones
- **Problema**: `predict` en modo base usaba `mu`/`sigma` en vez de `mu_base`/`sigma_base` (`calibracion.py:347-355`).
  **Solución**: `fit` guarda `_columnas`; `predict` usa `datos[mu]` y `datos[sigma]` en ambas ramas. El modo modelo queda idéntico.
- **Problema**: los tests sintéticos de la capa no detectaban el bug porque usan `mu_base = mu` y `sigma_base = sigma`.
  **Solución**: regresión `test_regresion_P001_modo_base_usa_mu_base` con la tabla real.
- **Problema**: el bug también afecta a Rostro y Voz, no solo a Temperamento; no hay código fuente de esos módulos en el repo.
  **Solución**: se estimó el impacto con sus `predicciones_*.csv` y se preparó coordinación para que regeneren la réplica 0.
- **Problema**: el contrato compartido se saltea dominios si faltan sus CSV.
  **Solución**: un futuro job de CI debe generar salidas antes de correr el contrato.
- **Problema**: el cociente de anchos de E queda 1.5 pp por debajo de `sqrt(1 - h²_obs)`.
  **Solución**: no se ajusta; P-007 queda en consulta con los valores medidos.
- **Problema**: `uv.lock` resuelve numpy 2.4.6/2.5.4 y la cohorte se generó con 2.5.3; el test de regeneración puede saltearse.
  **Solución**: se documenta; un job P2 opcional puede fijar numpy 2.5.3.
- **Problema**: los filtros `paths` en checks obligatorios pueden dejar PRs esperando un estado que nunca se dispara.
  **Solución**: los workflows obligatorios deben correr en todos los PRs.

## Cambios realizados
- `anima_spine/calibracion.py`: `_columnas` en `fit`; fórmula unificada de `lo`/`hi` en `predict`.
- `tests/temperamento/test_calibrar.py`: regresión de P-001.
- `temperamento/calibrar.py`: orquestación de fase 2, diagnósticos y exportación.
- `temperamento/deltar2.py`: bootstrap pareado de dominio y límites por rasgo.
- `tests/temperamento/`: `conftest.py` y tests TM-01…TM-24 reescritos a la API v2.
- `PENDIENTES.md`: P-001 resuelto con evidencia y coordinación externa.
- `temperamento/PENDIENTES.md`: P-001, P-003, P-004 y P-005 resueltos; P-006 abierto; P-007 en consulta.
- `docs/2026-12-02-mensaje-audrey-diego-capa-calibracion.md`: mensaje listo para enviar.
- `docs/2026-12-02-p001-calibration.patch`: parche de la capa para compartir.
- `outputs/` (ignorado): regenerado; solo cambiaron diagnósticos de cobertura y permutación.

## Pendientes
- Que Audrey y Diego regeneren sus diagnósticos de réplica 0 y confirmen que sus exportados no cambiaron.
- Confirmar con Tomás si P-007 se cierra con los nuevos valores.
- Resolver P-002 (validador público de la tabla larga) y P-006 (granularidad de equivalencia).
- Decidir alcance de GitHub Actions, matriz de Python, rigurosidad de ruff y handles para `CODEOWNERS`.
- Implementar los workflows acordados y activar branch protection.

## Notas tecnicas
- Verificación: `uv run pytest -q` → 121 passed; contrato compartido → 20 passed.
- Dos corridas de `python -m temperamento.calibrar` y `python -m temperamento.deltar2` dan archivos idénticos byte a byte.
- Antes/después del fix, `intervalos`, `predicciones`, `barrido` y ΔR² de Temperamento quedaron idénticos; solo cambiaron `diagnostico_cobertura_*` y `diagnostico_permutacion_*`.
- Cociente de anchos modelo/base en 20 réplicas: A 0.950, C 0.945, E 0.912, N 0.947, O 0.941; esperado ≈ 0.927–0.952.
- Impacto estimado del fix: ancho base +3.5 % en Rostro y +27 % en Voz; el intervalo base pasa a centrarse en `mu_base`.
- Propuesta de CI:
  - P0 `ci.yml`: matrix Python 3.11/3.13, `uv sync --locked`, caché de `uv`, `pytest -q`.
  - P0 `contrato.yml`: `demo_circuito.py` + `calibrar` + `deltar2`, verificar CSV de los tres dominios, correr contrato y subir `outputs/` como artifact.
  - P0 `reproducibilidad.yml`: dos corridas de `calibrar`/`deltar2` y `sha256sum -c`.
  - P0 gobernanza: `CODEOWNERS`, plantilla de PR y branch protection con checks obligatorios.
  - P1 `calidad.yml`: ruff informativo y luego bloqueante; Dependabot para actions.
  - P2: cobertura sin umbral, CodeQL/`pip-audit` y job de cohorte con numpy 2.5.3.
- No se modificaron la cohorte, `CONTRACT.md`, los tests de contrato ni los archivos de solo lectura.
