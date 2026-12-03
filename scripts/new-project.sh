#!/usr/bin/env bash
# Crea un proyecto nuevo a partir del esqueleto de una plantilla.
#
#   scripts/new-project.sh <plantilla> <directorio> [nombre-proyecto]
#
# Ejemplo:
#   scripts/new-project.sh laravel ~/proyectos/facturacion facturacion
set -euo pipefail

usage() {
  cat >&2 <<'EOF'
Uso: scripts/new-project.sh <plantilla> <directorio> [nombre-proyecto]

Plantillas: astro, angular-fastapi, laravel, odoo

  <directorio>       Ruta donde crear el proyecto. No debe existir.
  [nombre-proyecto]  Slug del proyecto (minúsculas, dígitos y guiones).
                     Por defecto, el nombre del directorio.
EOF
  exit 1
}

die() { echo "error: $*" >&2; exit 1; }

template="${1:-}"
dest="${2:-}"
name="${3:-}"
[[ -n "$template" && -n "$dest" ]] || usage

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
skeleton="$repo_root/$template/skeleton"
[[ -d "$skeleton" ]] || die "no existe la plantilla '$template' ($skeleton)"
[[ -e "$dest" ]] && die "el destino ya existe: $dest"

if [[ -z "$name" ]]; then
  name="$(basename "$dest")"
fi
name="$(printf '%s' "$name" | tr '[:upper:]' '[:lower:]' | tr ' _' '--')"
[[ "$name" =~ ^[a-z0-9][a-z0-9-]*$ ]] || die "nombre inválido: '$name' (usa [a-z0-9-])"

mkdir -p "$dest"
cp -a "$skeleton/." "$dest/"

# Normalización de finales de línea (scripts LF) para el repo nuevo.
if [ ! -f "$dest/.gitattributes" ] && [ -f "$repo_root/.gitattributes" ]; then
  cp "$repo_root/.gitattributes" "$dest/.gitattributes"
fi

# Sustituye los placeholders de los esqueletos por el slug del proyecto.
while IFS= read -r -d '' file; do
  sed -i.bak -e "s/mi-cliente/${name}/g" -e "s/mi-app/${name}/g" "$file" 2>/dev/null || true
  rm -f "$file.bak"
done < <(find "$dest" -type f \
  \( -name '*.yml' -o -name '*.yaml' -o -name '*.md' -o -name '*.sh' \
     -o -name '*.json' -o -name '*.example' -o -name '*.env*' \
     -o -name 'Dockerfile*' \) -print0)

# gitflow: la rama de integración nace en `develop`.
(
  cd "$dest"
  git init -q -b develop
  git add -A
  git -c user.name="${GIT_AUTHOR_NAME:-project-bootstrap}" \
      -c user.email="${GIT_AUTHOR_EMAIL:-bootstrap@localhost}" \
      commit -q -m "chore: proyecto ${name} creado desde la plantilla ${template}"
)

cat <<EOF

Proyecto creado en: $dest
Plantilla:          $template
Rama inicial:       develop

Siguientes pasos
  1. Ajusta deploy.yml: puertos, dominios de ejemplo y versión.
  2. Sube el proyecto:
       cd "$dest"
       gh repo create $name --private --source . --push
       git push -u origin develop
  3. Crea el secret TEMPLATE_TOKEN si la plantilla es privada
     (ver docs/CI.md).
  4. Revisa .github/workflows/ci.yml: el ref de 'uses' debe coincidir
     con el tag publicado.
EOF
