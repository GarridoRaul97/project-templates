# Esqueleto Angular + FastAPI

Base para una aplicación con **API FastAPI + SPA Angular + PostgreSQL**.

## Contenido

- `backend/`: FastAPI con `/api/health` y `Dockerfile` multi-stage.
- `frontend/`: Angular + Tailwind, con `package-lock.json` versionado.
- `compose.yaml`: app + PostgreSQL. `compose.preprod.yaml` y
  `compose.production.yaml` son overrides de ejemplo.
- `deploy.yml`: manifiesto del proyecto (puerto, salud, base de datos).
- `.env.example`: nombres de variables, sin valores reales.
- `.github/workflows/ci.yml`: CI del proyecto.

## Arranque

```bash
cp .env.example .env
docker compose up --build       # API en http://localhost:8000

# o en local, sin contenedores
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload
cd frontend && npm ci && npm start
```

## CI

Valida el manifiesto, compila el backend, ejecuta los tests de la plantilla y
construye la imagen. Sin despliegue.
