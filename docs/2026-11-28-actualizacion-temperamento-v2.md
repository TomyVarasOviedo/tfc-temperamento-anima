# Minuta: actualización de Temperamento a MODEL.md v2

| Campo | Valor |
|-------|-------|
| Fecha | 2026-11-28 |
| Tema | actualizacion-temperamento-v2 |
| Lenguajes | Python 3.11 |
| Frameworks/Libs | numpy, pandas, pytest |
| Herramientas | uv, pytest |
| Versiones clave | anima_spine 2.2, MODEL.md v2 (12/11/2026), cohorte 2.0 |
| Estado final | exito |

## Contexto
Se actualizó `temperamento/` desde la semántica v1 de `MODEL.md` a la v2: escenarios en lugar de niveles, sin `nulo`, con tabla del contrato y columnas oráculo. No se creó `calibrar.py` y no se escribieron tests funcionales, por pedido del responsable.

## Decisiones
- `nivel` queda reservado para cobertura; los escenarios de señal son `base`, `ldsc` y `pgi`.
- El control nulo pasa a ser la tabla permutada de §6.4, no un escenario con h² = 0.
- Semilla de réplica `20261019 + r`, tomada de `anima_spine.spine.SEMILLA`.
- Orden fijo de `spawn`: `[g_base, e_base, epsilon_base, permutacion, ldsc, pgi]`; `base` usa 0–2 y cada escenario extra abre su propio hijo.
- Errores de contrato con `ContratoError` en lugar de `ValueError`.
- La tabla se valida localmente con `tabla.validar_tabla`; no se depende de la capa de calibración.
- Fase 2 desacoplada: no se crea `calibrar.py` hasta que la capa esté en `main`.

## Complicaciones y soluciones
- **Problema**: `P.verificar` valida predicciones exportadas y exige `lo`/`hi`, no la tabla larga.
  **Solución**: se implementó `tabla.validar_tabla` con las invariantes de §5.3 y V10.
- **Problema**: `compare.py` da ΔR² parcial puntual pero no bootstrap por rasgo.
  **Solución**: `deltar2.py` hace el remuestreo y llama a `compare.delta_r2` en cada réplica.
- **Problema**: los tests existentes usan la API v1 (`NIVELES`, `nulo`, `sim.y`).
  **Solución**: no se tocaron, según el alcance pedido; quedan para una tarea de tests.
- **Problema**: la capa de calibración está en otra rama y la versión del paquete sigue en 2.2.
  **Solución**: se documentó en `PENDIENTES.md` y no se importó la capa.

## Cambios realizados
- `temperamento/parametros.py`: `ESCENARIOS`, `DOMINIO`, `DELTA`, `ESCENARIO_EQUIVALENCIA`, constantes de bootstrap y semilla del paquete; eliminados `nulo`, `INDICE_NIVEL` y `SEMILLA_TEMPERAMENTO`.
- `temperamento/matrices.py`: `nivel` → `escenario`, `MatricesEscenario` y `ContratoError`; mismos valores numéricos.
- `temperamento/simulacion.py`: semillas v2, `spawn` fijo, sin `nulo`, `mu_oraculo`, `sigma_oraculo` y `flujo_permutacion`.
- `temperamento/modelos.py`: `ContratoError` y referencias a §6; fórmulas intactas.
- `temperamento/tabla.py`: `construir_tabla`, `construir_tabla_permutada` y `validar_tabla`.
- `temperamento/deltar2.py`: ΔR² total y parcial por escenario, bootstrap y criterio δ en `ldsc`, más tabla permutada.
- `temperamento/exportar.py`: `deltar2_escenarios_temperamento.csv`, `LEEME.md` y wrappers de fase 2.
- `temperamento/PENDIENTES.md`: P-001 a P-005.

## Pendientes
- Incorporar `calibrar.py` desde la otra rama cuando la capa esté validada.
- Actualizar `tests/temperamento/` a los ids TM-01…TM-24 y a la API v2.
- Validación funcional de `tabla.py`, `deltar2.py` y `exportar.py`.
- Resolver P-001 a P-003 y P-005 de `temperamento/PENDIENTES.md`.

## Notas tecnicas
- Verificación ejecutada: `python -m compileall -q temperamento` e importación de los siete módulos, ambos OK.
- Tabla esperada: 20.000 filas, 14 columnas, una por individuo × rasgo × línea base.
- `individuo_id` y `sexo` se castean a entero; `sexo` usa 0 = mujer y 1 = hombre de la cohorte.
- `mu_oraculo = sqrt(alpha) * g`; `sigma_oraculo = sqrt(1 - alpha * h2_latente)`.
- No se modificaron `anima_spine/`, la cohorte, los tests de contrato ni `legacy/`.
