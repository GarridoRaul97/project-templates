#!/usr/bin/env bash
# Validación local del monorepo, sin red ni servidores.
#
#   scripts/validate-local.sh
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

PY=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import yaml' >/dev/null 2>&1; then
    PY="$candidate"; break
  fi
done
fail=0
ok()  { printf '  ok   %s\n' "$*"; }
bad() { printf '  FAIL %s\n' "$*"; fail=1; }

echo "== scripts =="
while IFS= read -r script; do
  if bash -n "$script" 2>/dev/null; then ok "$script"; else bad "$script"; fi
done < <(find . -name '*.sh' -not -path './.git/*' -not -path './node_modules/*')

echo "== tests python (odoo) =="
if [ -n "$PY" ]; then
  if (cd odoo && "$PY" -m unittest discover -s tests >/dev/null 2>&1); then
    ok "odoo/tests"
  else
    bad "odoo/tests (ejecuta a mano para ver el error)"
  fi
else
  echo "  skip (sin python)"
fi

echo "== tests node =="
if command -v node >/dev/null 2>&1; then
  for tpl in astro angular-fastapi; do
    if node --test "$tpl"/tests/*.test.mjs >/dev/null 2>&1; then ok "$tpl/tests"; else bad "$tpl/tests"; fi
  done
else
  echo "  skip (sin node)"
fi

echo "== manifiestos de esqueleto =="
if [ -n "$PY" ]; then
  if "$PY" laravel/scripts/validate_manifest.py --file laravel/skeleton/deploy.yml >/dev/null; then
    ok "laravel/skeleton"
  else
    bad "laravel/skeleton"
  fi
  if "$PY" odoo/scripts/validate_manifest.py --file odoo/skeleton/deploy.yml \
      --repos odoo/skeleton/odoo/repos.yaml >/dev/null; then
    ok "odoo/skeleton"
  else
    bad "odoo/skeleton"
  fi
fi

echo "== YAML =="
if [ -n "$PY" ]; then
  if "$PY" - <<'PY' >/dev/null
import pathlib, sys, yaml
bad = []
for path in pathlib.Path('.').rglob('*.yml'):
    if '.git' in path.parts:
        continue
    try:
        list(yaml.safe_load_all(path.read_text(encoding='utf-8')))
    except Exception as exc:
        bad.append(f'{path}: {exc}')
if bad:
    print('\n'.join(bad))
    sys.exit(1)
PY
  then ok "todos los .yml"; else bad "YAML inválido"; fi
else
  echo "  skip (sin python)"
fi

echo "== actionlint =="
if command -v actionlint >/dev/null 2>&1; then
  if actionlint >/dev/null; then ok "workflows"; else bad "workflows"; fi
else
  echo "  skip (actionlint no instalado)"
fi

if [[ "$fail" -ne 0 ]]; then
  echo
  echo "Hay comprobaciones fallidas."
  exit 1
fi

echo
echo "Todo correcto."
