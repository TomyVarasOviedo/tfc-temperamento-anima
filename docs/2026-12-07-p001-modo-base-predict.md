# Minuta: P-001, modo base de `predict` en la capa de calibración

| Campo | Valor |
|-------|-------|
| Fecha | 2026-12-07 |
| Tema | cierre de P-001, modo base de `predict` |
| Lenguajes | Python 3.11 |
| Frameworks/Libs | numpy, pandas, scipy, pytest |
| Herramientas | pytest, git |
| Versiones clave | anima_spine 2.2, contrato v5.1, cohorte 2.0 |
| Estado final | resuelto, con coordinación externa cerrada |

## Contexto

Durante la verificación de la fase 2 de Temperamento se detectó que el modo base de `ConformalCalibrator.predict` usaba las columnas `mu` y `sigma` en lugar de `mu_base` y `sigma_base`. Afectaba solo a los diagnósticos que usan el calibrador de líneas base (`coverage_report` y `control_permutacion`), no a los intervalos del modelo ni a los exportados del contrato.

## Problema

En `anima_spine/calibracion.py`, `predict` calculaba `lo` y `hi` siempre con `mu` y `sigma`. En modo base debía usar `mu_base` y `sigma_base` de la línea base calibrada, como indican `CONTRACT.md` §6.1 y §7.3.

Evidencia con la tabla de Temperamento, réplica 0, individuo 2, rasgo `E`, nivel 0.90, línea `"solo intercepto"`:

- `iv` devolvía `lo = -1.1815`, `hi = 1.7280`.
- Con `mu_base` y `sigma_base` correspondía `lo = -1.5866`, `hi = 1.5888`.

Los tests sintéticos de la capa no detectaban el error porque la fixture usaba `mu_base = mu` y `sigma_base = sigma`.

## Impacto

- `coverage_report` calculaba `ancho_solo_intercepto` y `ancho_ancestria_sexo_edad` con los intervalos equivocados.
- `control_permutacion` calculaba `ancho_base` con ellos, de modo que el cociente de permutación comparaba el modelo permutado contra sí mismo y no contra la línea base.
- En Temperamento, el cociente de anchos modelo/base promediado en 20 réplicas daba 0.98 a 1.006, en lugar del factor `sqrt(1 - h²_obs)` ≈ 0.927 a 0.952 que espera `MODEL.md` §13.2.
- Los archivos `intervalos_*`, `predicciones_*`, `barrido_*` y ΔR² usan el modo modelo y no estaban afectados.

## Resolución

Tomás autorizó corregir la capa. La corrección quedó así:

- `fit` guarda en `_columnas` las columnas con las que se ajustó (`anima_spine/calibracion.py:307`).
- `predict` calcula `lo` y `hi` con `_columnas` (`anima_spine/calibracion.py:355-357`).
- El modo base usa `mu_base` y `sigma_base`; el modo modelo sigue usando `mu` y `sigma`.
- Se agregó la regresión `test_regresion_P001_modo_base_usa_mu_base` en `tests/temperamento/test_calibrar.py`, con la tabla real y `mu_base != mu`, `sigma_base != sigma`.

La regresión se puso en `tests/temperamento/` para no modificar los tests del paquete, que son de Diego.

## Verificación

- Suite al momento de la corrección: 121 passed. Contrato compartido: 20 passed.
- Nota: la suite actual de Temperamento da 130 passed por optimizaciones posteriores ajenas a P-001.
- En Temperamento, `intervalos`, `predicciones`, `barrido` y ΔR² quedaron idénticos byte a byte antes y después de la corrección. Solo cambiaron `diagnostico_cobertura_*` y `diagnostico_permutacion_*`.
- Dos corridas de `python -m temperamento.calibrar` y `python -m temperamento.deltar2` dan archivos idénticos byte a byte.
- Cociente de anchos modelo/base en 20 réplicas después de la corrección: A 0.950, C 0.945, E 0.912, N 0.947, O 0.941. El valor esperado es ≈ 0.927 a 0.952; E queda 1.5 pp por debajo. No se ajustó ningún parámetro ni tolerancia; queda registrado en `temperamento/PENDIENTES.md`, P-007.

## Coordinación externa

El bug también afectaba a Rostro y Voz. Se compartieron el detalle y el parche:

- `docs/2026-12-02-mensaje-audrey-diego-capa-calibracion.md`
- `docs/2026-12-02-p001-calibration.patch`

Se pidió a Audrey y Diego actualizar la capa, correr la réplica 0, comparar sus exportados byte a byte y revisar `coverage_report` y `control_permutacion`.

Confirmaciones recibidas:

- Diego (Voz) confirmó que la corrección no presentaba problemas para su módulo.
- Audrey (Rostro) manifestó que no había problemas con la implementación, consultó por `coverage_report` y no reportó errores posteriores.
- Al 2026-12-07 no quedan observaciones abiertas de ninguno de los dos módulos. La coordinación externa de P-001 se considera cerrada.

## Archivos y estado

- `anima_spine/calibracion.py`: `_columnas` en `fit`; uso de `_columnas` en `predict`.
- `tests/temperamento/test_calibrar.py`: regresión de P-001.
- `docs/2026-12-02-mensaje-audrey-diego-capa-calibracion.md`: mensaje enviado a Audrey y Diego.
- `docs/2026-12-02-p001-calibration.patch`: parche de la capa.
- `PENDIENTES.md` de la raíz: se elimina porque P-001 era su único pendiente y queda cerrado. Ante un nuevo problema transversal, se vuelve a crear según `AGENTS.md` §7.

## Pendientes

Ninguno para P-001.
