# CONTRIBUTING — flujo de trabajo

Este repositorio sigue **gitflow**. Las plantillas las consumen proyectos reales:
cada tag publicado se convierte en una dependencia fijada por `@ref`.

## Ramas

| Rama | Origen | Destino | Uso |
|---|---|---|---|
| `main` | — | — | Solo releases. Cada commit tiene un tag `vX.Y.Z`. |
| `develop` | `main` | — | Integración continua. |
| `feature/<slug>` | `develop` | `develop` | Nueva funcionalidad o plantilla. |
| `bugfix/<slug>` | `develop` | `develop` | Corrección pendiente de release. |
| `release/vX.Y.Z` | `develop` | `main` + `develop` | Congelación, ajustes y tag. |
| `hotfix/<slug>` | tag de `main` | `main` + `develop` | Producción rota: tag nuevo. |

1. Nunca se hace commit directo a `main`.
2. `main` y `develop` están protegidas: solo entran por pull request.
3. Los merges de integración usan `--no-ff`.

## Commits

`tipo(alcance): descripción` en imperativo y minúscula:

```text
feat(odoo): añadir verificación de locks en CI
fix(laravel): corregir puerto por defecto del manifiesto
docs: explicar el token de plantilla privada
ci: actualizar actionlint
```

Tipos: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`, `perf`.

## Ciclo de una feature

```bash
git switch develop && git pull --ff-only
git switch -c feature/mi-cambio
# ... cambios y commits ...
git push -u origin feature/mi-cambio
gh pr create --base develop --fill
```

El PR debe pasar `validate` (shell, tests Python y Node, manifiestos y actionlint).

## Release

```bash
git switch develop && git pull --ff-only
git switch -c release/v0.9.0
git push -u origin release/v0.9.0
gh pr create --base main --fill
# tras el merge:
git switch main && git pull --ff-only
git tag -a v0.9.0 -m "plantillas v0.9.0"
git push origin v0.9.0
git switch develop && git merge --no-ff main && git push
```

En el mismo release actualiza `README.md` y `catalog.yaml`.

## Hotfix

```bash
git switch -c hotfix/descripcion v0.9.0
# fix
git switch main && git merge --no-ff hotfix/descripcion
git tag -a v0.9.1 -m "hotfix" && git push origin v0.9.1
git switch develop && git merge --no-ff main && git push
```

## Checklist de una plantilla

- [ ] Sin secretos ni datos de un cliente concreto.
- [ ] Los scripts nuevos pasan `bash -n` y tienen test si tienen lógica.
- [ ] El esqueleto arranca y su `deploy.yml` valida.
- [ ] Sin ruptura de variables; si la hay, sube la versión mayor.
- [ ] Probado con un proyecto piloto antes del tag.
