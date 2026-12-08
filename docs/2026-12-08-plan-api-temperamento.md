# Plan de la API de Temperamento para la web

| Campo | Valor |
|-------|-------|
| Fecha | 2026-12-08 |
| Tema | API de Temperamento para `anima_web` |
| Documento de trabajo | `API_TEMPERAMENTO.md` |
| `anima_spine` | 2.2 |
| Cohorte | 2.0 |
| Contrato de la capa | v5.1 congelado |
| Responsable | Tomás |
| Estado | Plan propuesto; sin código escrito |

## 1. Objetivo

Construir `temperamento/api.py` para exponer a la web la réplica 0 del escenario
`base`, reutilizando `tabla.construir_tabla` y `ConformalCalibrator`. La API no
reimplementa simulación, modelos ni calibración, no toca `anima_spine/` ni la
cohorte, y devuelve una estructura lista para JSON y cercana al formato común v2.

Decisiones ya confirmadas:

- Los percentiles se devuelven **sin redondear**. El redondeo es de presentación
  y queda a cargo de la página o del adaptador.
- Las claves de nivel se proponen como texto (`"0.5"`, `"0.6"`, ..., `"0.95"`).
  Queda pendiente confirmarlo con Audrey (P-014), porque `formato.py` todavía no
  existe.

## 2. Reconocimiento del repositorio

### 2.1 Qué se reutiliza

- `temperamento.tabla.construir_tabla(escenario="base", replica=0)`: arma las
  20.000 filas del contrato.
- `anima_spine.calibracion.ConformalCalibrator`: ajusta y predice los intervalos
  en modo modelo y en modo base.
- `anima_spine.predictions`: `NIVELES`, `NIVEL_PRINCIPAL`, `LINEAS_BASE` y
  `ContratoError`.
- `temperamento.parametros`: `RASGOS`, `NOMBRES`, `SEMILLA_BASE`, `COHORTE` y
  `h2_observada("base")`.

No se reutiliza `calibrar.ejecutar_replicas`: corre las 20 réplicas, calcula
diagnósticos y escribe archivos. La API solo necesita la réplica 0 en memoria.

### 2.2 Tiempos medidos

Medición en este equipo, desde un proceso nuevo:

| Etapa | Tiempo |
|---|---|
| `construir_tabla` | 0,04 s |
| `fit` del modelo y de la línea base | 0,11 s |
| `predict` de ambos calibradores | 0,12 s |
| Total con imports incluidos | ~0,98 s |
| Total en caliente, sin imports | ~0,26 s |

La estimación «unos segundos» de `API_TEMPERAMENTO.md` §3.5 es alta. El
docstring de `calentar` debe informar **alrededor de 1 s, import incluido**.

### 2.3 Valores confirmados

- `nivel_declarado` del escenario base: E 0,14062 · A 0,09288 · C 0,10080 ·
  N 0,10800 · O 0,12312.
- Orden por nivel declarado, de mayor a menor: **E, O, N, C, A**.
- `sigma` constante por rasgo; el ancho del intervalo depende del rasgo y del
  nivel, no de la persona.
- 500 ids de prueba, 20.000 filas de tabla, seis niveles.

### 2.4 Hallazgos que condicionan los tests

1. **API-05 no puede exigir igualdad exacta de anchos.** `ancho = hi - lo` da
   diferencias de hasta `8,9e-16` entre personas por cancelación de punto
   flotante, aunque `sigma` y `q̂` sean constantes. Hay que usar
   `np.allclose(rtol=1e-12)`.
2. **API-03 no puede depender de `outputs/`.** `.gitignore` ignora `outputs/` y
   CI corre sobre un checkout limpio. El test debe regenerar la réplica 0 y
   comparar contra `cal.predict(df)`; si el CSV existe, comparar además contra
   él.

## 3. Formato de la salida

La respuesta mantiene la forma de `API_TEMPERAMENTO.md` §3.3, con estas
precisiones:

- Claves de nivel como texto. En JSON las claves numéricas terminan siendo
  strings igual; explicitarlas evita ambigüedad y coincide con el ejemplo de
  Audrey.
- `ancho` y `ancho_base_*` incluyen los seis niveles.
- Sin redondeo en intervalos, anchos, centro, valor real ni percentiles.
- Todos los valores deben ser tipos nativos (`float`, `int`, `bool`), no
  `numpy.*`, para que `json.dumps` funcione sin conversión.

```json
{
  "dominio": "temperamento",
  "individuo_id": 2,
  "particion": "prueba",
  "cobertura_garantizada": true,
  "replica": 0,
  "semilla": 20261019,
  "niveles": [0.5, 0.6, 0.7, 0.8, 0.9, 0.95],
  "nivel_por_omision": 0.9,
  "escala": "puntaje z",
  "rasgos": [
    {
      "rasgo": "E",
      "nombre": "Extraversión",
      "centro": 0.21,
      "valor_real": 0.64,
      "intervalos": {
        "0.5": [-0.42, 0.84],
        "0.6": [-0.55, 0.97],
        "0.7": [-0.68, 1.10],
        "0.8": [-0.85, 1.27],
        "0.9": [-1.32, 1.74],
        "0.95": [-1.55, 1.97]
      },
      "ancho": {
        "0.5": 1.26,
        "0.6": 1.52,
        "0.7": 1.78,
        "0.8": 2.12,
        "0.9": 3.06,
        "0.95": 3.52
      },
      "ancho_base_intercepto": {
        "0.5": 1.30,
        "0.6": 1.56,
        "0.7": 1.82,
        "0.8": 2.18,
        "0.9": 3.30,
        "0.95": 3.80
      },
      "ancho_base_ancestria_sexo_edad": {
        "0.5": 1.31,
        "0.6": 1.57,
        "0.7": 1.83,
        "0.8": 2.19,
        "0.9": 3.31,
        "0.95": 3.81
      },
      "nivel_declarado": 0.14062,
      "orden": 1,
      "percentil_centro": 58.32,
      "percentil_valor_real": 73.91
    }
  ]
}
```

Reglas de implementación:

- `intervalos` y `ancho` salen de `cal.predict(df)` en modo modelo, sin
  recalcular.
- `ancho_base_*` sale de `cal_base.predict(df)`, filtrando por `linea_base`.
  El mapeo es `"solo intercepto"` a `ancho_base_intercepto` y
  `"ancestria sexo edad"` a `ancho_base_ancestria_sexo_edad`.
- `rasgos` se ordena por `orden` (E, O, N, C, A). El orden canónico E, A, C, N, O
  solo se usa para calcular.
- `percentil = 100 · Φ(z)` con `math.erf`, sin scipy.
- `centro` es `mu` y `valor_real` es `y_real` de las filas de prueba.

## 4. Pendientes a registrar antes de codificar

Propuestos como P-009 a P-014 en `temperamento/PENDIENTES.md`.

| Id | Tema | Severidad | Propuesta |
|---|---|---|---|
| P-009 | API-03 contra `outputs/` no es reproducible en CI | No bloqueante | El test regenera la réplica 0; el CSV se compara solo si existe |
| P-010 | API-05: igualdad exacta de anchos falla por ULP | No bloqueante | `np.allclose(rtol=1e-12)` documentado |
| P-011 | Límites 1 a 2000 y 500 ids sin constante en el repo | No bloqueante | Derivar `min`/`max` del `df` y membresía en prueba; no hardcodear |
| P-012 | Caché global mutable contra AGENTS §4.1 | No bloqueante | `_Estado` de módulo protegido por `threading.Lock`, excepción documentada |
| P-013 | Ruta de `data/` al embeber en `anima_web` | No bloqueante E1-E3; bloqueante E4 | Conservar `data/cohorte_anima.csv` junto al paquete `temperamento/` |
| P-014 | Formato común v2 sin definir (claves de nivel, ubicación de `nombre` y `escala`) | No bloqueante E1-E3; bloqueante E4-E5 | Adoptar strings y dejar `nombre` y `escala` por rasgo; el adaptador traduce si cambia |

## 5. Plan de implementación

**Documentos que mandan:** `API_TEMPERAMENTO.md` §3 y §5, `MODEL.md` §3.1, §5 y
§10, `CONTRACT.md` §6, `AGENTS.md` §4 y §5.

| Paso | Archivo | Qué se hace | Tests |
|---|---|---|---|
| 0 | — | Correr `uv run pytest -q` y anotar el resultado de partida | — |
| 1 | `temperamento/api.py` | `_Estado`, `_lock`, `calentar`, `personas`, `_preparar`, `_reiniciar`; preparación perezosa e idempotente | API-01, API-08, API-09 |
| 2 | `temperamento/api.py` | `predecir_temperamento`: validación, intervalos, anchos, líneas base, nivel declarado, orden, percentiles y conversión a tipos nativos | API-02, API-03, API-04, API-05, API-06, API-10 |
| 3 | `temperamento/api.py`, `tests/temperamento/test_api.py` | Errores de §3.4, incluido `bool` como no entero; límites derivados de la cohorte | API-07 |
| 4 | `temperamento/api.py` | Medición de `calentar` y de la consulta; docstrings con tiempos medidos | API-11 |
| 5 | `docs/ejemplo_api_temperamento.json` | Ejemplo real de una persona de prueba, con comando de regeneración documentado | Verificación manual con `json.load` |
| 6 | `anima_web/adaptadores/temperamento.py` | Adaptador E4 y prueba E5, cuando exista `formato.py` | E5 |

**Fuera de este plan:** ΔR², cobertura, CRPS, columnas oráculo, escala 24 a 120,
escenarios `ldsc` o `pgi`, rutas Flask propias, tocar `anima_spine/`, la cohorte
o los tests de contrato.

**Cómo se regenera el ejemplo:**

```bash
uv run python -c "import json; from temperamento import api; print(json.dumps(api.predecir_temperamento(api.personas()[0]), ensure_ascii=False, indent=2, allow_nan=False))" > docs/ejemplo_api_temperamento.json
```

**Riesgos:**

- Que Audrey pida claves numéricas o mueva `nombre` y `escala` (P-014).
- Que falte `data/` al embeber en `anima_web` (P-013).
- Que CI no tenga `outputs/` (P-009).

## 6. Estimación y fechas

El esfuerzo activo con asistencia de IA baja a 6 u 8 horas, pero se mantiene una
ventana amplia de pruebas y revisión.

| Tramo | Esfuerzo activo con IA | Ventana con holgura | Fecha objetivo |
|---|---|---|---|
| F0 y F1, pendientes y formato | 1 h | 9/12 | 9/12 |
| `api.py` con API-01, API-08 y API-09 | 2 h | 10/12 | 10/12 |
| `predecir` con API-02 a API-06 y API-10 | 2 a 3 h | 11/12 | 11/12 |
| Errores y rendimiento API-07 y API-11 | 1 h | 14/12 | 14/12 |
| Ejemplo E3 y documentación | 0,5 h | 15/12 | 15/12 |
| Pruebas holgadas: suite completa, reproducibilidad y revisión del diff | 1 a 2 días | 16 al 18/12 | **18/12, entrega a Audrey** |
| **Subtotal E1 a E3** | **6 a 8 h activas** | **9 al 18/12** | **18/12** |
| Adaptador y prueba E4 y E5 | 2 a 3 h | 4 al 9/1 | 9/1 |
| Integración con la página | 2 a 3 h | 11 al 16/1 | 16/1 |
| Holgura final | buffer | 18 al 23/1 | **24/1, congelado** |

Con esto, E1 a E3 queda antes del receso del 22/12 y E4 y E5 queda con una
semana de margen antes del 17/1. Si el esqueleto de Audrey aparece antes del
20/12, el adaptador se puede adelantar al 18 o 19/12.

## 7. Próximo paso

1. Dar de alta P-009 a P-014 en `temperamento/PENDIENTES.md`.
2. Correr la suite de partida.
3. Implementar el paso 1 del plan.
