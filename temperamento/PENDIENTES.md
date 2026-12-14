# PENDIENTES · Temperamento

Última revisión: 2026-12-14 · Tarea: API de Temperamento para la web

## Resumen

| Id | Título | Tipo | Severidad | Estado | Decide |
| --- | --- | --- | --- | --- | --- |
| P-001 | Fase 2 sin `calibrar.py` en esta rama | dependencia bloqueada | No bloqueante | Resuelto | Tomás |
| P-002 | `P.verificar` no valida la tabla larga | contradicción documental | No bloqueante | Resuelto | Tomás / Diego |
| P-003 | `compare.py` no ofrece bootstrap por rasgo | limitación | No bloqueante | Resuelto | Tomás |
| P-004 | Orden de `spawn` para `ldsc` y `pgi` | dato faltante | No bloqueante | Resuelto | Agente |
| P-005 | Predicciones de fase 1 sin `lo`/`hi` | limitación | No bloqueante | Resuelto | Tomás |
| P-006 | Granularidad de la bandera de equivalencia | contradicción documental | No bloqueante | Resuelto | Tomás |
| P-007 | Cociente de anchos modelo/base no reproduce §13.2 | limitación | No bloqueante | Resuelto | Tomás |
| P-008 | Bootstrap vectorizado sin reimplementar `compare.delta_r2` | contradicción documental | No bloqueante | Resuelto | Tomás |
| P-009 | `outputs/` viejo no sirve para API-03 | limitación | No bloqueante | Resuelto | Tomás |
| P-010 | Anchura constante con igualdad exacta | limitación | No bloqueante | Resuelto | Tomás |
| P-011 | Límites y `bool` en la validación de ids | dato faltante | No bloqueante | Resuelto | Tomás |
| P-012 | Caché global mutable en la API | contradicción documental | No bloqueante | Resuelto | Tomás |
| P-013 | Ruta de `data/` al embeber en `anima_web` | dependencia bloqueada | No bloqueante | Resuelto | Audrey |
| P-014 | Formato común v2 sin definir | dato faltante | No bloqueante | Resuelto | Audrey |

## P-001 · Fase 2 sin `calibrar.py` en esta rama

- **Tipo:** dependencia bloqueada
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-11-28, fase F1, por el agente
- **Dónde:** `MODEL.md` §8; `anima_spine/calibracion.py`; `anima_spine/__init__.py`.
- **Qué pasa:** la capa de calibración ya está en `anima_spine/calibracion.py`; faltaba el módulo que la orquesta desde Temperamento.
- **Por qué importa:** sin `calibrar.py` no se podía entregar la fase 2.
- **Opciones:** A) crear `calibrar.py` y usarlo con la capa presente. B) esperar a que suba la versión del paquete.
- **Decide:** Tomás.
- **Mientras tanto:** no aplica.
- **Resolución:** 2026-12-02. Se creó `temperamento/calibrar.py`, que importa la capa con `try/except ImportError` y exporta intervalos, predicciones y barrido con las funciones del paquete. La versión de `anima_spine` sigue en 2.2 y la sube Diego; la importación funciona igual.

## P-002 · `P.verificar` no valida la tabla larga

- **Tipo:** contradicción documental
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-11-28, fase F1, por el agente
- **Dónde:** `MODEL.md` §5.3; `anima_spine/predictions.py:102`.
- **Qué pasa:** `MODEL.md` pide validar la tabla larga con `P.verificar`, pero esa función valida predicciones exportadas y exige `lo`/`hi`. El validador real de la tabla larga es `anima_spine.calibracion._validar`, que es privado.
- **Por qué importa:** la tabla del contrato no puede pasar por `P.verificar` sin intervalos.
- **Opciones:** A) usar `calibracion._validar` cuando la capa esté disponible. B) exponer un validador público en el paquete. C) mantener `tabla.validar_tabla` como validador local.
- **Decide:** Tomás / Diego.
- **Mientras tanto:** `tabla.validar_tabla` implementa §5.3 y V10; el test TM-16 además llama a `calibracion._validar`. Las predicciones exportadas de fase 2 sí pasan `P.verificar` (test TM-22).
- **Resolución:** 2026-12-09. Se mantiene la opción C: `tabla.validar_tabla` es el validador de §5.3 y TM-16 lo cruza contra `calibracion._validar`, de modo que la duplicación queda cubierta por test. Exponer un validador público en `anima_spine` (opción B) se evalúa en la fase de API, cuando el repositorio esté unificado con los otros módulos; no bloquea la entrega actual.

## P-003 · `compare.py` no ofrece bootstrap por rasgo

- **Tipo:** limitación
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-11-28, fase F1, por el agente
- **Dónde:** `anima_spine/compare.py:52`; `MODEL.md` §9 y §14.2.
- **Qué pasa:** `compare.delta_r2` devuelve el total y el parcial puntuales, pero no un intervalo bootstrap por rasgo. `MODEL.md` pide `limite_superior` (percentil 95) para la equivalencia.
- **Por qué importa:** el criterio δ necesita el límite superior del bootstrap.
- **Opciones:** A) `deltar2.py` hace el remuestreo y llama a `compare.delta_r2` en cada réplica. B) esperar una API de bootstrap por rasgo en `compare.py`.
- **Decide:** Tomás.
- **Mientras tanto:** no aplica.
- **Resolución:** 2026-12-02. `deltar2._bootstrap_dominio` hace un bootstrap pareado por réplica y línea base: remuestrea personas una vez, calcula el ΔR² parcial de los cinco rasgos con `compare.delta_r2` y promedia el dominio en cada remuestreo. No se reimplementa la fórmula del ΔR².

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
- **Mientras tanto:** no aplica.
- **Resolución:** adoptada A el 2026-11-28. `base` usa los hijos 0 a 2; `ldsc` y `pgi` usan su hijo y lo vuelven a abrir en tres flujos. TM-19 lo verifica.

## P-005 · Predicciones de fase 1 sin `lo`/`hi`

- **Tipo:** limitación
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-11-28, fase F1, por el agente
- **Dónde:** `anima_spine/predictions.py:68`; `MODEL.md` §10.
- **Qué pasa:** `P.exportar` exige `lo` y `hi`; la fase 1 no calcula intervalos.
- **Por qué importa:** `predicciones_temperamento.csv` no se podía generar hasta la fase 2.
- **Opciones:** A) exportar predicciones solo en fase 2. B) agregar un exportador sin intervalos al paquete.
- **Decide:** Tomás.
- **Mientras tanto:** no aplica.
- **Resolución:** 2026-12-02. La fase 2 exporta `predicciones_temperamento.csv` con `lo`/`hi` tomados de `iv[iv.nivel == 0.90]`, nunca recalculados. TM-22 y TM-23 lo verifican. La fase 1 solo escribe el ΔR² y el `LEEME.md`, que no necesitan predicciones.

## P-006 · Granularidad de la bandera de equivalencia

- **Tipo:** contradicción documental
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-12-02, fase F1, por el agente
- **Dónde:** `MODEL.md` §14.2 contra §14.3 y §10.
- **Qué pasa:** §14.2 dice que la unidad de decisión es el promedio del dominio, pero §14.3 informa porcentajes de aprobación por rasgo y §10 deja una sola columna `pasa_equivalencia`. No queda claro si esa columna debe llevar la decisión del dominio (igual en las cinco filas) o una decisión por rasgo.
- **Por qué importa:** cambia la lectura del archivo `deltar2_escenarios_temperamento.csv` y el conteo de réplicas que pasan.
- **Opciones:** A) `limite_superior` por rasgo y `pasa_equivalencia` con la decisión del dominio en las cinco filas (implementado). B) `limite_superior` y `pasa_equivalencia` por rasgo. C) agregar una fila o columna de dominio.
- **Decide:** Tomás.
- **Mientras tanto:** se implementó A. El límite por rasgo se informa completo; la bandera se calcula con el percentil 95 del promedio pareado de los cinco rasgos.
- **Resolución:** 2026-12-09. Se adopta C en su forma aditiva (C2): `limite_superior` queda como diagnóstico por rasgo; se agregan `limite_superior_dominio` (percentil 95 del promedio pareado de los cinco rasgos) y `pasa_equivalencia_dominio` (`limite_superior_dominio < DELTA`), repetidas en las cinco filas del dominio. No se agregan filas: el archivo conserva 600 + 10. `MODEL.md` §9, §10 y §14.2 quedaron actualizados con la fecha [2026-12-09].

## P-007 · Cociente de anchos modelo/base no reproduce §13.2

- **Tipo:** limitación
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-12-02, fase F4, por el agente
- **Dónde:** `MODEL.md` §13.2; `anima_spine/calibracion.py`; ver `docs/2026-12-07-p001-modo-base-predict.md`.
- **Qué pasa:** antes de corregir P-001 de la raíz, promediado en 20 réplicas, el cociente de ancho del modelo contra `"solo intercepto"` en el nivel 0.90 daba E 0.980, A 0.997, C 0.996, N 1.006, O 1.003. `MODEL.md` §13.2 espera ≈ `sqrt(1 - h²_obs)`: E 0.927, A 0.952, C 0.948, N 0.945, O 0.936. Tras corregir P-001, el cociente medio en 20 réplicas es A 0.950, C 0.945, E 0.912, N 0.947, O 0.941. La diferencia máxima es 1.5 pp en E.
- **Por qué importa:** es un resultado esperado no estricto que va al informe; no se ajusta. El diagnóstico de anchos de línea base estaba afectado por P-001 de la raíz: `cal_base.predict` usaba `mu`/`sigma` en lugar de `mu_base`/`sigma_base`.
- **Opciones:** A) corregir P-001 de la raíz y volver a medir los anchos (aplicado). B) informar el cociente tal cual, aclarando que depende de q̂ y de la réplica. C) calcular el ancho promedio sobre las 20 réplicas como diagnóstico adicional.
- **Decide:** Tomás.
- **Mientras tanto:** no se ajusta ningún parámetro ni tolerancia; se reportan los valores medidos. Los intervalos exportados del modelo no están afectados.
- **Resolución:** 2026-12-09. Se aplicó B con diagnóstico de dispersión reproducible en `temperamento/anchos.py` (`cocientes_modelo_base`, `resumen_anchos`). Sobre 20 réplicas, nivel 0,90, media ± error estándar e IC 95 % t: E 0,9115 ± 0,0070 [0,8968; 0,9262]; A 0,9503 ± 0,0058; C 0,9449 ± 0,0060; N 0,9468 ± 0,0076; O 0,9405 ± 0,0065. El objetivo de E (0,9270) queda 0,0008 por encima del límite superior del IC; no se ajusta ningún parámetro ni tolerancia. El test `test_anchos.py` cubre forma, determinismo y resumen; `MODEL.md` §13.2 registra la medición con fecha [2026-12-09].

## P-008 · Bootstrap vectorizado sin reimplementar `compare.delta_r2`

- **Tipo:** contradicción documental (P-003 dice que no se reimplementa la fórmula de ΔR²)
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-12-07, fase F1, por el agente
- **Dónde:** `temperamento/deltar2.py` (`_delta_r2_boot` y `_bootstrap_dominio`); `temperamento/PENDIENTES.md`, P-003.
- **Qué pasa:** P-003 fijó que el bootstrap llama a `compare.delta_r2` en cada remuestreo. Ese loop escalar es el mayor costo de `deltar2` (59 % del tiempo con una réplica; ~400.000 llamadas en 20 réplicas). Vectorizarlo exige una versión local de la misma fórmula.
- **Por qué importa:** el resultado del bootstrap debe seguir siendo el de `compare.delta_r2`; una divergencia silenciosa cambiaría `limite_superior` y `pasa_equivalencia_dominio`.
- **Opciones:** A) función privada vectorizada `_delta_r2_boot` con test de equivalencia contra `compare.delta_r2`. B) dejar el loop escalar y aceptar el costo. C) pedir una API vectorizada en `compare.py` (solo lectura para Temperamento).
- **Decide:** Tomás.
- **Mientras tanto:** no aplica.
- **Resolución:** 2026-12-07. El responsable pidió optimizar solo `temperamento/`. Se aplicó A: `_delta_r2_boot` reproduce la fórmula de `compare.delta_r2` para una matriz `(B, n)` y `test_delta_r2_boot_coincide_con_compare` verifica total y parcial con tolerancia 1e-12. No se modificó `anima_spine/`.

## P-009 · `outputs/` viejo no sirve para API-03

- **Tipo:** limitación
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-12-14, fase F1, por el agente
- **Dónde:** `outputs/intervalos_temperamento.csv`; `docs/API_TEMPERAMENTO.md` §5.1, API-03; `.gitignore`.
- **Qué pasa:** el CSV local de `outputs/` está generado con una versión anterior: sus rasgos son `extraversion`, `apertura` y `neuroticismo`, no los códigos `E, A, C, N, O` de `parametros.RASGOS`. Además `outputs/` está gitignoreado y no existe en CI. API-03 pide comparar contra ese CSV.
- **Por qué importa:** un test que dependa de `outputs/` falla en CI o compara nombres incompatibles.
- **Opciones:** A) comparar contra `cal.predict(df)` recién calculado y contra un CSV regenerado en `tmp_path` con `P.exportar_intervalos` y `P.cargar_intervalos`. B) regenerar `outputs/` antes del test. C) comparar contra el CSV solo si existe y tiene los rasgos del contrato.
- **Decide:** Tomás.
- **Mientras tanto:** se aplica A, que no depende de archivos ignorados y verifica el mismo `lo` y `hi`.
- **Resolución:** 2026-12-14. Tomás aprobó A. `test_API03_intervalos_coinciden_con_csv` compara la API contra `cal.predict(df)` y contra un CSV regenerado en `tmp_path` con `P.exportar_intervalos` y `P.cargar_intervalos`; no depende de `outputs/`.

## P-010 · Anchura constante con igualdad exacta

- **Tipo:** limitación
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-12-14, fase F1, por el agente
- **Dónde:** `docs/API_TEMPERAMENTO.md` §5.1, API-05; `anima_spine/calibracion.py:356`.
- **Qué pasa:** `ancho = hi - lo` se calcula por persona; aunque `sigma` y `qhat` sean constantes por rasgo, la resta en punto flotante difiere hasta del orden de `1e-15` entre personas.
- **Por qué importa:** API-05 no puede exigir igualdad exacta sin fallar por cancelación.
- **Opciones:** A) `np.allclose(rtol=1e-12)`. B) calcular el ancho una sola vez por rasgo y nivel con `2 · qhat · sigma`, que no es lo que dice §3.3. C) redondear los anchos.
- **Decide:** Tomás.
- **Mientras tanto:** se aplica A; no se ajusta ningún valor del modelo.
- **Resolución:** 2026-12-14. Se aplicó A: API-05 usa `np.allclose(rtol=1e-12)` sobre los anchos de las 500 personas. No se cambió ningún valor ni tolerancia del modelo.

## P-011 · Límites y `bool` en la validación de ids

- **Tipo:** dato faltante
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-12-14, fase F1, por el agente
- **Dónde:** `docs/API_TEMPERAMENTO.md` §3.4; `temperamento/parametros.py:118`.
- **Qué pasa:** la API cita el rango 1 a 2.000 y los 500 ids de prueba, pero el repo no expone constantes para ellos. Además, en Python `bool` es subclase de `int`, y la especificación no dice si `True` es un id válido.
- **Por qué importa:** hardcodear 2.000 y 500 duplica datos de la cohorte; aceptar `bool` valida un id que no existe.
- **Opciones:** A) derivar mínimo, máximo y membresía del `df` de la réplica 0 y rechazar `bool` con `TypeError`. B) agregar constantes nuevas al paquete. C) aceptar `bool` como 1.
- **Decide:** Tomás.
- **Mientras tanto:** se aplica A; los mensajes muestran el rango derivado.
- **Resolución:** 2026-12-14. Tomás aprobó A. `api.py` deriva mínimo y máximo de la tabla de la réplica 0, comprueba membresía en la partición de prueba, rechaza `bool` con `TypeError` y acepta `np.integer`.

## P-012 · Caché global mutable en la API

- **Tipo:** contradicción documental
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-12-14, fase F1, por el agente
- **Dónde:** `AGENTS.md` §4.1; `docs/API_TEMPERAMENTO.md` §3.2.
- **Qué pasa:** AGENTS prohíbe el estado global mutable, pero la API necesita cachear la tabla y los calibradores y protegerlos con un lock para la preparación perezosa.
- **Por qué importa:** sin caché cada consulta tarda cerca de dos segundos; sin lock dos hilos pueden preparar a la vez.
- **Opciones:** A) `_Estado` de módulo protegido por `threading.Lock`, como excepción documentada. B) calcular en cada consulta. C) inyectar el estado desde el servidor.
- **Decide:** Tomás.
- **Mientras tanto:** se aplica A, con `_reiniciar` privada para las pruebas.
- **Resolución:** 2026-12-14. Se aplicó A: `_Estado` de módulo protegido por `threading.Lock`; `_reiniciar` privada solo para pruebas. API-09 verifica que 32 llamadas en paralelo preparan una sola vez.

## P-013 · Ruta de `data/` al embeber en `anima_web`

- **Tipo:** dependencia bloqueada
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-12-08, fase F1, por el agente
- **Dónde:** `temperamento/parametros.py:118`; `Respuesta_a_Tomi_formato_API.md` §3.
- **Qué pasa:** la web importa los módulos desde la ruta de cada repo, pero no estaba decidido si `data/cohorte_anima.csv` había que moverlo.
- **Por qué importa:** `COHORTE` se resuelve junto al paquete `temperamento/`.
- **Opciones:** A) conservar `data/` junto al paquete. B) copiarla dentro de `anima_web`. C) parametrizar la ruta por variable de entorno.
- **Decide:** Audrey.
- **Mientras tanto:** no aplica.
- **Resolución:** 2026-12-11. Audrey confirmó que `config.toml` guarda la ruta a la raíz de cada repo y la web importa desde ahí; `data/cohorte_anima.csv` queda donde está, sin mover nada.

## P-014 · Formato común v2 sin definir

- **Tipo:** dato faltante
- **Severidad:** no bloqueante
- **Estado:** resuelto
- **Detectado:** 2026-12-08, fase F1, por el agente
- **Dónde:** `Respuesta_a_Tomi_formato_API.md` §1 y §2; `docs/API_TEMPERAMENTO.md` §3.3.
- **Qué pasa:** faltaba fijar si las claves de nivel eran texto o número, y dónde van `nombre` y `escala` en el formato común.
- **Por qué importa:** los tres módulos tienen que generar las mismas claves para que `formato.py` las una.
- **Opciones:** A) claves de texto con `format(nivel, "g")`, `nombre` por rasgo y `escala` copiada a `unidad` por el adaptador. B) claves numéricas y `nombre`/`escala` en `extras`.
- **Decide:** Audrey.
- **Mientras tanto:** no aplica.
- **Resolución:** 2026-12-11. Audrey fijó claves de texto con `format(nivel, "g")` desde `P.NIVELES`, `nombre` por rasgo y `escala` a nivel persona que el adaptador copia a `unidad` por rasgo. La API no cambia por esto.
