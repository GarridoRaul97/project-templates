# Skill: crear o modificar un módulo Odoo

1. Lee `odoo/repos.yaml` para saber qué módulos externos hay disponibles.
2. Crea `odoo/custom_addons/<nombre>/__manifest__.py` con:
   - `version` con el prefijo de la serie (`17.0.x.y.z`),
   - `depends` mínimos y reales,
   - `data` con las vistas y datos.
3. Estructura: `models/`, `views/`, `data/`, `security/`, `static/description/`.
4. Añade `security/ir.model.access.csv` si hay modelos nuevos.
5. No dupliques código de módulos OCA: hereda (`_inherit`) y documenta.
6. Prueba con `scripts/dev.sh update` y actualiza el módulo:
   `docker compose -f docker/compose.dev.yml exec odoo odoo -d odoo -u <modulo> --stop-after-init`.
