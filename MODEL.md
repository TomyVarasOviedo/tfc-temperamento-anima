# MODEL.md · Módulo Temperamento (Proyecto Anima)

Instrucciones para un agente de codificación. Este archivo describe **qué** hay que construir en el módulo Temperamento, **por qué** cada decisión es así y **cómo** verificar que quedó bien. Leelo completo antes de escribir código.

- Responsable del módulo: Tomás Varas Oviedo.
- Versión de este archivo: 2 (12/11/2026). Reemplaza a la versión 1 del 09/11/2026, que era anterior al contrato de la capa de calibración.
- Documentos que mandan sobre este: «Anima: capa de calibración conformal · Requisitos y contrato · v5.1 · CONGELADO» (12/11/2026) y su versión operativa [`./CONTRACT.md`](./CONTRACT.md).

---

## 0. Reglas para el agente

1. **Jerarquía.** En todo lo que toca la tabla que entra a la capa, la interfaz, los nombres, las réplicas y las exportaciones, mandan el contrato v5.1 y `CONTRACT.md`. Este archivo decide solo lo que el contrato deja afuera: la señal simulada, los h², el predictor y los escenarios de señal. Si encontrás una contradicción, **detenete** y anotala en `temperamento/PENDIENTES.md`. No la resuelvas en silencio para ningún lado.
2. **Leé primero el código real.** Antes de escribir, abrí `anima_spine/predictions.py` (paquete 2.2 o 2.2.1) y confirmá que existen, con estos nombres: `NIVELES`, `LINEAS_BASE`, `DOMINIOS`, `CAMPOS_INTERVALOS`, `CAMPOS_BARRIDO`, `REPLICAS`, `TOLERANCIA_RECUPERACION`, `ContratoError`, `verificar`, `verificar_intervalos`, `verificar_barrido`, `exportar_intervalos`, `exportar_barrido`, `cobertura_promedio`. Buscá también la función que exporta `predicciones_<dominio>.csv` y leé su firma. Abrí `compare.py` y el generador de la cohorte. Si algo falta o tiene otra firma, detenete y avisá. No inventes reemplazos.
3. **No modifiques infraestructura compartida.** No toques `spine.py`, `predictions.py`, `compare.py`, `power_gradiente.py`, `calibracion.py`, `anima_spine/__init__.py`, `cohorte_anima.csv` (cohorte 2.0, huella SHA-256 fija) ni el archivo de pruebas de contrato. No cambies la versión del paquete.
4. **No implementes calibración propia.** La calibración la hace la capa común `anima_spine/calibracion.py`. El módulo **la importa y la llama**, nunca la reescribe. Si la capa todavía no está en el paquete (llega con el 2.3), la fase 2 queda en espera (sección 8).
5. **Los identificadores entre comillas invertidas son exactos.** No se traducen ni cambian de mayúsculas. En particular: `"temperamento"`, `E`, `A`, `C`, `N`, `O`, `"solo intercepto"`, `"ancestria sexo edad"` (sin tilde), `"entrenamiento"`, `"calibracion"` (sin tilde), `"prueba"`.
6. **Todo número del modelo sale de `temperamento/parametros.py`**, con su fuente al lado. Nada de constantes sueltas en el código.
7. **Fallá en voz alta.** Ante una entrada inválida, levantá `ContratoError` (importada así: `from anima_spine.predictions import ContratoError`). No corrijas, imputes, recortes ni descartes nada en silencio.
8. **No ajustes parámetros ni tolerancias para que un resultado coincida** con lo esperado en la sección 12. Reportá la diferencia.

### 0.1 Vocabulario: dos cosas que se llaman parecido

| Término | Qué es | Dónde aparece |
|---|---|---|
| `nivel` | Nivel de cobertura del intervalo: 0,50, 0,60, 0,70, 0,80, 0,90, 0,95 (`P.NIVELES`) | Contrato, capa, barrido de cobertura |
| `escenario` | Cuánta señal genética se simula: `base`, `ldsc`, `pgi` | Solo en este módulo |

**Nunca uses la palabra `nivel` para los escenarios de señal**, ni como variable ni como columna. Es la palabra reservada del contrato.

---

## 1. Qué es este módulo y qué tiene que demostrar

Anima reconstruye rasgos a partir de genotipo y cuantifica la incertidumbre. Tiene tres dominios con señal genética decreciente: Rostro > Voz > Temperamento. El instrumento estadístico es el **ΔR² fuera de muestra** del modelo con genotipo contra una línea base poblacional, y la incertidumbre se verifica con **cobertura empírica** de intervalos conformales (criterio de ±5 pp por rasgo y nivel, sobre el promedio de 20 réplicas).

**Argumento de Temperamento (reformulado en noviembre de 2026): señal chica pero real.** El GWAS de referencia (Schwaba et al., Nature 2026) muestra que las variantes comunes explican entre 4,8 % y 9,3 % de la varianza de cada rasgo, y que esa asociación casi no está confundida por el entorno familiar. El módulo tiene que mostrar:

- que el ΔR² de Temperamento es positivo pero chico (del orden del 11 % en el escenario `base`, contra 23 % de Rostro);
- que con un puntaje poligénico realista (escenario `pgi`, R² de 1 a 4 %) la señal ya no se distingue de cero con 500 personas de prueba. Es un límite de **potencia estadística**, no ausencia de efecto, y así se tiene que reportar;
- que los intervalos calibrados cubren al nivel declarado (criterio de ±5 pp) y son algo más angostos que los de la línea base.

**Instrumento:** IPIP-NEO-120 (Johnson 2014). Se modelan sus **5 dominios**, no las 30 facetas. El genotipo es **simulado**: no hay datos públicos que emparejen genoma y personalidad para los mismos individuos.

**Condición de la hipótesis:** cobertura (±5 pp) y recuperación del ΔR². El **CRPS no forma parte de la condición**: se reporta como diagnóstico sin umbral (decisión del grupo del 12/11/2026).

---

## 2. Alcance

### Dentro
- **Fase 1 (no depende de la capa):** simular la señal sobre la cohorte compartida, ajustar el predictor y las dos líneas base, construir la tabla larga del contrato y la tabla permutada, correr los escenarios de señal y calcular ΔR² con `compare.py`.
- **Fase 2 (cuando la capa esté en `anima_spine` 2.3):** llamar a la capa en las 20 réplicas, exportar intervalos, predicciones y barrido con las funciones de `predictions`, y armar los diagnósticos de la réplica 0.
- Pruebas con pytest para las dos fases.

### Fuera (no implementar)
- La capa de calibración misma (`calibracion.py`), cualquier cálculo de q̂ o de intervalos dentro del módulo.
- Efecto de la ancestría sobre los rasgos: va a trabajo futuro. El puntaje poligénico real rinde mucho menos en ascendencia africana (R² medio 2,5 % EUR contra 0,3 % AFR, tabla S36), pero no se modela.
- Efecto del sexo y de la edad sobre los rasgos (efecto cero, igual que Rostro; decisión D5 del contrato).
- Facetas, simulación ítem por ítem, normas de puntuación en escala 24 a 120.
- Interfaz web, API, capa de LLM.
- Diagnóstico de cobertura por tramo de edad (fuera de la v1 de la capa).

---

## 3. Parámetros (`temperamento/parametros.py`)

### 3.1 Rasgos

`dominio = "temperamento"`. Orden fijo en todo el código: `E, A, C, N, O`. Son los valores exactos de la columna `rasgo` (contrato, sección 4).

| `rasgo` | Dominio IPIP-NEO-120 | Nombre en Schwaba |
|---|---|---|
| `E` | Extraversión | Extraversion |
| `A` | Amabilidad | Agreeableness |
| `C` | Responsabilidad | Conscientiousness |
| `N` | Neuroticismo | Neuroticism |
| `O` | Apertura a la experiencia | Openness to experience |

### 3.2 Confiabilidad del instrumento (α de Cronbach)

Fuente: Johnson, J. A. (2014), Tabla 2, columna «Internet sample (N = 619,150), IPIP 120». Es la única muestra que respondió directamente el inventario de 120 ítems.

```python
ALPHA = {"E": 0.89, "A": 0.86, "C": 0.90, "N": 0.90, "O": 0.81}
```

### 3.3 Heredabilidad latente (sin error de medición)

Fuente: Schwaba et al. (2026), Tabla 1, columna «Disattenuated for measurement instrument error», segundo valor («all», α = 1). Coincide con la tabla suplementaria S21, columna «Meta-regression, internal consistency alpha = 1.0».

```python
H2_LATENTE_BASE = {"E": 0.158, "A": 0.108, "C": 0.112, "N": 0.120, "O": 0.152}
```

### 3.4 Escenarios de señal

Cada escenario fija el **h² observado** (lo que vería el IPIP-NEO-120, con su error de medición). El código lo convierte con `h2_latente[k] = h2_observado[k] / ALPHA[k]`.

| `escenario` | Qué representa | Fuente | E | A | C | N | O |
|---|---|---|---|---|---|---|---|
| `base` | h²_SNP del rasgo medido con el IPIP-NEO-120 | Tabla 1 (α = 1) × α de Johnson | 0,1406 | 0,0929 | 0,1008 | 0,1080 | 0,1231 |
| `ldsc` | h²_SNP de LDSC sobre puntajes observados | Tabla S4, «LDSC h2», EUR-like | 0,0926 | 0,0480 | 0,0713 | 0,0832 | 0,0745 |
| `pgi` | R² que logra hoy un puntaje poligénico real | Tabla S36, «Population», EUR-like, HRS, GSOEP, TEDS, NTR, Add Health | 0,0355 | 0,0094 | 0,0269 | 0,0302 | 0,0302 |

- En `base`, el h² latente es exactamente `H2_LATENTE_BASE`. Guardá en `parametros.py` los valores **de origen** (α, h² latente, LDSC, PGI) y calculá el resto en código. No copies la fila `base` ya multiplicada.
- **El escenario oficial es `base`.** Es el que pasa por la capa en las 20 réplicas y el que se exporta. `ldsc` y `pgi` son análisis de sensibilidad del ΔR² (sección 9).
- El control nulo **no** es un escenario con h² = 0. Con h² = 0 el genotipo vale cero y el ΔR² da cero por construcción, lo que no prueba nada (lección de la Práctica 10). El nulo es la **tabla permutada** del contrato (sección 6.4).

### 3.5 Correlaciones entre los cinco rasgos

Fuente: Schwaba et al. (2026), Figura 1f. Debajo de la diagonal: correlaciones genéticas (LDSC, EUR-like). Arriba: correlaciones fenotípicas meta-analíticas (referencia 32 del paper). Orden `E, A, C, N, O`.

```python
RG = [  # correlación genética
    [ 1.00,  0.16,  0.19, -0.27,  0.22],
    [ 0.16,  1.00,  0.20, -0.36,  0.05],
    [ 0.19,  0.20,  1.00, -0.20, -0.20],
    [-0.27, -0.36, -0.20,  1.00, -0.05],
    [ 0.22,  0.05, -0.20, -0.05,  1.00],
]
RP = [  # correlación fenotípica observada
    [ 1.00,  0.15,  0.16, -0.24,  0.28],
    [ 0.15,  1.00,  0.29, -0.24,  0.14],
    [ 0.16,  0.29,  1.00, -0.29,  0.08],
    [-0.24, -0.24, -0.29,  1.00, -0.08],
    [ 0.28,  0.14,  0.08, -0.08,  1.00],
]
```

Limitación declarada: `RP` viene de un meta-análisis con varios instrumentos, no es específica del IPIP-NEO-120.

### 3.6 Constantes que NO van en `parametros.py`

Estas vienen del paquete y se leen de ahí, nunca se copian: `P.NIVELES`, `P.LINEAS_BASE`, `P.REPLICAS` (20), `P.TOLERANCIA_RECUPERACION` (±0,015 desde el paquete 2.2) y la semilla base de las réplicas, 20261019 (si el paquete la expone como constante, usar esa).

---

## 4. Modelo generativo (la «verdad» simulada)

### 4.1 Esquema

```
cohorte_anima.csv 2.0 (2.000 personas, particiones 1.000 / 500 / 500)   <- NO se modifica
        │
        ▼
genotipo   g ~ N(0, G)                          5 dimensiones, una por rasgo
ambiente   e ~ N(0, Σ_E)                        independiente de g
rasgo latente   t = g + e                       varianza 1 por rasgo
puntaje observado   y_real = √α · t + √(1−α) · ε     ε ~ N(0, I), independiente
        │
        ▼
y_real = lo que "responde" la persona en el IPIP-NEO-120 (escala z)
g      = el puntaje poligénico que ve el predictor
```

### 4.2 Matrices

Sea `h` el vector de h² latente del escenario y `a` el de α.

1. **Correlación latente** (corrige la atenuación de `RP`): `R_lat[i][j] = RP[i][j] / sqrt(a[i] * a[j])` para i ≠ j; diagonal = 1.
2. **Covarianza genética:** `G[i][j] = RG[i][j] * sqrt(h[i] * h[j])`. Diagonal = `h`.
3. **Covarianza ambiental:** `Σ_E = R_lat − G`. Diagonal = `1 − h`.
4. **Chequeo obligatorio:** `G` y `Σ_E` simétricas y definidas positivas (todos los autovalores > 0). Si no, `ContratoError`. **No** las corrijas con proyecciones: eso cambiaría los datos de Schwaba sin avisar.

Valores de control para el escenario `base`:

```
R_lat ≈
[[ 1.000  0.171  0.179 -0.268  0.330]
 [ 0.171  1.000  0.330 -0.273  0.168]
 [ 0.179  0.330  1.000 -0.322  0.094]
 [-0.268 -0.273 -0.322  1.000 -0.094]
 [ 0.330  0.168  0.094 -0.094  1.000]]
autovalores de G   ≈ [0.0695 0.0801 0.1104 0.1690 0.2211]
autovalores de Σ_E ≈ [0.4951 0.5619 0.6952 0.9028 1.6950]
```

### 4.3 Propiedades que resultan (y que hay que verificar)

- `Var(y_real_k) = 1`.
- Confiabilidad: `Var(√α·t) / Var(y_real) = α`.
- `Corr(y_real_i, y_real_j) = RP[i][j]`.
- h² observado: `Corr(g_k, y_real_k)² = α_k · h_k` (la fila del escenario en 3.4).
- **Media y desvío verdaderos dado el genotipo** (sirven como columnas oráculo, sección 5.3):
  - `mu_oraculo_k = √α_k · g_k`
  - `sigma_oraculo_k = sqrt(1 − α_k · h_k)` (igual para todas las personas)

### 4.4 Por qué rasgos correlacionados

Decisión del grupo: los cinco dominios se simulan **correlacionados** porque así se mueven en las personas reales.

Advertencia para quien redacte resultados: la correlación **no** aumenta el ΔR² de cada rasgo. El mejor predictor de `y_real_k` es `g_k`, y los puntajes de los otros cuatro rasgos no agregan información. Como los cinco ΔR² quedan correlacionados entre sí, el intervalo del **promedio de dominio** sale algo más ancho que con rasgos independientes. Es correcto que sea así.

### 4.5 Sexo, edad y subpoblación

Efecto **cero** sobre `g`, `e` y `ε`. Esas columnas de la cohorte se usan solo para la segunda línea base (sección 6.2) y para el diagnóstico por sexo de la capa.

### 4.6 Semillas y réplicas

- Hay **20 réplicas** (`P.REPLICAS`), con semilla `20261019 + r` para r = 0 a 19 (contrato, sección 7.1). Cada réplica regenera los rasgos sobre **la misma cohorte y las mismas particiones**.
- Dentro de cada réplica, derivá flujos independientes con `np.random.SeedSequence(semilla).spawn(...)`: uno para `g`, uno para `e`, uno para `ε` y uno para la permutación. Fijá el orden de los `spawn` y documentalo, para que agregar un paso no cambie los números de los otros.
- Para los escenarios `ldsc` y `pgi`, usá la misma semilla de la réplica y un `spawn` adicional por escenario, documentado.
- La cohorte trae su propia semilla (20261019, que coincide con la base de las réplicas por convención del grupo). No la regeneres.
- Misma semilla ⇒ resultados idénticos bit a bit.

---

## 5. La tabla larga del contrato

Esta tabla es lo que entra a la capa. Se construye **por réplica** y **por escenario**, en memoria, como `pandas.DataFrame`. La capa no acepta otro tipo (contrato v5.1, sección 5.1).

### 5.1 Forma

- Una fila por `individuo_id` × `rasgo` × `linea_base`.
- Las **tres** particiones: 2.000 personas × 5 rasgos × 2 líneas base = **20.000 filas**. La capa valida las filas de `entrenamiento` y las ignora en los cálculos.
- Un solo valor de `dominio`: `"temperamento"`.

### 5.2 Columnas

| Campo | Tipo | Contenido en Temperamento |
|---|---|---|
| `individuo_id` | entero (dtype entero, no float ni texto) | Id de la cohorte 2.0, de 1 a 2.000 |
| `dominio` | str | `"temperamento"` |
| `particion` | str | `"entrenamiento"`, `"calibracion"` o `"prueba"`, copiada de la cohorte |
| `rasgo` | str | `E`, `A`, `C`, `N`, `O` |
| `y_real` | float | Puntaje observado simulado (4.1) |
| `mu` | float | Predicción del modelo con genotipo (6.1) |
| `sigma` | float | Desvío residual del modelo en `entrenamiento`, constante por rasgo (6.1) |
| `linea_base` | str | `"solo intercepto"` o `"ancestria sexo edad"` (de `P.LINEAS_BASE`) |
| `mu_base` | float | Predicción de esa línea base (6.2) |
| `sigma_base` | float | Desvío residual de esa línea base en `entrenamiento`, constante por rasgo (6.2) |
| `mu_oraculo` | float | `√α_k · g_k` (4.3). **Incluir** |
| `sigma_oraculo` | float | `sqrt(1 − α_k · h_k)` (4.3). **Incluir** |
| `sexo` | int 0/1 | De la cohorte, con **0 = mujer y 1 = hombre**. Si la cohorte usa otra codificación, mapeala explícitamente y documentalo; si no podés determinarla, detenete |
| `edad` | numérico | De la cohorte. La capa la reserva y no la usa |

- Las columnas oráculo son opcionales en el contrato, pero Temperamento conoce la verdad y le da a la capa el diagnóstico de RF5 (ancho y CRPS del oráculo). **Nunca** se usan para ajustar nada.
- Cualquier otra columna de la cohorte (`origen`, `muestra_1000g`, subpoblación) puede ir o no: la capa la ignora. Para la segunda línea base, la subpoblación se toma de la cohorte, no de la tabla.

### 5.3 Reglas que la tabla DEBE cumplir

Son las invariantes 1 a 6 del contrato (sección 5.4) más los chequeos V1 a V12 que hace la capa:

1. `mu` y `sigma` de `calibracion` y `prueba` vienen de un modelo ajustado **solo** con filas de `entrenamiento`.
2. `sigma` no usa el `y_real` de la fila que predice.
3. `mu_base` y `sigma_base` están sobre las mismas filas y la misma partición que `mu` y `sigma`, para cada línea base.
4. Sin NaN ni infinitos. `sigma > 0`, `sigma_base > 0`, `sigma_oraculo > 0`.
5. Los `individuo_id` son los de la cohorte 2.0, iguales en los tres dominios.
6. Una sola fila por (`individuo_id`, `rasgo`, `linea_base`), y cada (`individuo_id`, `rasgo`) tiene exactamente las dos líneas base.
7. **V10:** `mu`, `sigma`, `y_real`, `particion`, `mu_oraculo`, `sigma_oraculo` y `sexo` son **exactamente iguales** (sin tolerancia) en las dos filas de línea base de cada (`individuo_id`, `rasgo`). Construí la tabla calculando esos valores una vez y duplicando la fila, no recalculándolos por línea base.

Antes de pasar la tabla a la capa, validala con `P.verificar` (o la función de validación del paquete que corresponda, según su firma real).

---

## 6. Modelos

Todos los ajustes usan **solo** `particion == "entrenamiento"` (1.000 personas). Se ajusta cada rasgo por separado.

### 6.1 Modelo con genotipo (`mu`, `sigma`)

- Entrada: `g_k`, el puntaje genético del propio rasgo.
- Regresión lineal por mínimos cuadrados con intercepto: `y_real_k ~ 1 + g_k`.
- `mu`: predicción para todas las personas de la cohorte.
- `sigma`: desvío estándar de los residuos de entrenamiento, con `ddof = 2` (intercepto y pendiente). Un único valor por rasgo, igual para todas las personas (decisión D4 del contrato: Temperamento usa sigma constante por rasgo).

Es el **camino B** del grupo, el mismo de Rostro y `compare.py`: el modelo usa solo el genotipo y se compara contra cada línea base por separado. **No** uses como resultado principal el modelo anidado (línea base + genotipo).

> **Confirmado por Tomás (12/11/2026):** la tabla de columnas del contrato v5.1 (sección 5.2) describe `mu` como «predicción con genotipo y covariables», pero Temperamento usa el camino B (solo genotipo), igual que `compare.py` y Rostro. Con efecto cero de sexo, edad y ancestría la diferencia es de milésimas. Tomás lo aclara con el grupo. Si de todos modos encontrás en `predictions.py` o `compare.py` algo que exija covariables en `mu`, detenete y anotalo en `PENDIENTES.md`.

### 6.2 Líneas base (`mu_base`, `sigma_base`)

Una por cada valor de `P.LINEAS_BASE`:

1. **`"solo intercepto"`:** `mu_base` = media de `y_real_k` en entrenamiento. `sigma_base` = desvío estándar de `y_real_k` en entrenamiento, con `ddof = 1`.
2. **`"ancestria sexo edad"`:** regresión lineal `y_real_k ~ 1 + sexo + edad + subpoblación`, con la subpoblación como variables indicadoras (una categoría de referencia, documentada). `sigma_base` = desvío de los residuos de entrenamiento, con `ddof` = cantidad de parámetros ajustados.

Como el efecto declarado es cero, `"ancestria sexo edad"` sale casi igual a `"solo intercepto"` y su R² fuera de muestra **puede dar levemente negativo** (Rostro obtuvo ≈ −0,008 con la misma cohorte). Es lo esperado (decisión D5). **No** lo recortes ni lo corrijas.

### 6.3 Construcción de la tabla

Para cada persona y rasgo: calcular una vez `y_real`, `mu`, `sigma`, `mu_oraculo`, `sigma_oraculo`, `sexo`, `edad`, `particion`. Después generar dos filas, una por línea base, que solo difieren en `linea_base`, `mu_base` y `sigma_base`.

### 6.4 Tabla permutada (control de permutación, RF6)

El contrato exige una tabla con **el mismo contrato** donde `mu` y `sigma` vienen del puntaje poligénico permutado.

1. Tomar las filas de `entrenamiento` y permutar los vectores `g` **de los 5 rasgos juntos** entre esas personas (la misma permutación para los 5, así se conserva su correlación interna). Usar el flujo de permutación de la réplica (4.6).
2. Ajustar 6.1 sobre esos pares permutados.
3. Calcular `mu` y `sigma` para todas las personas aplicando ese modelo a su `g` **real**. En `calibracion` y `prueba` no se permuta nada.
4. **Quedan idénticas a la tabla original:** `individuo_id`, `dominio`, `particion`, `rasgo`, `y_real`, `linea_base`, `mu_base`, `sigma_base`, `mu_oraculo`, `sigma_oraculo`, `sexo`, `edad`. Solo cambian `mu` y `sigma`.

El ΔR² de esta tabla debe dar ≈ 0. Eso lo verifica el módulo, no la capa (RF6).

---

## 7. Réplicas

- Escenario `base`: 20 réplicas, `r = 0..19`, semilla `20261019 + r`. En cada una se construye la tabla (sección 5) y, en la fase 2, se llama a la capa.
- En la réplica 0 se construye además la tabla permutada.
- Escenarios `ldsc` y `pgi`: las mismas 20 réplicas, **solo para el ΔR²** (sección 9). No pasan por la capa ni se exportan como intervalos.

---

## 8. Conexión con la capa (fase 2)

**Requisito:** `anima_spine` 2.3, que trae `anima_spine/calibracion.py`. Comprobalo así:

```python
try:
    from anima_spine.calibracion import (
        ConformalCalibrator, coverage_report, control_permutacion,
    )
except ImportError:
    # La capa todavía no está en el paquete: la fase 2 queda en espera.
    # No escribir una calibración propia. Marcar los tests de fase 2 como skip.
    ...
```

Si la capa no está, la fase 1 se entrega igual y los tests de la fase 2 salen como `skip`, no como error.

### 8.1 Flujo (sigue `CONTRACT.md`, sección 7.7)

```python
import pandas as pd
from anima_spine import predictions as P
from anima_spine.predictions import ContratoError
from anima_spine.calibracion import ConformalCalibrator, coverage_report, control_permutacion

bars = []
for r in range(P.REPLICAS):
    s = 20261019 + r
    df = construir_tabla(semilla=s, escenario="base")          # sección 5
    cal = ConformalCalibrator(niveles=P.NIVELES).fit(df, columnas=("mu", "sigma"))
    iv = cal.predict(df)
    bars.append(cal.contar(df, iv, replica=r, semilla=s))
    if r == 0:
        cal_base = ConformalCalibrator(niveles=P.NIVELES).fit(df, columnas=("mu_base", "sigma_base"))
        rep = coverage_report(df, cal, cal_base)                # diagnóstico, no se exporta
        ctl = control_permutacion(construir_tabla_permutada(semilla=s), cal_base)
        P.exportar_intervalos(iv.to_dict("records"), dominio="temperamento")
        # exportar predicciones_temperamento.csv con la función del paquete (ver 10)

barrido = pd.concat(bars, ignore_index=True)
P.exportar_barrido(barrido.to_dict("records"), dominio="temperamento")
cobertura = P.cobertura_promedio(barrido.to_dict("records"))    # cobertura de registro
```

### 8.2 Reglas

- El módulo **no** filtra una línea base antes de llamar a `fit`: la capa ya usa una fila por persona (n = 500). El módulo le pasa la tabla completa.
- La cobertura que va al informe y se evalúa contra ±5 pp es **`P.cobertura_promedio(barrido)`** sobre las 20 réplicas. La de `coverage_report` es solo de la réplica 0 y es diagnóstico.
- De `control_permutacion` se informan las dos tablas: `por_rasgo` (5 rasgos × 6 niveles, sin bandera) y `por_nivel` (6 banderas, `pasa` si `0.95 <= cociente_medio <= 1.05`). Para Temperamento, `n_rasgos == 5`.
- El CRPS de `coverage_report["crps"]` se informa **sin umbral**. No es criterio de nada.
- El parámetro se llama siempre `nivel`. El nombre `alfa` no aparece.
- Si la capa levanta `ContratoError`, el error está en la tabla del módulo: corregí la construcción de la tabla, nunca la capa.

---

## 9. ΔR² y escenarios de señal

- Se calcula con `compare.py` sobre `mu` y `mu_base` de la partición `prueba`, con los mismos parámetros que Rostro: 2.000 remuestreos bootstrap, semilla 0, `colas = 1`.
- Se reporta contra las **dos** líneas base, por rasgo y promedio del dominio (promedio simple de los 5 rasgos).
- Desde el paquete 2.1, `compare.py` trae el **ΔR² parcial**. Usá el del paquete. No lo recalcules aparte.
- Criterio de recuperación: el ΔR² parcial debe quedar dentro de `P.TOLERANCIA_RECUPERACION` (±0,015 en el paquete 2.2) del h² observado del escenario. Leé la constante del paquete, no la copies. Este criterio está fuera del contrato de la capa.
- Para el control de permutación, el módulo verifica que el ΔR² de la tabla permutada contra las dos líneas base sea ≈ 0 (que el intervalo bootstrap incluya el cero).
- No mezclar en una misma tabla ΔR² del camino A (anidado) y del camino B sin rotularlos. Por defecto, solo camino B.
- En el escenario `ESCENARIO_EQUIVALENCIA` se evalúa además el criterio de equivalencia con δ (sección 14). Agregar al archivo de ΔR² por escenario las columnas `limite_superior` (por rasgo) y `limite_superior_dominio` / `pasa_equivalencia_dominio` (decisión del dominio), vacías en los demás escenarios. [2026-12-09]

---

## 10. Salidas

Todas se escriben con las funciones de `anima_spine.predictions`, con `dominio="temperamento"`, en `entrega/` (o el directorio que use el repo, como en Rostro). No escribas CSV del contrato a mano.

| Archivo | Cómo se genera | Fase | En git |
|---|---|---|---|
| `intervalos_temperamento.csv` (o el nombre que fije el paquete) | `P.exportar_intervalos(iv, dominio="temperamento")`, réplica 0, escenario `base` | 2 | según la convención de Rostro |
| `predicciones_temperamento.csv` | Función del paquete para predicciones. Partición `prueba`. Si lleva `lo`/`hi` al 90 %, **se toman de `iv[iv.nivel == 0.90]`**, nunca de un cálculo aparte (`verificar_intervalos` exige que coincidan) | 2 (1 si el exportador no pide intervalos) | no |
| `barrido_temperamento.csv` | `P.exportar_barrido(barrido, dominio="temperamento")`, columnas `P.CAMPOS_BARRIDO`, 20 réplicas × 5 rasgos × 6 niveles = 600 filas | 2 | sí |
| `deltar2_escenarios_temperamento.csv` | Propio del módulo: ΔR² total y parcial por réplica, rasgo, línea base y escenario (20 × 5 × 2 × 3 = 600 filas) + tabla permutada de la réplica 0. En equivalencia lleva además `limite_superior` por rasgo y `limite_superior_dominio` / `pasa_equivalencia_dominio` para la decisión del dominio. [2026-12-09] | 1 | sí |
| `LEEME.md` | Versión de `anima_spine`, huella SHA-256 de la cohorte, fecha, semillas, comando para regenerar | 1 | sí |

- `barrido_temperamento.csv` es el **barrido de cobertura del contrato**. El de ΔR² por escenario lleva otro nombre para no pisarlo.
- Los diagnósticos de la réplica 0 (`coverage_report`, `control_permutacion`) van al informe. El contrato no exige exportarlos. Si se guardan, que sea con un nombre que no choque con los del paquete.

---

## 11. Estructura sugerida

Adaptala a la convención del repo (mirá cómo lo hace Rostro).

```
temperamento/
  __init__.py
  parametros.py     # sección 3, con fuente de cada número
  matrices.py       # 4.2 + chequeo de definida positiva
  simulacion.py     # 4: g, e, ε, y_real, oráculo, por réplica y escenario
  modelos.py        # 6: genotipo, dos líneas base, tabla permutada
  tabla.py          # 5: arma el DataFrame del contrato (construir_tabla, construir_tabla_permutada)
  deltar2.py        # 9: ΔR² con compare.py en los tres escenarios
  calibrar.py       # 8: fase 2, llama a la capa (skip si no hay 2.3)
  exportar.py       # 10
  PENDIENTES.md     # dudas que no se pudieron resolver con el repo
tests/temperamento/
  test_*.py
```

Puntos de entrada, por ejemplo `python -m temperamento.deltar2` (fase 1) y `python -m temperamento.calibrar` (fase 2). pandas y scipy se pueden usar dentro del módulo. Si el repo tiene `requirements.txt`, agregalos ahí.

---

## 12. Pruebas (pytest)

Cada test lleva su id en el nombre, por ejemplo `test_TM05_v10_dos_lineas_base`.

### 12.1 Simulación (fase 1)
- **TM-01** `G` y `Σ_E` simétricas y definidas positivas en los 3 escenarios. En `base`, autovalores como en 4.2 (tolerancia 1e-3).
- **TM-02** Si se altera `RG` para que `Σ_E` no sea definida positiva, se levanta `ContratoError` (no se corrige en silencio).
- Con N grande (por ejemplo 200.000 personas sintéticas, sin pasar por la cohorte):
  - **TM-03** `Var(y_real_k)` = 1 ± 0,01.
  - **TM-04** `Corr(y_real_i, y_real_j)` = `RP[i][j]` ± 0,01; `Corr(g_i, g_j)` = `RG[i][j]` ± 0,02.
  - **TM-05** `Corr(g_k, y_real_k)²` = α_k · h_k ± 0,005 en cada escenario.
  - **TM-06** Confiabilidad: correlación entre dos «aplicaciones» del test (mismo `t`, distinto `ε`) = α_k ± 0,01.
  - **TM-07** Oráculo: `mean(y_real − mu_oraculo)` ≈ 0 y `std(y_real − mu_oraculo)` = `sigma_oraculo` ± 0,005.

### 12.2 Tabla del contrato (fase 1)
- **TM-08** Es un `pandas.DataFrame` con 20.000 filas, `dominio` único `"temperamento"`, rasgos exactamente `E, A, C, N, O`, líneas base exactamente las de `P.LINEAS_BASE`.
- **TM-09** `individuo_id` tiene dtype entero y coincide con los ids de la cohorte 2.0. `particion` coincide con la cohorte.
- **TM-10** Clave (`individuo_id`, `rasgo`, `linea_base`) única, y cada (`individuo_id`, `rasgo`) tiene las dos líneas base.
- **TM-11** V10: `mu`, `sigma`, `y_real`, `particion`, `mu_oraculo`, `sigma_oraculo` y `sexo` exactamente iguales (`==`, sin tolerancia) entre las dos líneas base.
- **TM-12** Sin NaN ni infinitos; `sigma`, `sigma_base` y `sigma_oraculo` > 0; `sexo` en {0, 1}.
- **TM-13** Sin fuga: alterar los `y_real` de `calibracion` y `prueba` no cambia ningún `mu`, `sigma`, `mu_base` ni `sigma_base`.
- **TM-14** `sigma` es constante por rasgo; `sigma_base` es constante por rasgo y línea base.
- **TM-15** Tabla permutada: misma forma, y las columnas listadas en 6.4 (paso 4) son idénticas a las de la tabla original. Solo cambian `mu` y `sigma`.
- **TM-16** La tabla pasa `P.verificar` (según su firma real) y el archivo de pruebas de contrato del repo pasa sin modificarlo.
- **TM-17** La cohorte no se modifica: huella SHA-256 igual antes y después.

### 12.3 Reproducibilidad
- **TM-18** Misma semilla ⇒ tabla idéntica (`DataFrame.equals`). Semillas `20261019 + r` distintas ⇒ `g` distinto.
- **TM-19** Agregar un escenario no cambia los números del escenario `base` (flujos de `spawn` separados).

### 12.4 Conexión con la capa (fase 2, `skip` si no hay paquete 2.3)
- **TM-20** `fit`, `predict`, `contar`, `coverage_report` y `control_permutacion` corren sobre la tabla sin levantar `ContratoError`.
- **TM-21** `cal.qhat_.n == 500` para todo rasgo y nivel.
- **TM-22** `iv` tiene exactamente `P.CAMPOS_INTERVALOS` y el barrido `P.CAMPOS_BARRIDO`; pasan `P.verificar_intervalos` y `P.verificar_barrido`.
- **TM-23** El `lo`/`hi` al 90 % de las predicciones exportadas coincide exactamente con `iv[iv.nivel == 0.90]`.
- **TM-24** `control_permutacion(...)["por_nivel"]` tiene 6 filas con `n_rasgos == 5`.

---

## 13. Resultados esperados (van al informe, no son pasa/no pasa estrictos)

### 13.1 ΔR² (promedio de 20 réplicas, `prueba`, contra `"solo intercepto"`)

| `escenario` | ΔR² esperado por rasgo | Promedio de dominio |
|---|---|---|
| `base` | ≈ fila de 3.4 (0,09 a 0,14) | ≈ 0,113 |
| `ldsc` | ≈ 0,05 a 0,09 | ≈ 0,074 |
| `pgi` | ≈ 0,01 a 0,04 | ≈ 0,026 |
| tabla permutada | ≈ 0 | ≈ 0 |

- Contra `"ancestria sexo edad"`, el ΔR² debería quedar unas milésimas **por encima** del de `"solo intercepto"`, por el R² negativo de esa línea base. Si la diferencia supera ~0,01, revisar.
- Con 500 personas de prueba, el error estándar del R² de un rasgo en una réplica es ≈ 0,014 cuando R² = 0,025 y ≈ 0,025 a 0,03 cuando R² ≈ 0,10 a 0,14. En `pgi` es esperable que el intervalo de un rasgo individual incluya el cero. Ese **es** el resultado de «señal chica».
- Tolerancia de recuperación (`P.TOLERANCIA_RECUPERACION`, ±0,015): en `pgi`, el rasgo `A` tiene 0,0094, así que la tolerancia es mayor que el valor. Reportarlo tal cual, sin cambiar el criterio después de ver los resultados.

### 13.2 Calibración (fase 2, escenario `base`)

- El modelo está bien especificado (normal, homocedástico), así que se espera cobertura cerca del nominal en los 6 niveles y `qhat_sobre_z` ≈ 1.
- Ancho del intervalo: el del modelo debería ser más angosto que el de la línea base en un factor ≈ `sqrt(1 − h²_obs)`: ≈ 0,927 para `E`, ≈ 0,952 para `A`. Es una mejora chica, coherente con «señal chica».
- [2026-12-09] Medición sobre 20 réplicas, nivel 0,90, cociente `ancho_medio / ancho_solo_intercepto` (media ± error estándar, IC 95 % t): E 0,912 ± 0,007 [0,897; 0,926]; A 0,950 ± 0,006; C 0,945 ± 0,006; N 0,947 ± 0,008; O 0,940 ± 0,007. El objetivo de E (0,927) queda apenas por encima del IC; se reporta sin ajustar parámetros ni tolerancias. Diagnóstico reproducible con `temperamento/anchos.py`.
- Ancho del oráculo ≈ ancho del modelo (el modelo estima solo dos parámetros con 1.000 personas).
- Control de permutación: `cociente_medio` cerca de 0,997 en los 6 niveles (contrato, 6.7), dentro de [0,95; 1,05].
- Cobertura por sexo: parecida en los dos grupos, porque el error no depende del sexo. Es diagnóstico, sin garantía.

---

## 14. Margen δ de Temperamento: criterio de equivalencia

Decisión del grupo (propuesta de Diego, aceptada por Tomás el 12/11/2026).

### 14.1 Qué es

δ es el margen del **criterio de ausencia de efecto** (prueba de equivalencia): se declara que el aporte del genotipo es despreciable si el ΔR² es, con confianza, **menor que δ**.

```python
DELTA = 0.0225                    # 2,25 % de varianza explicada
ESCENARIO_EQUIVALENCIA = "ldsc"   # el "segundo nivel declarado" de Temperamento
```

- **No se aplica en el escenario `base`.**
- **Se aplica solo en el segundo nivel declarado, con δ = 2,25 %.** En este archivo, el segundo nivel declarado de Temperamento es el escenario `ldsc` (sección 3.4). Si Tomás confirma otro escenario, se cambia solo `ESCENARIO_EQUIVALENCIA`.
- δ está fuera del contrato de la capa: no cambia nada de la calibración.

### 14.2 Cómo se evalúa

- Sobre el ΔR² **parcial** de `compare.py`, en la partición `prueba`.
- Unidad de decisión: el **promedio del dominio** (promedio simple de los 5 rasgos), igual que el contraste entre dominios. Los resultados por rasgo se informan completos, sin bandera.
- Contra las **dos** líneas base, cada una por separado.
- Prueba de una cola: `pasa_equivalencia_dominio = limite_superior_dominio < DELTA`, donde `limite_superior_dominio` es el percentil 95 del bootstrap pareado del promedio de los cinco ΔR² parciales (2.000 remuestreos, semilla 0, `colas = 1`). El `limite_superior` por rasgo se informa como diagnóstico, sin bandera. [2026-12-09]
- Se informa en las 20 réplicas: cuántas pasan y el promedio del límite superior.
- La regla se fija **antes** de ver los resultados y no se ajusta después.

### 14.3 Resultado esperado: el criterio NO va a pasar

Simulación previa (200 réplicas con el diseño de este archivo: 1.000 de entrenamiento, 500 de prueba, 1.000 remuestreos), proporción de réplicas en que el límite superior queda por debajo de δ = 0,0225:

| Escenario | ΔR² verdadero, promedio de dominio | Pasa el dominio | Por rasgo (E, A, C, N, O) |
|---|---|---|---|
| `base` | 0,113 | 0 % | 0, 0, 0, 0, 0 % |
| `ldsc` | 0,074 | **0 %** | 0, 0, 0, 0, 0 % |
| `pgi` | 0,026 | 2 % | 0, 53, 6, 2, 4 % |

Con los parámetros de Schwaba, el ΔR² verdadero de `ldsc` (0,074) es más de tres veces δ, así que la equivalencia **no se puede declarar**. No es una falla del código: es lo que implica una señal de ese tamaño. Si el resultado sale así, el agente lo reporta tal cual. **No** cambia δ, el escenario ni la unidad de decisión para que pase.

> **Para Tomás (a discutir con el grupo):** δ = 2,25 % es la mitad del segundo nivel declarado de Rostro (4,5 %), y encaja con el argumento anterior de «sin señal». Con el argumento actual de «señal chica pero real», que el criterio de ausencia de efecto falle es coherente con la hipótesis, pero entonces no funciona como prueba de ausencia. Conviene decidir antes de correrlo si se reporta como «Temperamento no es despreciable» o si cambia el escenario o el δ.

---

## 15. Limitaciones a documentar (en `LEEME.md` o en el informe)

1. Genotipo simulado como un puntaje genético por rasgo, no variante por variante.
2. Las correlaciones fenotípicas de la Fig. 1f no son específicas del IPIP-NEO-120.
3. En el IPIP, Amabilidad es genéticamente poco limpia: carga 0,49 en Extraversión y 0,51 en Amabilidad (Schwaba, tabla S22).
4. Parámetros de cohortes de ascendencia europea (EUR-like). No se modela la pérdida de rendimiento en otras ascendencias.
5. Efecto cero de sexo y edad, aunque fenotípicamente existen diferencias en los Cinco Grandes.
6. Los α de Johnson vienen de una muestra de internet, mayormente angloparlante.
7. La calibración garantiza solo cobertura marginal. Por subgrupo hay diagnósticos, no garantía (decisión D7).
8. Las réplicas regeneran los rasgos sobre la misma cohorte: miden la maquinaria sobre esta cohorte, no sobre poblaciones independientes (contrato, 7.5).

---

## 16. Referencias

- Schwaba, T. et al. (2026). *Robust inference and correlates from genetic associations with personality*. Nature. https://doi.org/10.1038/s41586-026-10992-9. Tabla 1, Figura 1f, tablas suplementarias S4, S21, S22, S36.
- Johnson, J. A. (2014). *Measuring thirty facets of the Five Factor Model with a 120-item public domain inventory: Development of the IPIP-NEO-120*. Journal of Research in Personality, 51, 78-89. Tabla 2.
- «Anima: capa de calibración conformal · Requisitos y contrato · v5.1 · CONGELADO» (12/11/2026) y `CONTRACT.md`.
- Nota de Audrey al grupo (09/11/2026): ΔR² por camino B, R² negativo de la segunda línea base, formato de `entrega/`.
