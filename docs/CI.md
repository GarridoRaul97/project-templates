# Cómo funciona el CI

Cada plantilla tiene un workflow **reusable** que el proyecto invoca desde su
propio `ci.yml`. Así la lógica vive en un sitio y los proyectos solo fijan la
versión.

```text
proyecto/.github/workflows/ci.yml
   └── uses: GarridoRaul97/project-templates/.github/workflows/reusable-laravel.yml@v0.1.3
             ├── checkout del proyecto
             ├── checkout de la plantilla en .template/
             └── validar + tests + build
```

## Qué ejecuta

| Plantilla | Validación | Tests | Build |
|---|---|---|---|
| astro | manifiesto + invariantes | tests de la plantilla | `npm ci`, `build`, `build:verify`, imagen |
| angular-fastapi | manifiesto + invariantes + `compileall` | tests de la plantilla | imagen |
| laravel | manifiesto | `php artisan test` | assets + imagen |
| odoo | manifiesto + `repos.yaml` | locks de referencias | — |

Ninguno despliega. Tampoco publica imágenes: solo comprueba que se construyen.

## Sin token

`project-templates` es público, así que el checkout de la plantilla usa el
`GITHUB_TOKEN` del proyecto. No hay que configurar ningún secreto.

Si algún día el repositorio pasara a privado, habría que crear un **fine-grained
token** (Repository access: solo `project-templates`; Permission: **Contents:
Read-only**), guardarlo como secret `TEMPLATE_TOKEN` en cada proyecto y pasarlo
en el bloque `secrets` del `ci.yml`. El workflow ya lo acepta como opcional.

## Versión de la plantilla

El ref aparece dos veces y deben coincidir:

```yaml
uses: GarridoRaul97/project-templates/.github/workflows/reusable-laravel.yml@v0.1.3
with:
  template_ref: v0.1.3
```

`uses` exige un literal: GitHub no permite expresiones ahí.

## Variables opcionales

| Variable | Efecto |
|---|---|
| `TEMPLATE_REPOSITORY` | Owner/repo de la plantilla, si no es el de por defecto. |
| `PROD_RUNNER_TAG` | Etiqueta informativa usada por los invariantes. |
| `REPOS_CONFIG` | Ruta de `repos.yaml` en Odoo (por defecto `odoo/repos.yaml`). |
| `BACKEND_DIR`, `DOCKERFILE`, `BUILD_CONTEXT`, `PACKAGE_JSON` | Rutas en angular-fastapi. |

Los inputs del workflow permiten además cambiar `runner` (etiquetas JSON),
`node_version`, `php_version`, `python_version` y los flags `build_image`,
`run_tests`, `check_locks`.

## Runners

Por defecto `["ubuntu-latest"]`. Para usar un runner propio:

```yaml
with:
  runner: '["self-hosted","linux"]'
```

## CI del monorepo

`.github/workflows/validate.yml` se ejecuta en cada PR a este repositorio:

- `bash -n` sobre todos los scripts.
- Unittest de la plantilla Odoo.
- Tests Node de astro y angular-fastapi.
- Manifiestos de los esqueletos.
- `actionlint` y parseo de todo el YAML.

## Validar sin red

```bash
scripts/validate-local.sh
```

Es lo mismo que hace `validate.yml`, pero en local. Si no tienes `actionlint`,
esa comprobación se omite.
