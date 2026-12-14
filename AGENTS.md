# AGENTES.md · Proyecto Anima

Instrucciones para cualquier agente de codificación que trabaje en este repositorio. Este archivo define **cómo se trabaja**: el proceso de planificación, las buenas prácticas, la forma de documentar el código y qué hacer ante un problema. **Qué** se construye está en otros documentos (sección 1).

Leelo completo antes de abrir cualquier otro archivo. Si una instrucción de este archivo choca con un documento técnico, no elijas vos: registralo en `PENDIENTES.md` (sección 7) y detenete en esa parte.

---

## 0. Reglas que no se negocian

1. **Primero se lee, después se planifica, después se codifica.** Ninguna línea de código antes de cerrar las fases 0, 1 y 2 de la sección 3.
2. **Ningún problema se resuelve en silencio.** Una contradicción, un error de diseño, una limitación o un test que falla por algo que la especificación no decide va a `PENDIENTES.md` **antes** de tocar el código.
3. **No inventes nombres.** Columnas, particiones, líneas base, funciones y constantes salen del código real del repositorio. Si no existen, se pregunta en `PENDIENTES.md`.
4. **No toques lo que no es tuyo.** La tabla de propiedad está en la sección 2.
5. **No ajustes un número para que un test pase.** Ni tolerancias, ni parámetros, ni semillas. Si el resultado no coincide con lo esperado, se reporta.
6. **Fallá en voz alta.** Nunca corrijas, imputes, recortes, redondees ni descartes datos sin avisar. Ante una violación de contrato, se levanta la excepción que corresponda (`ContratoError` en todo lo que toca al paquete).
7. **Misma semilla, mismos bytes.** Todo resultado se puede regenerar idéntico con un comando documentado.

---

## 1. Documentos de referencia y precedencia

Cuando dos fuentes no coinciden, manda la de arriba. Aun así, la contradicción se registra en `PENDIENTES.md`: que una fuente gane no significa que la otra esté bien.

| Orden | Documento | Qué decide |
| --- | --- | --- |
| 1 | Contrato v5.1 congelado (`Anima_capa_de_calibracion_contrato_v5.1_congelado.md`) | Interfaz de la capa de calibración |
| 2 | `CONTRACT.md` | Versión operativa del v5.1: columnas, validaciones, firmas, tests de la capa, requisitos que Temperamento debe cumplir para entrar a la capa |
| 3 | Código real de `anima_spine/` (versión vigente, hoy 2.2) y su `README.md` | Nombres, constantes (`NIVELES`, `LINEAS_BASE`, `DOMINIOS`, `CAMPOS_*`, `TOLERANCIA_RECUPERACION`), formato de los archivos exportados |
| 4 | `MODEL.md` | Modelo de Temperamento: parámetros, simulación, predictores, nulo, tests del módulo |
| 5 | `TFC-Anima.docx` (documento integrado) | Hipótesis, criterios de validación, decisiones abiertas, cronograma |
| 6 | `README.md` raíz | Instalación y ejecución |
| 7 | Este archivo | Proceso y estilo. No decide nada técnico |

Si un documento cita una versión del paquete distinta de la que está en el repositorio, vale el código del repositorio y la diferencia se registra.

---

## 2. Propiedad: qué se puede tocar

| Ruta | Dueño | El agente puede |
| --- | --- | --- |
| `data/cohorte_anima.csv` y `.meta.json` | Grupo | Solo leer. La huella SHA-256 es fija |
| `anima_spine/spine.py`, `predictions.py`, `compare.py`, `power_gradiente.py` | Diego | Solo leer |
| `anima_spine/calibracion.py` y su test | Tomás | Modificar, solo si la tarea es la capa de calibración |
| `anima_spine/__init__.py`, versión del paquete | Diego | Solo leer |
| `tests/test_contrato_compartido.py` y tests existentes del paquete | Diego | Solo leer y ejecutar |
| `temperamento/` (salvo `legacy/`) y `tests/temperamento/` | Tomás | Modificar, si la tarea es Temperamento |
| `temperamento/legacy/` | Tomás | Solo leer. Es código archivado |
| Módulo Rostro, `entrega/` de Rostro | Audrey | Solo leer, como referencia de formato |
| Módulo Voz | Diego | Solo leer |
| `CONTRACT.md`, `MODEL.md`, `README.md`, este archivo | Responsable de cada uno | Solo leer |
| `PENDIENTES.md` del área en la que trabaja | Agente | Crear y actualizar |

Si para cumplir la tarea hace falta modificar algo de la columna "Solo leer", eso es un pendiente bloqueante, no una decisión del agente.

---

## 3. Proceso de trabajo

Cada tarea pasa por seis fases en orden. Cada fase tiene una **salida** concreta y una **compuerta**: no se pasa a la siguiente sin cumplirla.

```
F0 Reconocimiento → F1 Análisis y PENDIENTES → F2 Plan → F3 Implementación → F4 Verificación → F5 Cierre
                              ▲                                   │
                              └──────── problema nuevo ───────────┘
```

### F0 · Reconocimiento

Objetivo: saber qué hay antes de decidir qué hacer.

1. Leer los documentos de la sección 1 que aplican a la tarea.
2. Recorrer el repositorio y abrir el código que la tarea va a usar. Como mínimo: `anima_spine/predictions.py`, `anima_spine/compare.py`, `anima_spine/spine.py` y el módulo de referencia (Rostro) si la tarea exporta datos.
3. Correr la suite de tests tal como está (`uv run pytest -q`) y anotar el resultado de partida: cuántos pasan, cuántos fallan y cuántos salen `skipped`.
4. Armar un **inventario de nombres**: cada identificador que la tarea va a necesitar (constante, función, columna, partición, línea base), con el archivo y la línea donde está definido.

**Salida:** inventario de nombres y resultado de partida de los tests.
**Compuerta:** todo nombre que la tarea necesita está en el inventario o figura como faltante.

### F1 · Análisis y PENDIENTES

Objetivo: encontrar los problemas de diseño y las limitaciones **antes** de escribir código, no a mitad de camino.

1. Contrastar la especificación de la tarea con el código y con los otros documentos. Buscar en particular:
   - nombres que la especificación usa y el código no tiene, o al revés;
   - un mismo nombre con dos significados (por ejemplo, una columna o un archivo que en dos documentos quiere decir cosas distintas);
   - versiones del paquete citadas que no son la vigente;
   - números que no coinciden entre documentos (tolerancias, semillas, tamaños esperados);
   - requisitos que no se pueden cumplir sin tocar algo de la columna "Solo leer";
   - valores de control de la especificación que se pueden verificar a mano (autovalores, conteos, `k` del conformal) y no dan.
2. Registrar cada hallazgo en `PENDIENTES.md` con el formato de la sección 7.
3. Clasificar cada pendiente como **bloqueante** o **no bloqueante** para esta tarea.

**Salida:** `PENDIENTES.md` creado o actualizado. Si no hay hallazgos, igual se escribe una línea: `Sin pendientes nuevos al AAAA-MM-DD para la tarea <nombre>.`
**Compuerta:** ningún pendiente **bloqueante** abierto afecta el código que se va a escribir. Si lo hay, se avanza solo con la parte que no depende de él, o se detiene la tarea.

### F2 · Plan

Objetivo: que el responsable pueda leer en dos minutos qué se va a hacer y frenarlo si está mal encaminado.

El plan se escribe en la descripción del PR o, si no hay PR, al principio de la respuesta al responsable. Usa esta plantilla:

```markdown
## Plan · <tarea>

**Objetivo:** una oración.
**Documentos que manda:** CONTRACT.md §…, MODEL.md §…
**Pendientes que condicionan:** P-00X (no bloqueante, se avanza con …)

| Paso | Archivo | Qué se hace | Test que lo verifica |
| --- | --- | --- | --- |
| 1 | temperamento/parametros.py | Valores de origen con su fuente | T-01 |
| 2 | ... | ... | ... |

**Fuera de este plan:** lo que no se va a hacer y por qué.
**Cómo se regenera:** comando exacto.
**Riesgos:** qué puede salir distinto de lo esperado.
```

Reglas del plan:

- Cada paso tiene al menos un test asociado, existente o nuevo.
- Los pasos son chicos: cada uno se puede revisar y revertir por separado.
- El orden sigue las dependencias: parámetros, después matrices, después simulación, después modelos, después exportación.

**Compuerta:** cada paso tiene archivo, test y documento que lo respalda.

### F3 · Implementación

1. Un paso del plan a la vez. Para cada paso: escribir o adaptar el test, verlo fallar, implementar, verlo pasar.
2. Correr la suite completa al terminar cada paso, no solo el test nuevo.
3. Si aparece un problema que el plan no previó, se aplica la sección 6 y se vuelve a F1.
4. No se agrega funcionalidad que el plan no menciona, aunque "sea fácil".

**Compuerta:** todos los tests del plan pasan y los que pasaban en F0 siguen pasando.

### F4 · Verificación

1. Suite completa, incluido el archivo de pruebas de contrato del repositorio sin modificar.
2. Reproducibilidad: correr dos veces el comando de regeneración y comparar las salidas byte a byte.
3. Contrastar los resultados con los valores esperados de la especificación (por ejemplo, la sección 9.4 de `MODEL.md`). Lo que no coincida se reporta tal cual en `PENDIENTES.md`, sin "ajustar".
4. Releer el diff completo buscando: constantes sueltas, comentarios que sobran (sección 5), nombres inventados, archivos tocados que no son del agente.

**Compuerta:** suite verde (o fallos explicados en `PENDIENTES.md`), salidas idénticas en dos corridas, diff limpio.

### F5 · Cierre

1. Actualizar el estado de los pendientes que esta tarea resolvió o agregó.
2. Si la tarea genera entregables, actualizar el `LEEME.md` correspondiente (versión de `anima_spine`, huella de la cohorte, fecha, comando de regeneración, semillas).
3. Commits chicos, en español, uno por paso lógico, con el test en el mismo commit que el código. Nunca se commitea `outputs/`.
4. Resumen al responsable: qué quedó hecho, qué pendientes quedaron abiertos y cuál es el siguiente paso.

---

## 4. Buenas prácticas de código

### 4.1 Estructura

- **Python 3.11.** Anotaciones de tipo en toda firma pública.
- **Funciones puras siempre que se pueda.** Lo que calcula no lee ni escribe archivos; la lectura y escritura vive en funciones de entrada y salida separadas (`exportar.py`, punto de entrada `python -m ...`).
- **Una responsabilidad por archivo**, con la estructura de la especificación (por ejemplo, `parametros.py`, `matrices.py`, `simulacion.py`, `modelos.py`, `exportar.py`, `barrido.py` en Temperamento).
- **Funciones cortas.** Si una función necesita un comentario para explicar qué hace cada bloque, son varias funciones.
- **Sin estado global mutable.** Las constantes son de solo lectura; las tablas de parámetros se exponen como `Mapping` o tuplas.

### 4.2 Números y parámetros

- Todo número del modelo sale de `parametros.py` (o del equivalente del módulo), **con su fuente al lado**: autor, año, tabla y columna.
- Se guardan los **valores de origen** y lo derivado se calcula en código. Nunca se copia un valor ya multiplicado.
- Las constantes del paquete compartido se importan, no se copian (`P.NIVELES`, `P.LINEAS_BASE`, `P.REPLICAS`, `TOLERANCIA_RECUPERACION`).
- Prohibidos los "números mágicos" en el código, incluidos tamaños de cohorte y cantidades de réplicas.

### 4.3 Azar y reproducibilidad

- Un generador por flujo: `numpy.random.default_rng` sobre una `SeedSequence` derivada en forma determinística y documentada. Flujos distintos (genotipo, ambiente, error, permutación) salen de `SeedSequence.spawn`.
- Prohibido `numpy.random.seed`, el módulo `random` y cualquier generador global.
- Las bibliotecas que el contrato declara sin azar (la capa de calibración) no reciben ni crean generadores.

### 4.4 Errores

- Se valida en la frontera (al recibir una tabla o un archivo) y se falla con un mensaje que diga **qué campo, cuántas filas y qué pasó**.
- Prohibido `except Exception: pass`, devolver `None` para indicar error, o reemplazar `NaN` por un valor.
- Nada de proyecciones, recortes o "correcciones" de matrices o de R² negativos. Si algo no cumple, se levanta el error.

### 4.5 Dependencias

- El paquete compartido usa solo numpy, salvo `calibracion.py` (pandas y scipy, importados solo ahí).
- Una dependencia nueva es un pendiente: se pregunta antes de agregarla.

### 4.6 Nombres

- Identificadores en español y sin tildes, como el repositorio (`particion`, `calibracion`, `linea_base`). Texto de docstrings y mensajes, con tildes.
- Los textos de contrato se copian exactos: `"solo intercepto"`, `"ancestria sexo edad"`, `"temperamento"`, `E`, `A`, `C`, `N`, `O`.
- Orden fijo de rasgos en Temperamento: `E, A, C, N, O`.

---

## 5. Documentación del código (estilo javadoc)

El código se documenta con docstrings con etiquetas al estilo javadoc. La regla de fondo: **el docstring dice qué hace y qué garantiza; el código dice cómo. Los comentarios casi no existen.**

### 5.1 Dónde va un docstring

| Elemento | Docstring |
| --- | --- |
| Módulo (archivo) | Obligatorio |
| Clase | Obligatorio |
| Función o método público | Obligatorio |
| Función privada (`_nombre`) | Solo si la lógica no es evidente, y en una línea |
| Test | Una línea que diga qué propiedad verifica y su id |

### 5.2 Forma

```
"""Resumen en una oración, en tercera persona, terminado en punto.

Párrafo opcional: solo si hay algo que el lector necesita y la firma no dice
(una fórmula, una decisión de diseño, una advertencia). Máximo cuatro líneas.

@param  nombre   qué es y en qué unidad u orden viene. Sin repetir el tipo.
@return          qué devuelve y qué garantiza.
@raises Error    cuándo, en una línea.
@fuente          autor año, tabla y columna (solo si usa números de una publicación).
@see             documento §sección o función relacionada.
"""
```

Reglas:

1. **Etiquetas permitidas, en este orden:** `@param`, `@return`, `@raises`, `@fuente`, `@see`. En clases se agrega `@atributo` para los atributos públicos que se llenan después de construir (por ejemplo, `qhat_`). No se inventan otras.
2. **El tipo va en la anotación**, nunca repetido en `@param` ni en `@return`.
3. **`@param` en todos los parámetros** de una función pública, salvo `self` y `cls`.
4. **`@return` se omite** si la función devuelve `None`.
5. **`@raises`** para cada excepción que la función levanta a propósito.
6. **Nada de relleno:** prohibido "Esta función...", "Método que...", "Helper para...", repetir el nombre de la función o describir línea por línea.
7. **Columnas alineadas** para que se lea como tabla.
8. **Sin guiones largos** en ningún texto.

### 5.3 Ejemplos

Módulo:

```python
"""Matrices de covarianza genética y ambiental de los cinco rasgos Big Five.

@see MODEL.md §4.2
"""
```

Función:

```python
def covarianza_genetica(h2_latente: np.ndarray, rg: np.ndarray) -> np.ndarray:
    """Construye la covarianza genética G entre los cinco rasgos.

    G[i][j] = RG[i][j] · sqrt(h[i] · h[j]), de modo que la diagonal es h.

    @param  h2_latente  heredabilidad latente por rasgo, en orden E, A, C, N, O.
    @param  rg          correlación genética 5 × 5.
    @return             matriz simétrica y definida positiva.
    @raises ValueError  si algún autovalor es menor o igual a cero.
    @see                MODEL.md §4.2, paso 2
    """
```

Clase:

```python
class ConformalCalibrator:
    """Calibra intervalos por split conformal normalizado en los niveles pedidos.

    @param    niveles  subconjunto de P.NIVELES.
    @raises   ContratoError  si algún nivel no está en P.NIVELES.
    @atributo modo_    "modelo" o "base", fijado por fit.
    @atributo qhat_    cuantil por rasgo y nivel, con n y k.
    @see      CONTRACT.md §7.1
    """
```

Test:

```python
def test_T07_n_efectivo():
    """T7: en el modo del modelo cada persona de calibración cuenta una sola vez."""
```

Mal (lo que no se hace):

```python
def calcular_g(h, rg):
    """Función que calcula G.

    Args:
        h (np.ndarray): el vector h
        rg (np.ndarray): la matriz rg
    """
    # multiplicamos rg por la raíz de h_i * h_j
    g = rg * np.sqrt(np.outer(h, h))
    # devolvemos g
    return g
```

### 5.4 Comentarios

Un comentario solo se justifica en estos casos:

| Caso | Ejemplo |
| --- | --- |
| Fuente de una constante | `ALPHA = {...}  # Johnson 2014, Tabla 2, "Internet sample, IPIP 120"` |
| Un **porqué** que el código no puede mostrar | `# Se filtra una sola línea base: mu y sigma se repiten en las dos (CONTRACT §6.2).` |
| Referencia a un pendiente que condiciona esa línea | `# Ver PENDIENTES P-003.` |
| Supresión de un linter, con motivo | `# noqa: N806 (nombre de la fórmula del paper)` |

Prohibido:

- Comentarios que repiten lo que el código dice.
- Código comentado. Para recuperarlo está git.
- `TODO`, `FIXME`, `XXX` o `HACK` sueltos. Lo que falta hacer es un pendiente con id en `PENDIENTES.md`.
- Banners y separadores (`# ======`, `# --- sección ---`).
- Historial de cambios, fechas o autores en comentarios.

---

## 6. Cuando aparece un problema

Vale para cualquier momento: leyendo la especificación, escribiendo código o corriendo tests.

### 6.1 Clasificar

| Tipo | Qué es | Ejemplo |
| --- | --- | --- |
| Error de implementación propio | El código del agente no hace lo que el plan dice, y la corrección no cambia diseño, nombres, tolerancias ni resultados esperados | Un índice mal puesto, un `ddof` distinto del especificado |
| Contradicción documental | Dos documentos dicen cosas distintas sobre lo mismo | Un nombre de columna distinto en `MODEL.md` y en el contrato |
| Error de diseño | Lo especificado no se puede cumplir o produce un resultado inválido | Una matriz que no es definida positiva con los datos de la fuente |
| Limitación | Se puede cumplir, pero con una restricción que hay que declarar | El error estándar con 500 personas impide distinguir la señal de cero |
| Fallo de test no explicado | Un test falla y la causa no es un error propio evidente | La cobertura queda fuera de tolerancia |
| Dato o decisión faltante | La especificación deja un `<…>` o algo sin definir | Cómo se calcula `sigma_base` |
| Dependencia bloqueada | Hace falta tocar algo que no es del agente | Un cambio en `predictions.py` |

### 6.2 Actuar

- **Error de implementación propio:** se corrige, se agrega el test que lo hubiera detectado y queda en el mensaje del commit. No va a `PENDIENTES.md`.
- **Cualquier otro tipo:**
  1. Se detiene el trabajo en la parte afectada.
  2. Se reproduce el problema de forma mínima (un test, un comando, un cálculo) y se guarda la evidencia.
  3. Se registra en `PENDIENTES.md` **antes** de tocar código.
  4. Si es bloqueante, se sigue solo con lo que no depende de él. Si nada queda libre, se termina la sesión con el resumen al responsable.
  5. Si no es bloqueante, se sigue y se cita el id del pendiente donde condiciona el código.

### 6.3 Lo que nunca se hace ante un test que falla

- Cambiar la tolerancia, la semilla o el valor esperado.
- Marcar el test como `skip` o `xfail` sin un pendiente que lo justifique y sin que el responsable lo apruebe.
- Modificar el archivo de pruebas de contrato o los tests de otro dueño.
- Proyectar, recortar o "limpiar" los datos para que el test pase.

---

## 7. Formato de `PENDIENTES.md`

### 7.1 Dónde vive

| Tarea | Archivo |
| --- | --- |
| Módulo Temperamento | `temperamento/PENDIENTES.md` |
| Capa de calibración, paquete compartido o algo que cruza módulos | `PENDIENTES.md` en la raíz del repositorio (el agente de la capa no puede crear archivos dentro de `anima_spine/`) |

### 7.2 Estructura del archivo

```markdown
# PENDIENTES · <área>

Última revisión: AAAA-MM-DD · Tarea: <nombre>

## Resumen

| Id | Título | Tipo | Severidad | Estado | Decide |
| --- | --- | --- | --- | --- | --- |
| P-001 | ... | Contradicción documental | Bloqueante | Abierto | Tomás |

## P-001 · <título corto, que se entienda solo>

- **Tipo:** contradicción documental | error de diseño | limitación | fallo de test | dato faltante | dependencia bloqueada
- **Severidad:** bloqueante | no bloqueante (para qué tarea)
- **Estado:** abierto | en consulta | resuelto | descartado
- **Detectado:** AAAA-MM-DD, fase F1, por <agente o persona>
- **Dónde:** archivo:línea o documento §sección. Si es una contradicción, las dos fuentes.
- **Qué pasa:** los hechos, con evidencia (cita breve, salida del test, número calculado).
- **Por qué importa:** qué resultado, invariante o entregable afecta.
- **Opciones:** A) ... B) ... Con su consecuencia. El agente no elige.
- **Decide:** quién (Tomás, Audrey, Diego o el grupo).
- **Mientras tanto:** qué hace el agente hasta que se decida.
- **Resolución:** la completa quien decide, con fecha. El agente solo la transcribe.
```

### 7.3 Reglas

1. Los ids son correlativos y no se reutilizan, aunque un pendiente se descarte.
2. Un pendiente resuelto no se borra: cambia de estado y queda la resolución.
3. El agente propone opciones pero **no decide**. Un pendiente pasa a "resuelto" solo cuando el responsable lo resolvió por escrito.
4. Hechos, no opiniones. Cada afirmación lleva su fuente o su evidencia.
5. Un pendiente por problema. Si dos problemas comparten causa, se citan entre sí.

---

## 8. Tests

- **pytest**, en `tests/<área>/`, siguiendo la convención existente.
- Cada test lleva en el nombre el id que le da su especificación: `test_T07_n_efectivo` para los de `CONTRACT.md`. Para los de `MODEL.md` se respeta su numeración (`T-01` a `T-14`); la carpeta distingue de qué especificación es cada uno.
- Los tests generan sus propios datos con semilla fija y no dependen de archivos externos, salvo los que verifican contra la cohorte real, que salen como `skip` (no como error) si la cohorte no está.
- Tolerancias: las de la especificación, escritas como constantes con su origen. Nunca se ajustan después de ver un resultado.
- Los "resultados esperados" que una especificación marca como **no estrictos** (por ejemplo, `MODEL.md` §9.4) no son tests de pasa o no pasa: se calculan y se reportan.
- La suite completa tiene que correr en menos de un minuto en una computadora común. Los tests de N grande se marcan para poder correrlos aparte si superan ese tiempo.

---

## 9. Lista de control antes de entregar

- [ ] F0: inventario de nombres hecho y resultado de partida de los tests anotado.
- [ ] F1: `PENDIENTES.md` actualizado; ningún bloqueante abierto sobre el código entregado.
- [ ] F2: plan escrito, con un test por paso.
- [ ] Ningún archivo de la columna "Solo leer" aparece en el diff.
- [ ] Ningún número del modelo fuera de `parametros.py` o de las constantes del paquete.
- [ ] Docstrings con el formato de la sección 5 en todo lo público; ningún comentario prohibido.
- [ ] Suite completa verde, incluido el archivo de pruebas de contrato sin modificar.
- [ ] Dos corridas del comando de regeneración dan salidas idénticas byte a byte.
- [ ] Resultados contrastados con lo esperado; las diferencias, reportadas sin ajustar.
- [ ] `LEEME.md` del entregable actualizado, si corresponde.
- [ ] Resumen al responsable con pendientes abiertos y siguiente paso.
