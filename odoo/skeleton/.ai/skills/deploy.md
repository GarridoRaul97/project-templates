# Skill: desplegar

1. `dev` despliega preproducción automáticamente.
2. Producción: `release/X.Y.Z` → merge a `main` → tag `vX.Y.Z` → job `deploy:prod` manual.
3. Antes de producción: comprobar `repos.lock.yaml` y el backup del pipeline.
4. Si falla el smoke test, el pipeline hace rollback a la imagen anterior.
5. Nunca edites `docker-compose.prod.yml` ni `odoo.conf` en el servidor: se generan.
