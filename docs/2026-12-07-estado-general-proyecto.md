# Estado general del proyecto Anima · módulo Temperamento

| Campo | Valor |
|-------|-------|
| Fecha | 2026-12-07 |
| Rama | `main` (limpia, sin cambios sin commitear) |
| `anima_spine` | 2.2 (`anima_spine/__init__.py`) |
| Cohorte | 2.0, huella `8203824aff641fb8a7e54a09d902a887407c81f70b000846b37b9f296609abb6` |
| Contrato de la capa | v5.1 congelado (12/11/2026) |
| Suite | 130 passed; contrato compartido: 20 passed |
| Estado global | Fase 1 y fase 2 implementadas y verificadas; quedan pendientes de decisión y de gestión |

## 1. Resumen

El repositorio es el módulo Temperamento del proyecto Anima. La columna
vertebral compartida (`anima_spine/`) está en 2.2 e incluye la capa de
calibración conformal (`calibracion.py`). El módulo de Temperamento implementa
el modelo generativo, la tabla del contrato, los ΔR² por escenario, la conexión
con la capa y la exportación de las cinco salidas de `MODEL.md` §10.

Las fases 1 y 2 están completas. Los tests TM-01 a TM-24 y el archivo de
contrato compartido pasan. No hay pendientes bloqueantes. Lo que falta son
decisiones del responsable sobre tres pendientes abiertos o en consulta, la
subida de versión del paquete y la puesta en marcha de la gobernanza de CI.

## 2. Componentes y versiones

| Componente | Ruta | Versión / estado |
|------------|------|------------------|
| Columna vertebral | `anima_spine/` | 2.2, con `calibracion.py` (capa conformal) |
| Coeficientes de calibración | `anima_spine/calibracion.py` | Corregida la regresión de P-001 (modo base usa `mu_base`/`sigma_base`) |
| Módulo Temperamento | `temperamento/` | Fase 1 y fase 2 completas |
| Tests del paquete | `tests/anima_spine/` | Sin modificar; contrato compartido en 20 passed |
| Tests de Temperamento | `tests/temperamento/` | TM-01 a TM-24 más regresión de P-001 |
| Código archivado | `temperamento/legacy/` | Etapa anterior, solo lectura, sin uso |
| Entregable del spine | `dist/columna_vertebral_anima_v2.2.zip` | 2.2 |
| CI | `.github/workflows/` | 4 workflows commiteados |

## 3. Qué está implementado

### Columna vertebral (`anima_spine/`)

- `spine.py`: cohorte 2.0, particiones y verificación de huella.
- `predictions.py`: contrato, `ContratoError`, recuperación y verificadores.
- `compare.py`: ΔR² total y parcial, bootstrap pareado.
- `calibracion.py`: `ConformalCalibrator`, `coverage_report`,
  `control_permutacion`.
- `power_gradiente.py`: análisis de potencia.

### Temperamento (`temperamento/`)

- `parametros.py`: α, h² latente, escenarios `base`/`ldsc`/`pgi`, `RG`, `RP`,
  `DELTA`, semilla y rutas. Sin números mágicos en el resto del módulo.
- `matrices.py`: `G` y `Sigma_E` por escenario, con chequeo de definida
  positiva y `ContratoError`.
- `simulacion.py`: genotipo, ambiente, error y oráculo; flujos `spawn`
  separados por semilla y réplica.
- `modelos.py`: modelo con genotipo y las dos líneas base.
- `tabla.py`: `construir_tabla`, `construir_tabla_permutada` y `validar_tabla`
  (invariantes de `MODEL.md` §5.3 y V10).
- `deltar2.py`: ΔR² total y parcial por escenario, bootstrap pareado,
  criterio δ y tabla permutada.
- `calibrar.py`: fase 2, orquesta la capa y escribe las salidas.
- `exportar.py`: exportación del ΔR², `LEEME.md` y wrappers de la capa.
- `legacy/`: código archivado de la etapa anterior, no importado.

### Salidas generadas (`outputs/`, ignorado por git)

`intervalos_temperamento.csv`, `predicciones_temperamento.csv`,
`barrido_temperamento.csv`, `deltar2_escenarios_temperamento.csv`,
`LEEME.md` y los cinco diagnósticos de la réplica 0 (cobertura,
cobertura por sexo, CRPS y permutación por rasgo y por nivel).

## 4. Verificación actual

| Verificación | Resultado | Fuente |
|--------------|-----------|--------|
| Suite completa | 130 passed en ~22 s | `uv run pytest -q` |
| Contrato compartido | 20 passed | `uv run pytest tests/anima_spine/test_contrato_compartido.py -q` |
| Reproducibilidad | Dos corridas de `calibrar` y `deltar2` dan hashes idénticos | `docs/2026-12-07-ci-workflows.md` |
| Cobertura de registro | Dentro de ±5 pp en los 6 niveles | `outputs/barrido_temperamento.csv` |
| Criterio de equivalencia | `ldsc` pasa en 0 de 20 réplicas, como espera `MODEL.md` §14.3 | `outputs/deltar2_escenarios_temperamento.csv` |
| Control de permutación | `cociente_medio` en [0,95; 1,05] en los 6 niveles | `outputs/diagnostico_permutacion_por_nivel_temperamento.csv` |

## 5. Resultados medidos contra lo esperado

### ΔR² (promedio de 20 réplicas, partición `prueba`)

| Escenario | Línea base | ΔR² total medido | ΔR² parcial medido | Esperado (`MODEL.md` §13.1) |
|-----------|------------|------------------|--------------------|-----------------------------|
| `base` | solo intercepto | 0,1073 | 0,1070 | por rasgo 0,09 a 0,14; dominio ≈ 0,113 |
| `base` | ancestria sexo edad | 0,1131 | 0,1121 | unas milésimas por encima |
| `ldsc` | solo intercepto | 0,0732 | 0,0729 | ≈ 0,074 |
| `pgi` | solo intercepto | 0,0263 | 0,0262 | ≈ 0,026 |
| `permutada` | solo intercepto | -0,0058 | -0,0058 | ≈ 0 |

En `base`, por rasgo: E 0,1293, A 0,0852, C 0,0996, N 0,0981, O 0,1245.
`A` queda 0,0048 por debajo del extremo inferior de la banda 0,09 a 0,14; es
un resultado no estricto y no se ajusta. La recuperación parcial contra el h²
observado está dentro de `P.TOLERANCIA_RECUPERACION` (±0,015).

### Calibración (fase 2, escenario `base`, réplica 0)

| Nivel | Cobertura medida | Nominal |
|-------|------------------|---------|
| 0,50 | 0,5021 | 0,50 |
| 0,60 | 0,6015 | 0,60 |
| 0,70 | 0,7029 | 0,70 |
| 0,80 | 0,8031 | 0,80 |
| 0,90 | 0,8999 | 0,90 |
| 0,95 | 0,9496 | 0,95 |

Cociente de anchos modelo/base a nivel 0,90 promedio de 20 réplicas
(`temperamento/PENDIENTES.md`, P-007): A 0,950, C 0,945, E 0,912, N 0,947,
O 0,941. Lo esperado es ≈ `sqrt(1 - h²_obs)`: E 0,927, A 0,952, C 0,948,
N 0,945, O 0,936. Solo E queda 1,5 pp por debajo; no se ajustó nada.

## 6. Lo que falta por completar

### 6.1 Pendientes de decisión (registrados en `temperamento/PENDIENTES.md`)

| Id | Tema | Tipo | Estado | Decide |
|----|------|------|--------|--------|
| P-002 | `P.verificar` no valida la tabla larga; el validador real es privado | contradicción documental | Abierto | Tomás / Diego |
| P-006 | Granularidad de la bandera de equivalencia: dominio o por rasgo | contradicción documental | Abierto | Tomás |
| P-007 | Cociente de anchos E queda 1,5 pp por debajo de §13.2 | limitación | En consulta | Tomás |

### 6.2 Pendientes de gestión (no registrados aún en `PENDIENTES.md`)

| Id propuesto | Tema | Evidencia | Decide |
|--------------|------|-----------|--------|
| G-01 | `anima_spine` sigue en 2.2 y `MODEL.md` §8 pide 2.3 para la fase 2 | `anima_spine/__init__.py`; la capa ya funciona por importación directa | Diego |
| G-02 | Activar branch protection en `main` con `tests`, `contrato` y `reproducibilidad` obligatorios y verificar Actions | `docs/2026-12-07-ci-workflows.md` | Tomás / grupo |
| G-03 | Decidir seguimiento en git de las salidas que `MODEL.md` §10 marca «en git»; hoy `outputs/` está en `.gitignore` y no hay `entrega/` | `.gitignore`; `MODEL.md` §10 | Tomás / grupo |
| G-04 | `LEEME.md` dice «fase 1» aun cuando lo escribe `calibrar` (fase 2) y reporta un solo comando de regeneración | `temperamento/exportar.py:78` | Tomás |
| G-05 | Minutas de noviembre quedaron desactualizadas respecto del estado actual | `docs/2026-11-09-minuta-temperamento.md` | Tomás |

## 7. Próximos pasos sugeridos

1. Cerrar P-002: elegir entre `tabla.validar_tabla`, exponer un validador
   público en el paquete o usar `calibracion._validar`.
2. Cerrar P-006: decidir si `pasa_equivalencia` es de dominio o por rasgo.
3. Confirmar si P-007 se cierra con los valores medidos o se reporta como
   limitación en el informe.
4. Coordinar con Diego la subida de versión de `anima_spine` a 2.3 (G-01).
5. Activar branch protection y verificar los workflows en la pestaña Actions
   (G-02).
6. Resolver la convención de entrega de las salidas (G-03) y corregir la
   etiqueta de fase del `LEEME.md` (G-04).

## 8. Cómo regenerar y verificar

```bash
uv sync
uv run pytest -q
uv run python examples/demo_circuito.py
uv run python -m temperamento.deltar2
uv run python -m temperamento.calibrar
```

Las salidas se escriben en `outputs/`. El comando de reproducción byte a byte
está documentado en `docs/2026-12-07-ci-workflows.md` y automatizado en
`.github/workflows/reproducibilidad.yml`.
