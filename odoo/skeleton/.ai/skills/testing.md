# Skill: probar el proyecto

- Local: `scripts/dev.sh up`, luego instala/actualiza el módulo en `.dev`.
- Tests de Odoo: añade `tests/` en el módulo y ejecuta
  `odoo -d odoo -u <modulo> --test-enable --stop-after-init`.
- Antes de un MR: `validate:manifest` en verde y el módulo instalado sin errores.
- No uses la BD de preproducción para probar: usa el entorno local o una BD de prueba.
