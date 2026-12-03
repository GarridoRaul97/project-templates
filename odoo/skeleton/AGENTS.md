# AGENTS.md — Proyecto Odoo `<cliente>`

Guía para agentes de IA (y personas) que trabajen en este repositorio.
Odoo `<version>`, a partir del esqueleto de la plantilla `odoo`.

## Qué es este repositorio

Proyecto de cliente Odoo. **No contiene código de terceros**: solo referencias
(`odoo/repos.yaml`), desarrollos propios (`custom_addons/`) y la configuración
de despliegue. Las imágenes se construyen en cada pipeline.

## Estructura

```text
deploy.yml                 manifiesto (versión, imagen base, dominios, workers)
odoo/repos.yaml            referencias a módulos (OCA, propios) + modules a instalar
odoo/repos.lock.yaml       commits fijados por release
odoo/custom_addons/        desarrollos del cliente
odoo/requirements.txt      dependencias Python extra
docker/Dockerfile.prod     imagen de release
docker/compose.dev.yml     entorno local
docker-compose.prod.yml    stack de despliegue (lo rellena deploy.sh)
scripts/dev.sh             entorno local
.ai/skills/                skills para agentes
```

## Comandos

```bash
scripts/dev.sh up        # clona referencias y levanta Odoo + PostgreSQL
scripts/dev.sh update    # actualiza referencias y reinicia
scripts/dev.sh logs      # logs de Odoo
scripts/dev.sh shell     # odoo shell -d odoo
scripts/dev.sh reset     # borra BD, filestore y referencias
```

## Convenciones de código Odoo

- Un módulo = una carpeta en `custom_addons/<nombre>/` con su `__manifest__.py`.
- Versión del manifiesto con el prefijo de la serie: `<version>.<x.y.z>`.
- `depends` solo con módulos realmente necesarios; no dependas de OCA sin añadirlo a `repos.yaml`.
- Vistas y datos en `views/` y `data/`; sin XML embebido en Python.
- No tocar `addons/` clonados ni `enterprise/`: se regeneran en cada build.
- Sin credenciales ni rutas absolutas en el código.

## Git

- Ramas: `feature/<ticket>-slug`, `bugfix/<ticket>-slug` desde `dev`; `release/X.Y.Z` desde `dev`.
- `main` solo recibe releases; los despliegues de producción salen de un tag `vX.Y.Z`.
- Commits: `[TIPO] #<ticket> <módulo>: descripción breve` con el cuerpo explicando causa y efecto.

## Entornos

- Desarrollo local con `scripts/dev.sh` (Docker Compose).
- CI en GitHub Actions: valida manifiesto y referencias, pasa tests y construye.
- El despliegue no lo hace la plantilla: se decide por proyecto.

## Reglas para agentes

1. Antes de tocar un módulo, lee su `__manifest__.py` y sus dependencias.
2. Cualquier cambio de dependencias externas se refleja en `odoo/repos.yaml`.
3. No añadas módulos a `repos.yaml` sin comprobar que existen en la rama de la versión.
4. Prueba en local con `scripts/dev.sh` antes de proponer un MR.
5. No commitees `__pycache__`, `.pyc`, `.dev/` ni `.release/`.
