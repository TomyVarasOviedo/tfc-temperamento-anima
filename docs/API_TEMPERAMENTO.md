# API_TEMPERAMENTO.md · API del módulo Temperamento para la web

Documento de trabajo para discutir con el agente de codificación (OpenCode) antes de implementar. Explica **qué hay que construir**, **cómo**, **qué decidir antes** y **cuánto tiempo lleva**.

- Responsable: Tomás. Fecha: 08/12/2026. Actualizado: 11/12/2026 con la respuesta de Audrey.
- Repo: módulo Temperamento (`anima_spine` **2.2**, cohorte 2.0, contrato de calibración v5.1).
- Documentos que mandan: `MODEL.md` (modelo), `CONTRACT.md` y el contrato v5.1 (capa de calibración), y `Respuesta_a_Tomi_formato_API.md` (Audrey, 11/12), que fija el formato común v2. Las notas de Audrey «Prototipo web de Anima: propuesta de arquitectura» (v2, 07/12) y «Prototipo web de Anima: arrancamos» (08/12) quedan como contexto.

---

## 0. Reglas para el agente

1. **Primero leé, después proponé.** Antes de escribir código, leé `MODEL.md`, `CONTRACT.md`, `temperamento/calibrar.py`, `temperamento/tabla.py` y `temperamento/parametros.py`. Respondé las preguntas para OpenCode de la sección 7 y confirmá o corregí la estimación de la sección 8.
2. **No dupliques el modelo.** La API reutiliza las funciones que ya existen (`construir_tabla`, la capa de calibración). No reimplementa la simulación, los modelos ni la calibración.
3. **No modifiques infraestructura compartida.** No toques `anima_spine/` (ni `calibracion.py`, cuya huella está verificada), la cohorte ni los tests de contrato. No cambies la versión del paquete.
4. **Sin números sueltos.** Los h², el orden y los nombres de los rasgos salen de `parametros.py`.
5. **Fallá en voz alta.** Un `individuo_id` inválido levanta un error claro. Nunca se devuelve un resultado inventado ni parcial.
6. **Todo determinista.** La misma persona da exactamente el mismo resultado en cada llamada y en cada arranque.

---

## 1. Contexto: qué ya está decidido para la web

Acordado por el grupo el 08/12/2026:

- **Flask**, en un repo privado aparte, `anima_web`, que importa los tres módulos **sin tocar su código**.
- **Un adaptador por módulo** en `anima_web/adaptadores/`. Cada uno llama a la API de su módulo y traduce la salida al **formato común v2**. El de Temperamento lo escribe Tomás.
- **Una sola copia de `anima_spine`** dentro de `anima_web`. La parte general de `calibracion.py` tiene que coincidir en los tres módulos. La de Temperamento ya está verificada: `f1b70b96ac0a1505ba46de355bc1261fd18b4e79430e745c0e1bf529517cc46e`, la versión con P-001, igual a Rostro y Voz.
- **Selector de persona: solo las 500 personas de la partición de prueba**, que son las mismas en los tres módulos. Ya no va de 1 a 2.000.
- **Réplica 0** (semilla 20261019) para lo que se muestra de cada persona.
- **Orden de los rasgos: nunca por la réplica 0.** Temperamento ordena por nivel declarado.
- **Pantalla de Temperamento:** percentiles en `extras` por rasgo y una aclaración de que sus dos líneas base dan casi lo mismo.
- **Rutas:** `anima_web` no copia los módulos; `config.toml` guarda la ruta a la raíz de cada repo y la web importa desde ahí. `data/cohorte_anima.csv` queda donde está, junto al paquete `temperamento/`, sin mover nada.
- **Calentamiento:** el servidor consulta cada módulo al arrancar, para que la primera consulta de la demo no tarde.
- **Si un módulo no está disponible**, su pestaña dice «módulo no disponible» y las otras siguen andando. En los workflows, sus pruebas se saltean, no fallan.
- **Calendario confirmado (11/12):** `api.py` con sus pruebas del 9 al 15/12; revisión y pruebas completas del 16 al 18/12; ejemplo real de salida el 18/12; adaptador de Temperamento y su prueba del 4 al 9/1 (o el 18 o 19/12 si el esqueleto está antes); integración con la página del 11 al 16/1; prototipo congelado el 24/1.

---

## 2. Qué hay que entregar

| # | Entregable | Repo | Quién |
|---|---|---|---|
| E1 | `temperamento/api.py`: la API del módulo | Temperamento | Tomás (con OpenCode) |
| E2 | Tests de la API en `tests/temperamento/` | Temperamento | Tomás |
| E3 | Un ejemplo de salida real para una persona, para mandarle a Audrey | Temperamento | Tomás |
| E4 | `adaptadores/temperamento.py`: traduce la API al formato común | `anima_web` (rama `temperamento`) | Tomás, cuando esté el esqueleto |
| E5 | Prueba del adaptador contra `formato.py` | `anima_web` | Tomás |

E1 a E3 no dependen de `anima_web` y se pueden hacer ya. E4 y E5 esperan al esqueleto de Audrey (`formato.py`, `config.toml`).

---

## 3. Especificación de la API (`temperamento/api.py`)

### 3.1 Funciones públicas

```python
def calentar() -> None:
    """Prepara todo lo necesario (tabla de la réplica 0 y los dos calibradores).
    Idempotente: si ya está preparado, no hace nada. La llama el servidor al arrancar."""

def personas() -> list[int]:
    """Los individuo_id de la partición de prueba, ordenados (500 ids)."""

def predecir_temperamento(individuo_id: int) -> dict:
    """La salida de una persona de prueba (sección 3.3), lista para JSON."""
```

Nombre y forma paralelos a `predecir_rostro(individuo_id)` de Rostro.

### 3.2 Cómo se calcula (sin reimplementar nada)

Todo sale de la réplica 0 del escenario `base`, igual que lo que se exporta en la fase 2:

1. `construir_tabla(semilla=20261019, escenario="base")`: la tabla larga del contrato (20.000 filas).
2. `cal = ConformalCalibrator(niveles=P.NIVELES).fit(df, columnas=("mu", "sigma"))`.
3. `cal_base = ConformalCalibrator(niveles=P.NIVELES).fit(df, columnas=("mu_base", "sigma_base"))`.
4. `iv = cal.predict(df)` e `iv_base = cal_base.predict(df)`: intervalos de las 500 personas de prueba en los seis niveles, del modelo y de cada línea base.
5. Se guarda todo en memoria, indexado por `individuo_id`. Después de `calentar()`, cada consulta es una búsqueda en un diccionario.

**Preparación perezosa y segura para hilos.** Si se llama a `predecir_temperamento` sin haber llamado a `calentar`, la API se calienta sola. Un `threading.Lock` protege la preparación, porque Flask puede atender consultas en paralelo (Voz hace lo mismo con su síntesis).

**Una aclaración importante para la pantalla.** En Temperamento, `sigma` es constante por rasgo (decisión D4 del contrato). Por eso **el ancho del intervalo es el mismo para todas las personas**: lo que cambia entre personas es el centro, no el ancho. No es un error. Conviene que Audrey lo sepa para el texto de la pestaña.

### 3.3 Forma de la salida

La API devuelve la información en una forma cercana al formato común v2, para que el adaptador sea casi un pasamanos. Los valores de abajo son **ilustrativos**, no resultados reales.

```json
{
  "dominio": "temperamento",
  "individuo_id": 1501,
  "particion": "prueba",
  "cobertura_garantizada": true,
  "replica": 0,
  "semilla": 20261019,
  "niveles": [0.50, 0.60, 0.70, 0.80, 0.90, 0.95],
  "nivel_por_omision": 0.90,
  "escala": "puntaje z",
  "rasgos": [
    {
      "rasgo": "E",
      "nombre": "Extraversión",
      "centro": 0.21,
      "valor_real": 0.64,
      "intervalos": {"0.5": [-0.42, 0.84], "0.6": [...], "0.7": [...], "0.8": [...], "0.9": [-1.32, 1.74], "0.95": [...]},
      "ancho": {"0.5": 1.26, "0.6": ..., "0.7": ..., "0.8": ..., "0.9": 3.06, "0.95": ...},
      "ancho_base_intercepto": {"0.9": 3.30, ...},
      "ancho_base_ancestria_sexo_edad": {"0.9": 3.31, ...},
      "nivel_declarado": 0.1406,
      "orden": 1,
      "percentil_centro": 58.3,
      "percentil_valor_real": 73.9
    }
  ]
}
```

Reglas de cada campo:

| Campo | Regla |
|---|---|
| `particion` | Siempre `"prueba"` (el selector solo ofrece prueba) |
| `cobertura_garantizada` | Siempre `true` por la misma razón. Se deja en la salida porque el formato común lo pide |
| `niveles` | Los seis de `P.NIVELES`, en orden |
| `intervalos`, `ancho` | Los seis niveles, del calibrador del modelo. `ancho = hi − lo`. Las claves de nivel son texto generado con `format(nivel, "g")` a partir de `P.NIVELES` (`"0.5"`, `"0.6"`, `"0.7"`, `"0.8"`, `"0.9"`, `"0.95"`), para que coincidan siempre con `formato.py` |
| `ancho_base_*` | Los seis niveles, del calibrador de las líneas base, una clave por línea base, con las mismas claves de texto |
| `nivel_declarado` | h² observado del escenario `base`: E 0,1406 · A 0,0929 · C 0,1008 · N 0,1080 · O 0,1231 |
| `orden` | Por nivel declarado, de mayor a menor: E 1, O 2, N 3, C 4, A 5. Nunca por la réplica 0 |
| `percentil_*` | `100 · Φ(z)`, con Φ la distribución normal estándar. Es el percentil dentro de la población simulada (los rasgos tienen media 0 y varianza 1 por construcción) |
| `nombre` | Extraversión, Amabilidad, Responsabilidad, Neuroticismo, Apertura a la experiencia |
| `rasgos` | Los cinco, en el orden de `orden` |

Los percentiles los pone el adaptador en `extras` del rasgo. La API los calcula para que el adaptador no tenga que saber estadística.

### 3.4 Errores

| Caso | Comportamiento |
|---|---|
| `individuo_id` no es entero | `TypeError` con mensaje claro |
| `individuo_id` fuera de 1 a 2.000 | `ValueError("individuo_id: 2500 fuera de la cohorte (1 a 2.000)")` |
| `individuo_id` de entrenamiento o calibración | `ValueError("individuo_id: 37 no pertenece a la partición de prueba")`. La capa solo calibra intervalos de prueba |
| La capa levanta `ContratoError` | Se propaga tal cual. No se captura ni se corrige |

### 3.5 Rendimiento

- `calentar()`: unos segundos (arma la tabla de 20.000 filas y ajusta dos calibradores). Se mide y se anota en el docstring.
- `predecir_temperamento()` ya calentada: milisegundos.
- No escribe archivos ni imprime nada. Lo que necesite lo calcula en memoria.

### 3.6 Lo que la API NO hace

- No calcula ΔR², cobertura ni CRPS: son resultados del informe, no de la web.
- No usa las columnas oráculo (`mu_oraculo`, `sigma_oraculo`): son solo para diagnóstico.
- No convierte a la escala 24 a 120 del IPIP: no tenemos sus normas.
- No muestra los escenarios `ldsc` ni `pgi`: la web usa solo `base`.

---

## 4. El adaptador en `anima_web` (E4)

Cuando esté el esqueleto:

```python
# anima_web/adaptadores/temperamento.py (esquema)
from temperamento import api   # el módulo se encuentra por la ruta de config.toml

def calentar():
    api.calentar()

def obtener(individuo_id: int) -> dict:
    s = api.predecir_temperamento(individuo_id)
    return {
        # campos del formato común v2, tomados de s
        "replica": s["replica"],
        "semilla": s["semilla"],
        "rasgos": [
            {
                "rasgo": r["rasgo"],
                "nombre": r["nombre"],       # el formato común lo pide por rasgo
                "unidad": s["escala"],       # escala (nivel persona) se copia a unidad por rasgo
                "intervalos": r["intervalos"],
                "extras": {
                    "percentil_centro": r["percentil_centro"],
                    "percentil_valor_real": r["percentil_valor_real"],
                },
            }
            for r in s["rasgos"]
        ],
        "extras": {
            "nota_lineas_base": "En Temperamento las dos líneas base dan casi lo mismo, "
                                "porque el sexo, la edad y la ancestría no tienen efecto simulado.",
        },
    }
```

- `nombre` va en el formato común por rasgo (`"Extraversión"`, etc.).
- `escala` (`"puntaje z"`) se copia a `unidad` en cada rasgo; la API no cambia por esto.
- Los percentiles pasan a `extras` del rasgo.
- `replica` y `semilla` quedan como datos de la corrida.

- Si el módulo no se puede importar, el adaptador lo informa con la convención que defina `anima_web` y la pestaña muestra «módulo no disponible».
- No hace falta una ruta extra `/api/temperamento/<id>/...`: todo entra en el formato común. Si después aparece algo propio (por ejemplo, un gráfico), se agrega.

---

## 5. Tests

### 5.1 En el repo de Temperamento (E2)

| Id | Verifica |
|---|---|
| API-01 | `personas()` devuelve exactamente los 500 ids de prueba de la cohorte 2.0, ordenados |
| API-02 | La salida tiene todas las claves de 3.3 y los cinco rasgos en el orden E, O, N, C, A; las claves de nivel son texto y coinciden con `format(nivel, "g")` |
| API-03 | Los intervalos de la API coinciden exactamente con `intervalos_temperamento.csv` de la réplica 0 (el mismo `lo` y `hi` en los seis niveles) |
| API-04 | Intervalos anidados: al subir el nivel, `lo` no sube y `hi` no baja |
| API-05 | `ancho` es el mismo para todas las personas en cada rasgo y nivel (sigma constante) |
| API-06 | Percentiles entre 0 y 100, y `percentil = 100 · Φ(z)` |
| API-07 | Errores de 3.4: id no entero, fuera de rango y fuera de prueba |
| API-08 | Determinismo: dos llamadas y dos arranques dan la misma salida (`==`) |
| API-09 | Seguridad para hilos: varias llamadas en paralelo sin calentar antes dan la misma salida y preparan una sola vez |
| API-10 | La salida se pasa a JSON sin conversión (`json.dumps` sin error, sin NaN) |
| API-11 | Rendimiento: después de calentar, una consulta tarda menos de 50 ms (umbral orientativo, a confirmar al medir) |

### 5.2 En `anima_web` (E5)

- La salida del adaptador pasa `formato.py`.
- Si el módulo Temperamento no está disponible, la prueba se saltea (`skip`), no falla.
- El workflow `formato` la corre en cada pull request.

---

## 6. Plan de trabajo

1. **Leer el repo** y responder las preguntas para OpenCode de la sección 7.
2. **Esqueleto de `api.py`**: `calentar`, `personas` y la preparación con lock, más API-01, API-08 y API-09.
3. **`predecir_temperamento`**: intervalos, anchos, nivel declarado, orden y percentiles, más API-02 a API-06 y API-10.
4. **Errores** (API-07) y **medición de tiempos** (API-11).
5. **Ejemplo real** de una persona (E3), guardado en `docs/ejemplo_api_temperamento.json` para mandarle a Audrey.
6. **Cuando esté el esqueleto de `anima_web`**: adaptador (E4) y su prueba (E5), en la rama `temperamento`.

---

## 7. Preguntas antes de codificar

**Para OpenCode, con el repo a la vista:**

1. ¿`construir_tabla` y los calibradores se pueden reutilizar tal cual desde `calibrar.py`, o hay que extraer una función común para no duplicar código?
2. ¿Cuánto tarda hoy armar la tabla de la réplica 0 y ajustar los dos calibradores?

**Resueltas por Audrey (11/12, `Respuesta_a_Tomi_formato_API.md`):**

3. Claves de los niveles en `intervalos` y `ancho`: van como texto y se generan con `format(nivel, "g")` a partir de `P.NIVELES`.
4. `nombre` y `escala`: el `nombre` va en el formato común por rasgo; la `escala` se copia a `unidad` por rasgo. La API puede seguir mandando `escala` a nivel persona; lo resuelve el adaptador.
5. Rutas y `data/`: no hace falta mover la carpeta. `config.toml` guarda la ruta a la raíz de cada repo y `anima_web` importa desde ahí.

---

## 8. Estimación de tiempo

| Tarea | Esfuerzo estimado | Depende de |
|---|---|---|
| Leer el repo y resolver la sección 7 | 1 a 2 h | Nada |
| `api.py` con calentamiento, lock y salida completa | 3 a 5 h | Nada |
| Tests API-01 a API-11 | 3 a 4 h | `api.py` |
| Ejemplo real para Audrey | 0,5 h | `api.py` |
| **Subtotal E1 a E3** | **1 a 1,5 días de trabajo** | |
| Adaptador y su prueba (E4, E5) | 3 a 4 h | Esqueleto de `anima_web` y `formato.py` |
| Ajustes al integrar con la página | 2 a 4 h | Esqueleto |
| **Total** | **unos 2 días de trabajo** | |

**Fechas confirmadas (Audrey, 11/12):**

- **`api.py` con sus pruebas: del 9 al 15/12.**
- **Revisión y pruebas completas: del 16 al 18/12.**
- **Ejemplo real de salida: 18/12.**
- **Adaptador de Temperamento y su prueba: del 4 al 9/1**, o el 18 o 19/12 si el esqueleto está antes.
- **Integración con la página: del 11 al 16/1.**
- **Prototipo congelado: 24/1.**

OpenCode debe confirmar o corregir esta estimación después de leer el repo (paso 1 del plan).
