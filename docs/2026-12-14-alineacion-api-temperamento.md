# Minuta: Alineación de la API de Temperamento con la respuesta de Audrey

| Campo | Valor |
|-------|-------|
| Fecha | 2026-12-14 |
| Tema | alineacion-api-temperamento |
| Lenguajes | Markdown |
| Frameworks/Libs | ninguna |
| Herramientas | OpenCode |
| Versiones clave | anima_spine 2.2, contrato v5.1 |
| Estado final | éxito |

## Contexto
Se revisó `docs/API_TEMPERAMENTO.md` contra `Respuesta_a_Tomi_formato_API.md` (Audrey, 11/12). El formato de salida era compatible, pero el doc seguía tratando como abiertas preguntas ya respondidas y tenía fechas desactualizadas. También se detectó que `AGENTS.md` citaba el contrato v5 en vez de v5.1.

## Decisiones
- Adoptar la respuesta de Audrey (11/12) como fuente que fija el formato común v2: el doc ahora la cita como documento que manda.
- Claves de nivel como texto generadas con `format(nivel, "g")` desde `P.NIVELES`: garantiza coincidencia con `formato.py` en los tres módulos.
- El adaptador mapea `nombre` por rasgo y `escala`→`unidad` por rasgo; la API no cambia por esto.
- Percentiles en `extras` del rasgo.
- No mover `data/`: `config.toml` guarda la ruta a la raíz de cada repo.

## Complicaciones y soluciones
- **Problema**: el doc listaba como pendientes las preguntas 3-5, ya resueltas por Audrey.
  **Solución**: se movieron a una subsección "Resueltas por Audrey" y quedaron abiertas solo las de OpenCode (1-2).
- **Problema**: fechas del doc no coincidían con el cronograma confirmado.
  **Solución**: se alinearon sección 1 y sección 8 con la tabla de Audrey.

## Cambios realizados
- `AGENTS.md`: contrato v5 → v5.1 y nombre de archivo `Anima_capa_de_calibracion_contrato_v5.1_congelado.md`.
- `docs/API_TEMPERAMENTO.md`: cabecera y fuentes actualizadas (11/12), rutas/`data/` resueltas, claves `format(nivel,"g")`, esquema del adaptador con `nombre`/`unidad`/percentiles por rasgo, test API-02 ampliado, preguntas 3-5 cerradas, fechas confirmadas.

## Pendientes
- Responder las preguntas 1-2 de `API_TEMPERAMENTO.md §7`: reutilización de `construir_tabla`/calibradores y tiempo de calentamiento.
- Confirmar la estimación de `API_TEMPERAMENTO.md §8` tras leer el repo.
- Implementar `temperamento/api.py` (E1) y tests API-01 a API-11 (E2).

## Notas técnicas
- Verificado contra el repo: `NIVELES = (0.50…0.95)` en `anima_spine/predictions.py:60`; `SEMILLA_BASE = 20261019` en `anima_spine/spine.py:55`; 500 de prueba (0.25 × 2000); h² base = `ALPHA · H2_LATENTE_BASE` en `temperamento/parametros.py:39-60`; orden E, O, N, C, A.
- Solo cambios de documentación: no se corrió la suite.
