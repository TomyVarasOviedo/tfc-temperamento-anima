# PENDIENTES · paquete compartido

Última revisión: 2026-12-02 · Tarea: conexión de Temperamento con la capa de calibración

## Resumen

| Id | Título | Tipo | Severidad | Estado | Decide |
| --- | --- | --- | --- | --- | --- |
| P-001 | Modo base de `predict` usa `mu`/`sigma` en vez de `mu_base`/`sigma_base` | error de implementación ajeno | No bloqueante para el modelo; bloqueante para los diagnósticos de ancho y RF6 | Resuelto | Tomás |

## P-001 · Modo base de `predict` usa `mu`/`sigma` en vez de `mu_base`/`sigma_base`

- **Tipo:** error de implementación ajeno (contradice `CONTRACT.md` §6.1 y §7.3)
- **Severidad:** no bloqueante para los intervalos del modelo (el modo modelo es correcto); bloqueante para los diagnósticos de ancho de la réplica 0 y para el control de permutación (RF6) de Temperamento.
- **Estado:** resuelto
- **Detectado:** 2026-12-02, fase F4, por el agente
- **Dónde:** `anima_spine/calibracion.py:347-355`; `CONTRACT.md` §6.1, §6.3 y §7.3.
- **Qué pasa:** en modo base, `ConformalCalibrator.predict` calcula `lo` y `hi` con `datos["mu"]` y `datos["sigma"]`; debe usar `mu_base` y `sigma_base` de la línea base calibrada. Evidencia con la tabla de Temperamento, réplica 0, individuo 2, rasgo `E`, nivel 0.90, línea `"solo intercepto"`: `iv` devuelve `lo = -1.1815`, `hi = 1.7280`; con `mu_base`/`sigma_base` corresponde `lo = -1.5866`, `hi = 1.5888`. Los tests sintéticos de la capa no lo detectan porque la fixture usa `mu_base = mu` y `sigma_base = sigma`.
- **Por qué importa:** `coverage_report` calcula `ancho_solo_intercepto` y `ancho_ancestria_sexo_edad` con esos intervalos, y `control_permutacion` calcula `ancho_base` con ellos. El cociente de permutación termina comparando el modelo permutado contra sí mismo, no contra la línea base. En Temperamento, el cociente de anchos modelo/base promediado en 20 réplicas da 0.98 a 1.006, en lugar del factor `sqrt(1 - h²_obs)` ≈ 0.927 a 0.952 que espera `MODEL.md` §13.2.
- **Opciones:** A) corregir `predict` para usar `mu_base`/`sigma_base` cuando `modo_ == "base"`, y agregar un test de la capa con `mu_base != mu` y `sigma_base != sigma`. B) dejar la capa como está y documentar que los anchos de línea base de Temperamento no son válidos.
- **Decide:** Tomás (dueño de la capa).
- **Mientras tanto:** no aplica.
- **Resolución:** 2026-12-02. Tomás autorizó corregir la capa. `fit` guarda `_columnas` y `predict` calcula `lo` y `hi` con esas columnas: el modo base usa `mu_base`/`sigma_base` y el modo modelo sigue con `mu`/`sigma`. Regresión: `test_regresion_P001_modo_base_usa_mu_base` en `tests/temperamento/test_calibrar.py`. Suite: 121 passed. Los exportados de Temperamento (`intervalos`, `predicciones`, `barrido` y ΔR²) quedaron idénticos byte a byte antes y después; solo cambiaron `diagnostico_cobertura` y `diagnostico_permutacion`. Queda coordinación externa: Diego y Audrey deben regenerar sus diagnósticos de réplica 0.
