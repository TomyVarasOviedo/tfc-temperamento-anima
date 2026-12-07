# Minuta: workflows de CI con GitHub Actions

| Campo | Valor |
|-------|-------|
| Fecha | 2026-12-07 |
| Tema | ci-workflows |
| Lenguajes | YAML, Python 3.11 |
| Frameworks/Libs | pytest, uv, GitHub Actions |
| Herramientas | actions/checkout@v4, astral-sh/setup-uv@v6, dorny/paths-filter@v3, actions/upload-artifact@v4 |
| Versiones clave | Python 3.11, anima_spine 2.2, cohorte 2.0 |
| Estado final | exito; falta activar branch protection y commitear |

## Contexto
Se implementaron cuatro workflows en `.github/workflows/` para detectar roturas de las capas (spine, calibración, Temperamento) y garantizar que la simulación se pueda ejecutar en cada PR o push. Se descartaron ruff, Dependabot, CODEOWNERS y plantilla de PR por pedido del responsable.

## Decisiones
- Solo se ejecuta el trabajo pesado cuando cambia código: filtro positivo con `dorny/paths-filter` sobre `**/*.py`, `pyproject.toml`, `uv.lock`, `.python-version`, `data/**`, `tests/**`, `.github/workflows/**`.
- Un único job por workflow en lugar de `gate` + job condicionado: el check obligatorio siempre reporta (verde si solo hay docs) y no deja PRs bloqueados.
- Checks obligatorios: `tests`, `contrato`, `reproducibilidad`; `simulacion` queda informativo.
- Sin cron: `simulacion` corre solo en `pull_request`, `push` a `main` y `workflow_dispatch`.
- `uv sync --locked` para respetar `uv.lock` y evitar el desvío de numpy documentado en P-007.

## Complicaciones y soluciones
- **Problema**: un `paths:` puro en workflows obligatorios deja el PR de solo docs esperando un check que nunca se dispara.
  **Solución**: un job que siempre corre, con `dorny/paths-filter` como primer paso y pasos pesados condicionados por `if`.
- **Problema**: `dorny/paths-filter` no tiene base en `workflow_dispatch`.
  **Solución**: el paso de filtro se omite en dispatch y los pasos pesados corren siempre por `github.event_name == 'workflow_dispatch'`.
- **Problema**: los tests de contrato saltean dominios si faltan sus CSV.
  **Solución**: `contrato.yml` genera demo + `calibrar` + `deltar2` antes de correr `test_contrato_compartido.py`.

## Cambios realizados
- `.github/workflows/ci.yml`: `uv sync --locked` y `pytest -q`.
- `.github/workflows/contrato.yml`: genera salidas de los tres dominios, corre el contrato y sube `outputs/` como artifact.
- `.github/workflows/reproducibilidad.yml`: dos corridas de `calibrar`/`deltar2` y `diff` de `sha256sum`.
- `.github/workflows/simulacion.yml`: demo + módulos, verifica las 13 salidas esperadas y sube `outputs/` como artifact.

## Pendientes
- Commitear `.github/` y pushear a `main`.
- Configurar branch protection en `main` con checks obligatorios `tests`, `contrato`, `reproducibilidad`.
- Verificar en la pestaña Actions un PR de solo docs (debe quedar verde sin trabajo pesado) y uno con código.

## Notas tecnicas
- Verificado localmente: `uv run pytest -q` -> 130 passed; dos corridas de `calibrar` + `deltar2` -> hashes idénticos; las 13 salidas existen.
- `calibrar` tarda ~5.6 s y `deltar2` ~6.7 s por corrida en local.
- El filtro de código cubre `docs/`, `*.md`, `outputs/` y otros archivos como no-código.
- `simulacion.yml` solo se ejecuta desde la rama por defecto tras mergear.
