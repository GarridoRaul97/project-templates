#!/usr/bin/env python3
"""Fija los commits de las referencias de un proyecto Odoo.

Lee `deploy.yml` (enterprise) y `odoo/repos.yaml`, resuelve cada `ref` a un
commit con `git ls-remote` y escribe `odoo/repos.lock.yaml`. Con el lock, dos
releases reconstruyen la misma imagen aunque la rama avance.

Uso:
    lock_repos.py --deploy deploy.yml --repos odoo/repos.yaml --output odoo/repos.lock.yaml
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

DEFAULT_HOST = "github.com"


def resolve(url: str, ref: str, base_url: str = "") -> str:
    """Devuelve el commit de `ref` en `url` (o cadena vacía si no se resuelve)."""
    is_remote = "://" in url or url.startswith("git@") or os.path.isdir(url)
    if not is_remote:
        base = base_url or os.environ.get("GIT_BASE_URL") or f"https://{DEFAULT_HOST}"
        url = f"{base.rstrip('/')}/{url}.git"
    result = subprocess.run(
        ["git", "ls-remote", url, ref, f"refs/tags/{ref}^{{}}", f"refs/heads/{ref}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return ""
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] in (f"refs/tags/{ref}^{{}}", f"refs/heads/{ref}", ref):
            return parts[0]
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2:
            return parts[0]
    return ""


def lock(deploy_path: Path, repos_path: Path, base_url: str = "") -> dict:
    deploy = yaml.safe_load(deploy_path.read_text(encoding="utf-8")) or {}
    repos = yaml.safe_load(repos_path.read_text(encoding="utf-8")) or {}
    version = str(deploy.get("odoo_version") or repos.get("odoo_version") or "")
    locked_repos: dict[str, dict] = {}
    unresolved: list[str] = []
    for item in repos.get("repos") or []:
        url = str(item.get("url") or "").strip()
        ref = str(item.get("ref") or "").strip()
        if not url or not ref:
            continue
        commit = resolve(url, ref, base_url)
        if not commit:
            unresolved.append(f"{url}@{ref}")
            commit = ""
        locked_repos[url] = {"ref": ref, "commit": commit}
    enterprise = deploy.get("enterprise")
    locked_enterprise = None
    if isinstance(enterprise, dict) and enterprise.get("source"):
        source = str(enterprise["source"])
        ref = str(enterprise.get("ref") or version)
        commit = resolve(source, ref, base_url)
        if not commit:
            unresolved.append(f"{source}@{ref}")
        locked_enterprise = {"source": source, "ref": ref, "commit": commit}
    return {
        "odoo_version": version,
        "locked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repos": locked_repos,
        "enterprise": locked_enterprise,
        "unresolved": unresolved,
    }


def render(data: dict) -> str:
    lines = [
        "# Commits fijados por release. Lo regenera scripts/lock_repos.py.",
        "# Mismas referencias y commits => misma imagen.",
        f'odoo_version: "{data["odoo_version"]}"',
        f'locked_at: "{data["locked_at"]}"',
        "repos:",
    ]
    if not data["repos"]:
        lines[-1] = "repos: {}"
    for url, item in sorted(data["repos"].items()):
        lines += [f"  {url}:", f'    ref: "{item["ref"]}"', f'    commit: "{item["commit"]}"']
    if data.get("enterprise"):
        ent = data["enterprise"]
        lines += [
            "enterprise:",
            f'  source: "{ent["source"]}"',
            f'  ref: "{ent["ref"]}"',
            f'  commit: "{ent["commit"]}"',
        ]
    else:
        lines.append("enterprise: false")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fija commits de las referencias")
    parser.add_argument("--deploy", default="deploy.yml")
    parser.add_argument("--repos", default="odoo/repos.yaml")
    parser.add_argument("--output", default="odoo/repos.lock.yaml")
    parser.add_argument("--base-url", default="")
    parser.add_argument("--check", action="store_true", help="no escribe; falla si hay refs sin resolver")
    args = parser.parse_args(argv)
    data = lock(Path(args.deploy), Path(args.repos), args.base_url)
    if data["unresolved"]:
        for item in data["unresolved"]:
            print(f"ERROR: no se pudo resolver {item}", file=sys.stderr)
        if args.check:
            return 1
    if args.check:
        print("OK")
        return 0
    Path(args.output).write_text(render(data), encoding="utf-8")
    print(f"OK: {args.output} ({len(data['repos'])} repos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
