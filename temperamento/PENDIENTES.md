# PENDIENTES · Temperamento

Última revisión: 2026-11-28 · Tarea: actualización del módulo a `MODEL.md` v2

## Resumen

| Id | Título | Tipo | Severidad | Estado | Decide |
| --- | --- | --- | --- | --- | --- |
| P-001 | Fase 2 sin `calibrar.py` en esta rama | dependencia bloqueada | No bloqueante | Abierto | Tomás |
| P-002 | `P.verificar` no valida la tabla larga | contradicción documental | No bloqueante | Abierto | Tomás / Diego |
| P-003 | `compare.py` no ofrece bootstrap por rasgo | limitación | No bloqueante | Abierto | Tomás |
| P-004 | Orden de `spawn` para `ldsc` y `pgi` | dato faltante | No bloqueante | Resuelto | Agente |
| P-005 | Predicciones de fase 1 sin `lo`/`hi` | limitación | No bloqueante | Abierto | Tomás |

## P-001 · Fase 2 sin `calibrar.py` en esta rama

- **Tipo:** dependencia bloqueada
- **Severidad:** no bloqueante
- **Estado:** abierto
- **Detectado:** 2026-11-28, fase F1, por el agente
- **Dónde:** `MODEL.md` §8; `anima_spine/calibracion.py`; `anima_spine/__init__.py`.
- **Qué pasa:** la capa de calibración existe en el repositorio, pero el responsable indicó que se incorporará desde otra rama cuando termine su validación. Además, `__version__` sigue en `2.2` y `MODEL.md` pide `2.3`.
- **Por qué importa:** no se crea `temperamento/calibrar.py` en esta tarea. La fase 1 queda completa; la fase 2 se conecta cuando la capa esté en `main`.
- **Opciones:** A) esperar la capa y crear `calibrar.py` después. B) adelantar `calibrar.py` con `try/except ImportError`.
- **Decide:** Tomás.
- **Mientras tanto:** se entregan `tabla.py`, `deltar2.py` y `exportar.py`; no se importa `calibracion`.
- **Resolución:** pendiente.

## P-002 · `P.verificar` no valida la tabla larga

- **Tipo:** contradicción documental
- **Severidad:** no bloqueante
- **Estado:** abierto
- **Detectado:** 2026-11-28, fase F1, por el agente
- **Dónde:** `MODEL.md` §5.3; `anima_spine/predictions.py:102`.
- **Qué pasa:** `MODEL.md` pide validar la tabla larga con `P.verificar`, pero esa función valida predicciones exportadas y exige `lo`/`hi`. El validador real de la tabla larga es `anima_spine.calibracion._validar`, que es privado.
- **Por qué importa:** la tabla del contrato no puede pasar por `P.verificar` sin intervalos.
- **Opciones:** A) usar `calibracion._validar` cuando la capa esté disponible. B) exponer un validador público en el paquete. C) mantener `tabla.validar_tabla` como validador local.
- **Decide:** Tomás / Diego.
- **Mientras tanto:** `tabla.validar_tabla` implementa las reglas de §5.3 y V10.
- **Resolución:** pendiente.

## P-003 · `compare.py` no ofrece bootstrap por rasgo

- **Tipo:** limitación
- **Severidad:** no bloqueante
- **Estado:** abierto
- **Detectado:** 2026-11-28, fase F1, por el agente
- **Dónde:** `anima_spine/compare.py:52`; `MODEL.md` §9 y §14.2.
- **Qué pasa:** `compare.delta_r2` devuelve el total y el parcial puntuales, pero no un intervalo bootstrap por rasgo. `MODEL.md` pide `limite_superior` (percentil 95) para la equivalencia.
- **Por qué importa:** el criterio δ necesita el límite superior del bootstrap.
- **Opciones:** A) `deltar2.py` hace el remuestreo y llama a `compare.delta_r2` en cada réplica. B) esperar una API de bootstrap por rasgo en `compare.py`.
- **Decide:** Tomás.
- **Mientras tanto:** se implementa A; la fórmula del ΔR² parcial sigue saliendo de `compare.delta_r2`.
- **Resolución:** pendiente.

## P-004 · Orden de `spawn` para `ldsc` y `pgi`

- **Tipo:** dato faltante
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-11-28, fase F1, por el agente
- **Dónde:** `MODEL.md` §4.6; `temperamento/simulacion.py`.
- **Qué pasa:** la especificación pide un `spawn` adicional por escenario, sin fijar el orden.
- **Por qué importa:** el orden decide la reproducibilidad y que agregar escenarios no cambie `base`.
- **Opciones:** A) `SeedSequence(SEMILLA_BASE + replica).spawn(6)` con orden `[g_base, e_base, epsilon_base, permutacion, ldsc, pgi]`. B) una raíz distinta por escenario.
- **Decide:** agente, documentado en `simulacion._flujos`.
- **Mientras tanto:** se usa A.
- **Resolución:** adoptada A el 2026-11-28. `base` usa los hijos 0 a 2; `ldsc` y `pgi` usan su hijo y lo vuelven a abrir en tres flujos.

## P-005 · Predicciones de fase 1 sin `lo`/`hi`

- **Tipo:** limitación
- **Severidad:** no bloqueante
- **Estado:** abierto
- **Detectado:** 2026-11-28, fase F1, por el agente
- **Dónde:** `anima_spine/predictions.py:68`; `MODEL.md` §10.
- **Qué pasa:** `P.exportar` exige `lo` y `hi`; la fase 1 no calcula intervalos.
- **Por qué importa:** `predicciones_temperamento.csv` no se puede generar hasta la fase 2.
- **Opciones:** A) exportar predicciones solo en fase 2. B) agregar un exportador sin intervalos al paquete.
- **Decide:** Tomás.
- **Mientras tanto:** `exportar_predicciones` queda disponible pero no se llama en fase 1.
- **Resolución:** pendiente.
