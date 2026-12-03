# Qué plantilla elegir

Cuatro plantillas, cuatro perfiles. Elige por **naturaleza del producto**, no por
lenguaje: cambiar después implica migrar estructura y CI.

## Decisión rápida

| Si el proyecto es… | Plantilla |
|---|---|
| Web pública, blog, documentación o landing con SSR | **astro** |
| Panel interno o herramienta con SPA y API propia | **angular-fastapi** |
| Aplicación de negocio con PHP: gestión, colas, cron | **laravel** |
| ERP: contabilidad, inventario, CRM, módulos Odoo | **odoo** |
| Solo estáticos sin backend | Fuera de alcance: usa GitHub Pages |

## Comparativa

| | astro | angular-fastapi | laravel | odoo |
|---|---|---|---|---|
| Runtime | Node 24 / SSR | Python 3.12 + Angular | PHP 8.3 | Odoo 14–19 |
| Base de datos | MariaDB 11.4 | PostgreSQL 17 | PostgreSQL / MariaDB / MySQL | PostgreSQL 15 |
| Puerto | 8080 | 8000 | 8080 | 8069 + 8072 |
| CI | build + verify + imagen | compileall + tests + imagen | PHPUnit + assets + imagen | manifiesto + locks |
| Complejidad | Baja | Media | Media | Alta |

## astro

**Úsala cuando** el entregable sea contenido indexable y rápido. El skeleton trae
Dockerfile multi-stage, compose con MariaDB y un verificador de build que
comprueba que el SSR deja los artefactos esperados.

**Ten en cuenta**: el esqueleto no incluye la app (`package.json`, `src/`,
`public/`). Añádela al crear el proyecto.

## angular-fastapi

**Úsala cuando** necesites formularios complejos, autenticación y una API propia.
El backend expone `/api/health`, que es lo que comprueba el compose.

**No la uses** si solo necesitas páginas públicas (astro) o si no vas a mantener
TypeScript y Python a la vez.

## laravel

**Úsala cuando** el proyecto sea una aplicación de negocio con PHP: intranet,
gestión documental, backoffice con colas y tareas programadas.

Ventajas: `db_engine` elige PostgreSQL, MariaDB o MySQL; el esqueleto trae
Dockerfile con nginx y supervisor, y el CI ejecuta `php artisan test`.

## odoo

**Úsala cuando** el proyecto sea un ERP. Modelo **solo referencias**: el
repositorio guarda `deploy.yml`, `odoo/repos.yaml` y `custom_addons/`. Los
commits de las referencias se fijan en `repos.lock.yaml` para que el build sea
reproducible.

Herramientas incluidas:

- `validate_manifest.py`: coherencia de versión, puertos, dominios y referencias.
- `lock_repos.py --check`: falla si alguna referencia no resuelve.
- `check_shadows.py`: detecta módulos propios que tapan a uno de OCA.
- `scripts/dev.sh` en el esqueleto: Odoo + PostgreSQL en local.

## Cómo arrancar un proyecto

```bash
scripts/new-project.sh laravel ../proyectos/facturacion facturacion
```

Después ajusta `deploy.yml`, crea el repositorio y configura `TEMPLATE_TOKEN`.
