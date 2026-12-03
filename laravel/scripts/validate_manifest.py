#!/usr/bin/env python3
"""Valida el deploy.yml de un proyecto Laravel y exporta variables al pipeline.

Uso:
    validate_manifest.py --file deploy.yml --json
    validate_manifest.py --file deploy.yml --env-out manifest.env
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from pathlib import Path

import yaml

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")
DB_ENGINES = {
    "postgres": {"connection": "pgsql", "port": 5432, "image": "postgres:17"},
    "mariadb": {"connection": "mysql", "port": 3306, "image": "mariadb:11.4"},
    "mysql": {"connection": "mysql", "port": 3306, "image": "mysql:8.4"},
}


class ManifestError(ValueError):
    pass


def _str(data: dict, key: str, required: bool = True) -> str:
    value = data.get(key)
    if value is None:
        if required:
            raise ManifestError(f"Falta {key}")
        return ""
    if not isinstance(value, str) or not value.strip():
        if required:
            raise ManifestError(f"{key} debe ser una cadena no vacía")
        return ""
    return value.strip()


def _int(data: dict, key: str, default: int) -> int:
    value = data.get(key, default)
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ManifestError(f"{key} debe ser un entero") from exc
    if not 1 <= number <= 65535:
        raise ManifestError(f"{key} fuera de rango")
    return number


def validate(path: Path) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ManifestError(f"YAML inválido: {exc}") from exc
    if not isinstance(data, dict):
        raise ManifestError("El manifiesto debe ser un objeto YAML")

    project = _str(data, "project").lower()
    if not SLUG_RE.match(project):
        raise ManifestError("project debe ser un slug en minúsculas")

    domain = _str(data, "domain").strip(".").lower()
    fqdn = _str(data, "fqdn", required=False).strip(".").lower() or f"{project}.{domain}"
    production_fqdn = _str(data, "production_fqdn", required=False).strip(".").lower()

    runner_tag = _str(data, "runner_tag")
    if runner_tag == "unset-prod-runner":
        raise ManifestError("runner_tag no puede ser el centinela")

    db_engine = (_str(data, "db_engine", required=False) or "postgres").lower()
    if db_engine not in DB_ENGINES:
        raise ManifestError(f"db_engine inválido: {db_engine}; usa {', '.join(DB_ENGINES)}")
    db_image = _str(data, "db_image", required=False) or DB_ENGINES[db_engine]["image"]
    if not re.match(r"^[a-z0-9][a-z0-9._/-]*:[A-Za-z0-9._-]+$", db_image):
        raise ManifestError("db_image debe incluir imagen y tag de versión fijado")
    if db_engine == "postgres" and ("mariadb" in db_image or "mysql" in db_image):
        raise ManifestError("db_image no corresponde a db_engine=postgres")
    if db_engine != "postgres" and "postgres" in db_image:
        raise ManifestError(f"db_image no corresponde a db_engine={db_engine}")

    return {
        "project": project,
        "client": _str(data, "client", required=False),
        "domain": domain,
        "fqdn": fqdn,
        "production_fqdn": production_fqdn,
        "runner_tag": runner_tag,
        "app_container_port": _int(data, "runtime_port", 8080),
        "health_path": _str(data, "health_path", required=False) or "/up",
        "db_engine": db_engine,
        "db_connection": DB_ENGINES[db_engine]["connection"],
        "db_port": DB_ENGINES[db_engine]["port"],
        "db_image": db_image,
        "php_version": _str(data, "php_version", required=False) or "8.3",
        "node_version": _str(data, "node_version", required=False) or "24",
        "app_host_port": _int(data, "app_host_port", 8080),
    }


def env_lines(result: dict) -> str:
    mapping = {
        "PROJECT_SLUG": result["project"],
        "PROJECT_CLIENT": result["client"],
        "DOMAIN": result["domain"],
        "FQDN": result["fqdn"],
        "PRODUCTION_FQDN": result["production_fqdn"],
        "RUNNER_TAG": result["runner_tag"],
        "APP_CONTAINER_PORT": result["app_container_port"],
        "HEALTH_PATH": result["health_path"],
        "DB_ENGINE": result["db_engine"],
        "DB_CONNECTION": result["db_connection"],
        "DB_PORT": result["db_port"],
        "DB_IMAGE": result["db_image"],
        "PHP_VERSION": result["php_version"],
        "NODE_VERSION": result["node_version"],
        "APP_HOST_PORT": result["app_host_port"],
    }
    return "\n".join(
        f"export {key}={shlex.quote(str(value))}" for key, value in mapping.items()
    ) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida deploy.yml (Laravel)")
    parser.add_argument("--file", required=True)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--env-out")
    args = parser.parse_args()
    try:
        result = validate(Path(args.file))
    except Exception as exc:  # noqa: BLE001 - salida CLI
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.env_out:
        Path(args.env_out).write_text(env_lines(result), encoding="utf-8")
        print(f"OK: {args.env_out}")
    if args.json or not args.env_out:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
