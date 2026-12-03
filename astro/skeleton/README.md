# Esqueleto Astro

Base para un proyecto **Astro SSR + Node + MariaDB**.

## Contenido

- `Dockerfile` multi-stage: compila el SSR y empaqueta `dist/`.
- `compose.yaml`: app + MariaDB para desarrollo local.
- `compose.preprod.yaml` y `compose.production.yaml`: overrides de ejemplo.
- `scripts/verify-build-ci.mjs`: comprueba que el build deja los artefactos esperados.
- `.env.example`: nombres de variables, sin valores reales.
- `.github/workflows/ci.yml`: CI del proyecto (delega en la plantilla reusable).

## Arranque

El esqueleto no trae la aplicación: añade tu `package.json`, `src/` y `public/`.

```bash
cp .env.example .env        # ajusta credenciales locales
npm ci
docker compose up --build   # app en http://localhost:8080
```

## CI

El workflow `ci.yml` valida el manifiesto (`deploy.yml`), pasa los tests y
construye la imagen. No despliega: el despliegue lo decides tú.
