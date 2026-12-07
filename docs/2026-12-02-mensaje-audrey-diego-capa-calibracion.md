# Cambio en la capa de calibración: corregido el modo base de `predict`

Hola Audrey, Diego:

Detectamos y corregimos un bug en `anima_spine/calibracion.py` que afecta solo a los diagnósticos que usan el calibrador de líneas base. Les paso el detalle y qué conviene que corran en sus módulos.

## Qué cambió

- `ConformalCalibrator.fit` ahora guarda las columnas con las que se ajustó (`_columnas`).
- `ConformalCalibrator.predict` calcula `lo` y `hi` con esas columnas:
  - modo base: `mu_base` y `sigma_base` (antes usaba `mu` y `sigma`);
  - modo modelo: `mu` y `sigma`, sin cambios.
- Fecha: 2026-12-02. Autorizado por Tomás. La versión del paquete sigue en 2.2.
- Regresión agregada: `test_regresion_P001_modo_base_usa_mu_base`.

## Qué no cambia

- `intervalos_*`, `predicciones_*`, `barrido_*` y ΔR² usan el modo modelo.
- En Temperamento verificamos que esos archivos quedaron byte a byte idénticos antes y después.
- Tests del paquete: 121 passed. Contrato compartido: 20 passed.

## Qué sí cambia

- `coverage_report`: `ancho_solo_intercepto` y `ancho_ancestria_sexo_edad` ahora usan `mu_base` y `sigma_base`.
- `control_permutacion`: `ancho_base` y el `cociente` usan el ancho correcto de la línea base.
- Es solo el diagnóstico de la réplica 0; no es un archivo exportado del contrato.

## Magnitud esperada en sus módulos

Con los `predicciones_*` actuales:

- **Rostro:** `sigma_base/sigma` medio ≈ 1.035 (rango 1.000–1.072).
- **Voz:** `sigma_base/sigma` medio ≈ 1.272 (rango 0.990–1.543).

El ancho base corregido será mayor, sobre todo en Voz. Además, el intervalo base queda centrado en `mu_base`, no en `mu`.

## Qué necesitamos que prueben

1. Actualizar `anima_spine/calibracion.py` y correr su pipeline de réplica 0.
2. Verificar que `intervalos`, `predicciones`, `barrido` y ΔR² no cambiaron. Ideal: comparar byte a byte contra una copia previa. Si cambian, avisar antes de tocar nada más.
3. Revisar `coverage_report`:
   - `ancho_solo_intercepto` y `ancho_ancestria_sexo_edad` deben cumplir `hi - lo = 2 · qhat · sigma_base`.
   - `cobertura` debe seguir coincidiendo exactamente con `dentro / n` del `contar` de réplica 0 (T11).
4. Revisar `control_permutacion`:
   - `por_nivel["pasa"]` debe seguir en `[0.95, 1.05]` en los 6 niveles.
   - Reportar `cociente_medio` antes y después.
5. Correr:

   ```bash
   uv run pytest -q
   uv run pytest tests/anima_spine/test_contrato_compartido.py -q
   ```

6. Si tienen números de anchos o de RF6 en informes o entregables, actualizarlos.

## Qué nos devuelven

- Antes/después de `coverage_report` y `control_permutacion` de la réplica 0.
- Confirmación de si los exportados cambiaron o no.
- Resultado de los tests y cualquier diferencia inesperada.

Cualquier cosa, escriban a Tomás. Gracias.
