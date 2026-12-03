# AGENTS.md — project-templates

Reglas para mantener las plantillas de proyecto.

## Principios

1. Una plantilla no contiene secretos ni datos de un cliente concreto.
2. Los cambios de CI se prueban antes de etiquetar.
3. Las versiones se publican con tag `vX.Y.Z`; los proyectos fijan el ref.
4. No se rompe la compatibilidad de variables sin una versión mayor.
5. Cada plantilla documenta sus requisitos.

## Estructura

```text
<plantilla>/
├── scripts/                # validadores y utilidades
├── tests/                  # tests de esos scripts
└── skeleton/               # proyecto base
    └── .github/workflows/  # stub que llama al workflow reusable

.github/workflows/
├── reusable-<plantilla>.yml  # CI que ejecuta el proyecto
└── validate.yml              # CI de este monorepo

docs/                       # elección de plantilla y CI
scripts/                    # bootstrap de proyecto y validación local
```

## Alcance

Las plantillas **no despliegan**. Construyen, validan y prueban. Cualquier
automatización de infraestructura (DNS, proxy, backups remotos) queda fuera por
decisión de diseño: cada proyecto decide su despliegue.

## Flujo

- Rama corta → PR a `develop` → `validate` en verde → merge `--no-ff`.
- `release/vX.Y.Z` → tag en `main` → merge de vuelta a `develop`.
- Hotfix: `hotfix/*` desde el tag y `vX.Y.(Z+1)`.
- Actualizar `catalog.yaml` y el README al cambiar una plantilla.

## Prohibiciones

- No commitear secretos ni `.env` reales.
- No editar `main` directamente.
- No añadir dependencias de acciones sin fijar versión y justificarlas.
