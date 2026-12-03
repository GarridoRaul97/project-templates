# project-templates

Plantillas de proyecto para uso personal. Cada plantilla trae un esqueleto
ejecutable, tests de sus validadores y un pipeline de CI que comprueba el
manifiesto del proyecto, pasa los tests y construye la imagen.

**No despliega**: el despliegue se decide por proyecto.

| Slug | Stack | Qué incluye |
|---|---|---|
| `astro` | Astro SSR + Node 24 + MariaDB | Dockerfile, compose, verificación de build |
| `angular-fastapi` | Angular + FastAPI + PostgreSQL | API con `/api/health`, SPA, compose |
| `laravel` | Laravel 8.3 + DB configurable | Dockerfile, nginx, supervisor, compose |
| `odoo` | Odoo 14–19, modelo solo referencias | dev local, locks, detección de sombras |

## Empezar un proyecto

```bash
scripts/new-project.sh laravel ../proyectos/facturacion facturacion
```

Copia el esqueleto, sustituye el nombre e inicializa gitflow en `develop`.
Después:

1. Ajusta `deploy.yml` (puertos, dominios de ejemplo, versión).
2. Crea el repositorio y sube `develop`.
3. Abre un PR de prueba: `validate` debe pasar.

¿No sabes cuál usar? [docs/CHOOSING-A-TEMPLATE.md](docs/CHOOSING-A-TEMPLATE.md).

## Estructura

```text
<plantilla>/
├── scripts/             # validadores y utilidades (sin dependencias de red)
├── tests/               # tests de esos scripts
└── skeleton/            # proyecto base, incluido .github/workflows/ci.yml
```

## Flujo de trabajo

Gitflow: ramas cortas → PR a `develop` → `validate` en verde → merge `--no-ff`.
Release con `release/vX.Y.Z`, tag `vX.Y.Z` en `main` y merge de vuelta.
`main` y `develop` están protegidas: sin push directo y con checks obligatorios.

Detalle en [CONTRIBUTING.md](CONTRIBUTING.md).

## CI

- `.github/workflows/reusable-<plantilla>.yml`: lo que ejecuta el proyecto.
- `.github/workflows/validate.yml`: lo que valida este monorepo.

Los proyectos llaman al reusable desde su `ci.yml`. Este repositorio es público,
así que no hace falta ningún token: el checkout usa `github.token`.

Cada plantilla fija la versión en dos sitios que deben coincidir: el `@ref` de
`uses` y el input `template_ref`.

## Validación local

```bash
scripts/validate-local.sh
```

Comprueba sintaxis de shell, tests Python y Node, manifiestos de los esqueletos,
YAML y `actionlint`. Sin red y sin servidores.

## Documentación

- [Cómo elegir plantilla](docs/CHOOSING-A-TEMPLATE.md)
- [Cómo funciona el CI](docs/CI.md)
- [Flujo de contribución](CONTRIBUTING.md)
- [Reglas de mantenimiento](AGENTS.md)
