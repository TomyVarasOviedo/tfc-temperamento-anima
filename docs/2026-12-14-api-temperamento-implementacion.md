# Minuta: implementación de la API de Temperamento

| Campo | Valor |
|-------|-------|
| Fecha | 2026-12-14 |
| Tema | api-temperamento-implementacion |
| Lenguajes | Python, Markdown |
| Frameworks/Libs | numpy, pandas, scipy (vía anima_spine), pytest |
| Herramientas | OpenCode, uv |
| Versiones clave | Python 3.11, anima_spine 2.2, contrato v5.1, cohorte 2.0 |
| Estado final | éxito en E1 a E3; E4 y E5 bloqueados |

## Contexto
Se implementó `temperamento/api.py` para la web, después de alinear el formato con la respuesta de Audrey del 11/12. La API expone la réplica 0 del escenario `base` sin reimplementar el modelo y devuelve una salida cercana al formato común v2.

## Decisiones
- Reutilizar `tabla.construir_tabla` y `ConformalCalibrator`: no se duplica simulación, modelos ni calibración.
- Salida casi pasamanos al formato v2: claves de nivel con `format(nivel, "g")`, `nombre` por rasgo, `escala` a nivel persona y percentiles en el rasgo.
- Ids derivados de la tabla: mínimo, máximo y membresía en prueba. `bool` se rechaza con `TypeError`; `np.integer` se acepta.
- Estado perezoso con `threading.Lock` e idempotencia; `_reiniciar` privada solo para pruebas.
- API-03 compara contra `predict` y un CSV regenerado en `tmp_path`, no contra `outputs/`.
- API-05 usa `np.allclose(rtol=1e-12)` porque la resta `hi - lo` varía en el orden de `1e-15`.

## Complicaciones y soluciones
- **Problema**: `outputs/intervalos_temperamento.csv` está viejo y usa rasgos `extraversion`, `apertura`, `neuroticismo`.
  **Solución**: el test regenera el CSV de la réplica 0 en `tmp_path` con las funciones del paquete.
- **Problema**: la igualdad exacta de anchos falla por cancelación de punto flotante.
  **Solución**: comparación con `rtol=1e-12`, sin tocar valores del modelo.
- **Problema**: `zip(..., strict=True)` sobre listas de distinto largo rompía API-04.
  **Solución**: se quitó `strict` en ese `zip`.
- **Problema**: AGENTS prohíbe estado global mutable y la API necesita caché.
  **Solución**: excepción documentada en P-012, estado protegido por lock.

## Cambios realizados
- `temperamento/api.py`: `calentar`, `personas`, `predecir_temperamento`, estado y validaciones.
- `tests/temperamento/test_api.py`: pruebas API-01 a API-11.
- `docs/ejemplo_api_temperamento.json`: ejemplo real de la persona 2.
- `temperamento/PENDIENTES.md`: alta de P-009 a P-014; P-009 a P-012 resueltos y P-013/P-014 resueltos por Audrey.

## Pendientes
- E4 y E5: adaptador `anima_web/adaptadores/temperamento.py` y su prueba contra `formato.py`.
- Bloqueados hasta que existan `formato.py`, `config.toml` y la convención de «módulo no disponible».
- Integración con la página y ajustes de presentación.

## Notas tecnicas
- Suite completa: `144 passed in 28.89s`.
- `calentar` frío: ≈0,40 s sin imports, ≈1,9 s con imports; consulta media: ≈0,13 ms.
- Regenerar el ejemplo:
  `uv run python -c "import json; from temperamento import api; print(json.dumps(api.predecir_temperamento(api.personas()[0]), ensure_ascii=False, indent=2, allow_nan=False))" > docs/ejemplo_api_temperamento.json`
- Dos corridas del comando anterior dan archivos idénticos byte a byte.
- No se modificaron `anima_spine/`, la cohorte, los tests de contrato ni la versión del paquete.
