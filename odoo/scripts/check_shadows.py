#!/usr/bin/env python3
"""Detecta módulos sombreados (mismo nombre en custom_addons y en otro repo).

Odoo se queda con la primera ruta de `addons_path`. Si un módulo de
`custom_addons` tiene el mismo nombre técnico que uno de OCA, odoo-addons o
Enterprise, el original deja de cargarse sin aviso. Este script lo detecta y
falla el build salvo que el módulo esté en `shadowed_modules` del manifiesto.

Uso:
    check_shadows.py --custom .release/custom_addons \
        --path .release/addons --path .release/enterprise \
        --allow invoice_merging --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def modules_in(path: Path, _depth: int = 0) -> dict[str, Path]:
    """Devuelve {nombre: ruta} de los directorios con __manifest__.py.

    El release agrupa los addons como `addons/<repo>/<modulo>` y el caché OCA
    como `addons/oca/<modulo>`, así que se baja hasta 3 niveles y se para en
    cuanto un directorio es un módulo.
    """
    found: dict[str, Path] = {}
    if not path.is_dir() or _depth > 3:
        return found
    for entry in sorted(path.iterdir()):
        if not entry.is_dir():
            continue
        if (entry / "__manifest__.py").is_file():
            found[entry.name] = entry
        else:
            found.update(modules_in(entry, _depth + 1))
    return found


def scan(custom_dir: Path, other_dirs: list[Path]) -> list[dict[str, str]]:
    custom = modules_in(custom_dir)
    collisions: list[dict[str, str]] = []
    for other in other_dirs:
        for name, path in modules_in(other).items():
            if name in custom:
                collisions.append(
                    {
                        "module": name,
                        "custom": str(custom[name]),
                        "shadowed": str(path),
                    }
                )
    return collisions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Detecta módulos sombreados")
    parser.add_argument("--custom", required=True)
    parser.add_argument("--path", action="append", default=[])
    parser.add_argument("--allow", nargs="*", default=[])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    collisions = scan(Path(args.custom), [Path(item) for item in args.path])
    allowed = set(args.allow)
    unexpected = [item for item in collisions if item["module"] not in allowed]
    ignored = [item for item in collisions if item["module"] in allowed]

    report = {
        "collisions": collisions,
        "allowed": [item["module"] for item in ignored],
        "unexpected": [item["module"] for item in unexpected],
    }
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for item in collisions:
            flag = "permitido" if item["module"] in allowed else "ERROR"
            print(f"{flag}: {item['module']} ({item['custom']} tapa a {item['shadowed']})")

    if unexpected:
        print(
            "ERROR: módulos de custom_addons que tapan otros repositorios: "
            + ", ".join(item["module"] for item in unexpected)
            + "\nSi es intencionado, añádelos a `shadowed_modules` en deploy.yml.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
