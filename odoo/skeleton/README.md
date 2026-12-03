# Proyecto Odoo — esqueleto

Base para un proyecto Odoo **solo referencias**: el repositorio guarda la
configuración y los módulos propios, nunca código de terceros.

## Puesta en marcha

1. Ajusta `deploy.yml`: nombre, dominios de ejemplo, versión de Odoo e imagen base.
2. Añade tus módulos en `odoo/repos.yaml` y tus desarrollos en `odoo/custom_addons/`.
3. Fija los commits de las referencias: `python scripts/lock_repos.py --repos odoo/repos.yaml`.
4. Arranca el entorno local.

## Desarrollo local

```bash
scripts/dev.sh up      # clona las referencias y levanta Odoo + PostgreSQL
scripts/dev.sh logs
scripts/dev.sh shell
scripts/dev.sh update
scripts/dev.sh reset
```

La primera vez, instala la base desde la consola:

```bash
odoo -d odoo -i base --without-demo=all --stop-after-init
```

## Estructura

| Ruta | Uso |
|---|---|
| `deploy.yml` | manifiesto del proyecto (versión, puertos, dominios) |
| `odoo/repos.yaml` | referencias a módulos (OCA y propios) |
| `odoo/repos.lock.yaml` | commits fijados por release |
| `odoo/custom_addons/` | desarrollos propios |
| `odoo/requirements.txt` | dependencias Python extra |
| `docker/Dockerfile.prod` | ejemplo de imagen de release |
| `docker/compose.dev.yml` | entorno local |
| `docker-compose.prod.yml` | ejemplo de stack de producción |
| `.github/workflows/ci.yml` | CI del proyecto |
| `AGENTS.md` | directrices para agentes |
| `.ai/skills/` | skills de proyecto |

## Variables

Las credenciales **nunca** van en el repositorio. Para local, usa un `.env`
aparte. Para CI, configura secretos en el repositorio de GitHub.

## CI

El workflow valida `deploy.yml` y `repos.yaml`, comprueba que no hay módulos
sombrero sin declarar y ejecuta los tests. Sin despliegue automático.
