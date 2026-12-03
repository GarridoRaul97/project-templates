#!/usr/bin/env bash
# Entorno de desarrollo local: materializa las referencias de odoo/repos.yaml y
# levanta Odoo + PostgreSQL con Docker.
#
# Uso:
#   scripts/dev.sh up        clona/actualiza referencias y arranca
#   scripts/dev.sh down      para el stack (conserva la BD)
#   scripts/dev.sh reset     borra BD, filestore y referencias
#   scripts/dev.sh logs      logs de Odoo
#   scripts/dev.sh shell     consola de Odoo (odoo shell)
#   scripts/dev.sh psql      psql contra la BD de desarrollo
#   scripts/dev.sh update    actualiza las referencias y reinicia
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

DEV_DIR="$ROOT_DIR/.dev"
ADDONS_DIR="$DEV_DIR/addons"
DATA_DIR="$DEV_DIR/data"
CONF_FILE="$DEV_DIR/odoo.conf"
COMPOSE=(docker compose -f docker/compose.dev.yml -p "dev-$(basename "$ROOT_DIR")")

log() { printf '==> %s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

[[ -f odoo/repos.yaml ]] || die "Falta odoo/repos.yaml"
command -v docker >/dev/null || die "Falta docker"
command -v python3 >/dev/null || die "Falta python3"
python3 -c "import yaml" 2>/dev/null || die "Falta PyYAML (python3-yaml)"

read_manifest() {
  python3 - <<'PY'
import json, yaml
from pathlib import Path

deploy = yaml.safe_load(Path("deploy.yml").read_text()) or {}
repos = yaml.safe_load(Path("odoo/repos.yaml").read_text()) or {}
print(json.dumps({
    "version": deploy.get("odoo_version", "17.0"),
    "base_image": deploy.get("base_image", "odoo:17.0"),
    "postgres_image": deploy.get("postgres_image", "postgres:15"),
    "repos": repos.get("repos") or [],
}, separators=(",", ":")))
PY
}

fetch_repos() {
  local manifest="$1"
  mkdir -p "$ADDONS_DIR"
  python3 - "$manifest" <<'PY' > "$DEV_DIR/repos.tsv"
import json, sys
data = json.loads(sys.argv[1])
for repo in data["repos"]:
    print(f"{repo['url']}\t{repo['ref']}")
PY
  while IFS=$'\t' read -r url ref; do
    [[ -n "$url" ]] || continue
    name="$(basename "${url%%#*}" | sed 's/\.git$//')"
    target="$ADDONS_DIR/$name"
    if [[ -d "$target/.git" ]]; then
      log "Actualizando $name ($ref)"
      git -C "$target" fetch --quiet origin || true
      git -C "$target" checkout --quiet "$ref" || true
    else
      log "Clonando $name ($ref)"
      rm -rf "$target"
      git clone --quiet --depth 1 --branch "$ref" "$url" "$target" 2>/dev/null \
        || git clone --quiet "$url" "$target"
      [[ -d "$target/.git" ]] || die "No se pudo clonar $url"
      (cd "$target" && git checkout --quiet "$ref") || die "No existe $ref en $url"
    fi
  done < "$DEV_DIR/repos.tsv"
  rm -f "$DEV_DIR/repos.tsv"
}

render_conf() {
  local manifest="$1"
  mkdir -p "$DATA_DIR"
  python3 - "$manifest" <<'PY'
import json, sys
from pathlib import Path

data = json.loads(sys.argv[1])
addons = [str(item) for item in (Path(".dev/addons").iterdir()) if item.is_dir()] if Path(".dev/addons").exists() else []
paths = ["/mnt/extra-addons/custom_addons"] + [f"/mnt/extra-addons/{p.name}" for p in sorted(addons)]
paths += ["/usr/lib/python3/dist-packages/odoo/addons"]
realtime = "longpolling_port" if int(data["version"].split(".")[0]) <= 16 else "gevent_port"
conf = f"""[options]
addons_path = {','.join(paths)}
data_dir = /var/lib/odoo
db_host = db
db_port = 5432
db_user = odoo
db_password = odoo
dbfilter = ^odoo$
list_db = True
http_port = 8069
{realtime} = 8072
workers = 0
proxy_mode = False
log_level = debug
logfile = False
admin_passwd = admin
"""
Path(".dev/odoo.conf").write_text(conf)
print("OK: .dev/odoo.conf")
PY
}

ensure_permissions() {
  mkdir -p "$DATA_DIR"
  docker run --rm -v "$DATA_DIR:/data" alpine:3 chown -R 101:101 /data >/dev/null 2>&1 || true
}

command="${1:-up}"
MANIFEST="$(read_manifest)"
BASE_IMAGE="$(python3 -c "import json,sys; print(json.loads(sys.argv[1])['base_image'])" "$MANIFEST")"
POSTGRES_IMAGE="$(python3 -c "import json,sys; print(json.loads(sys.argv[1])['postgres_image'])" "$MANIFEST")"
export BASE_IMAGE POSTGRES_IMAGE

case "$command" in
  up)
    fetch_repos "$MANIFEST"
    render_conf "$MANIFEST"
    ensure_permissions
    log "Levantando Odoo + PostgreSQL"
    "${COMPOSE[@]}" up -d
    log "Odoo: http://127.0.0.1:8069  (BD: odoo / usuario: odoo)"
    log "Primera vez: scripts/dev.sh shell  →  odoo -d odoo -i base"
    ;;
  update)
    fetch_repos "$MANIFEST"
    render_conf "$MANIFEST"
    "${COMPOSE[@]}" restart odoo
    ;;
  down) "${COMPOSE[@]}" down ;;
  reset)
    "${COMPOSE[@]}" down -v
    rm -rf "$DEV_DIR"
    log "Entorno local borrado"
    ;;
  logs) "${COMPOSE[@]}" logs -f odoo ;;
  shell) "${COMPOSE[@]}" exec odoo odoo shell -d odoo ;;
  psql) "${COMPOSE[@]}" exec db psql -U odoo -d odoo ;;
  *) die "Comando no reconocido: $command (up|update|down|reset|logs|shell|psql)" ;;
esac
