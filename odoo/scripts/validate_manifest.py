#!/usr/bin/env python3
"""Valida el manifiesto de un proyecto Odoo y exporta variables al pipeline.

Uso:
    validate_manifest.py --file deploy.yml --json
    validate_manifest.py --file deploy.yml --repos odoo/repos.yaml --env-out manifest.env

El manifiesto (`deploy.yml`) describe el entorno; las referencias a módulos
viven en `odoo/repos.yaml` para no tener dos fuentes de verdad.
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
VERSION_RE = re.compile(r"^(\d+)\.0$")
IMAGE_RE = re.compile(r"^[a-z0-9][a-z0-9._/-]*:[A-Za-z0-9._-]+$")
RESERVED_SLUGS = {"www", "api", "admin", "npm", "mail", "smtp", "odoo"}
DEFAULT_HTTP_PORT = 8069
DEFAULT_WS_PORT = 8072
DEFAULT_HEALTH_PATH = "/web/login"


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


def _flag(data: dict, key: str) -> str:
    """Booleano opcional del manifiesto: devuelve "1" o ""."""
    raw = data.get(key)
    if raw in (None, ""):
        return ""
    return "1" if str(raw).strip().lower() in ("1", "true", "yes", "on") else ""

def _int_optional(data: dict, key: str):
    """Entero positivo opcional; vacío si no se define."""
    raw = data.get(key)
    if raw in (None, ""):
        return ""
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ManifestError("%s debe ser un entero" % key)
    if value <= 0:
        raise ManifestError("%s debe ser mayor que cero" % key)
    return value

def _size(data: dict, key: str) -> str:
    """Tamaño opcional en bytes; admite sufijos K/M/G (2G, 512M)."""
    raw = data.get(key)
    if raw in (None, ""):
        return ""
    text = str(raw).strip().upper()
    mult = 1
    if text.endswith(("K", "M", "G")):
        mult = {"K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}[text[-1]]
        text = text[:-1].strip()
    try:
        value = int(float(text) * mult)
    except (TypeError, ValueError):
        raise ManifestError("%s debe ser un entero de bytes (o llevar sufijo K/M/G)" % key)
    if value <= 0:
        raise ManifestError("%s debe ser mayor que cero" % key)
    return str(value)

def _int(data: dict, key: str, default: int) -> int:
    value = data.get(key, default)
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ManifestError(f"{key} debe ser un entero") from exc
    if not 1 <= number <= 65535:
        raise ManifestError(f"{key} fuera de rango")
    return number


def _port(data: dict, key: str, default: int, allow_zero: bool = False) -> int:
    value = _int(data, key, default)
    if allow_zero and value == 0:
        return 0
    return value


def _slug(value: str) -> str:
    slug = value.strip().lower()
    if not SLUG_RE.match(slug) or "--" in slug or slug in RESERVED_SLUGS:
        raise ManifestError(
            "project debe ser un slug en minúsculas (2-41 caracteres, sin guiones dobles "
            "ni nombres reservados)"
        )
    return slug


def _repos(path: Path | None, odoo_version: str) -> dict:
    """Lee odoo/repos.yaml y devuelve repos validados + módulos seleccionados."""
    if path is None or not path.exists():
        return {"repos": [], "local": [], "modules": []}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ManifestError(f"repos.yaml inválido: {exc}") from exc
    if not isinstance(data, dict):
        raise ManifestError("repos.yaml debe ser un objeto YAML")
    version = str(data.get("odoo_version") or odoo_version).strip()
    if version != odoo_version:
        raise ManifestError(
            f"repos.yaml declara odoo_version {version} y deploy.yml {odoo_version}"
        )
    repos = []
    modules: list[str] = []
    for index, item in enumerate(data.get("repos") or []):
        if not isinstance(item, dict):
            raise ManifestError(f"repos[{index}] debe ser un objeto")
        url = str(item.get("url") or "").strip()
        ref = str(item.get("ref") or "").strip()
        if not url or not ref:
            raise ManifestError(f"repos[{index}] necesita url y ref")
        if ".." in url:
            raise ManifestError(f"repos[{index}].url inválida: {url}")
        selected = item.get("modules") or []
        if not isinstance(selected, list) or any(not isinstance(m, str) for m in selected):
            raise ManifestError(f"repos[{index}].modules debe ser una lista de cadenas")
        modules.extend(name.strip() for name in selected if name.strip())
        repos.append({"url": url, "ref": ref, "modules": [m.strip() for m in selected]})
    local = data.get("local") or []
    if not isinstance(local, list):
        raise ManifestError("repos.yaml: local debe ser una lista")
    return {"repos": repos, "local": [str(item).strip() for item in local], "modules": modules}


def validate(path: Path, repos_path: Path | None = None) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ManifestError(f"YAML inválido: {exc}") from exc
    if not isinstance(data, dict):
        raise ManifestError("El manifiesto debe ser un objeto YAML")

    project = _slug(_str(data, "project"))
    domain = _str(data, "domain").strip(".").lower()
    fqdn = _str(data, "fqdn", required=False).strip(".").lower() or f"{project}.{domain}"
    production_fqdn = _str(data, "production_fqdn", required=False).strip(".").lower()

    runner_tag = _str(data, "runner_tag", required=False).strip()
    if runner_tag in ("", "unset-prod-runner"):
        raise ManifestError(
            "runner_tag es obligatorio y no puede ser el centinela; usa <cliente>-prod-odoo"
        )

    odoo_version = _str(data, "odoo_version")
    match = VERSION_RE.match(odoo_version)
    if not match or int(match.group(1)) < 14:
        raise ManifestError("odoo_version debe ser 14.0 o superior, con formato X.0")
    major = match.group(1)

    base_image = _str(data, "base_image")
    if not IMAGE_RE.match(base_image):
        raise ManifestError("base_image debe incluir imagen y tag de versión fijado")
    if major not in base_image.split(":")[-1]:
        raise ManifestError("base_image debe incluir la versión de Odoo en el tag")

    postgres_image = _str(data, "postgres_image", required=False) or "postgres:15"
    if not IMAGE_RE.match(postgres_image):
        raise ManifestError("postgres_image debe incluir imagen y tag de versión fijado")

    http_port = _port(data, "http_port", DEFAULT_HTTP_PORT)
    ws_port = _port(data, "ws_port", DEFAULT_WS_PORT, allow_zero=True)
    if ws_port and ws_port == http_port:
        raise ManifestError("ws_port no puede coincidir con http_port")

    enterprise = data.get("enterprise")
    enterprise_source = ""
    enterprise_ref = ""
    if isinstance(enterprise, dict):
        enterprise_source = str(enterprise.get("source") or "").strip()
        enterprise_ref = str(enterprise.get("ref") or "").strip()
        if not enterprise_source:
            raise ManifestError("enterprise.source es obligatorio si enterprise es un mapa")
        if not enterprise_ref:
            raise ManifestError("enterprise.ref es obligatorio si enterprise es un mapa")
    elif enterprise not in (False, None, "false", "no"):
        raise ManifestError("enterprise debe ser false o un mapa con source y ref")

    repos = _repos(repos_path, odoo_version)

    update_modules = data.get("odoo_update_modules") or []
    if isinstance(update_modules, str):
        update_modules = [item for item in update_modules.replace(",", " ").split() if item]
    if not isinstance(update_modules, list):
        raise ManifestError("odoo_update_modules debe ser una lista o una cadena")
    update_modules = [str(item).strip() for item in update_modules if str(item).strip()]

    shadowed = data.get("shadowed_modules") or []
    if not isinstance(shadowed, list) or any(not isinstance(item, str) for item in shadowed):
        raise ManifestError("shadowed_modules debe ser una lista de nombres de módulo")

    return {
        "project": project,
        "client": _str(data, "client", required=False),
        "domain": domain,
        "fqdn": fqdn,
        "production_fqdn": production_fqdn,
        "runner_tag": runner_tag,
        "odoo_version": odoo_version,
        "base_image": base_image,
        "postgres_image": postgres_image,
        "http_port": http_port,
        "ws_port": ws_port,
        "health_path": _str(data, "health_path", required=False) or DEFAULT_HEALTH_PATH,
        "workers_preprod": _int(data, "workers_preprod", 2),
        "workers_prod": _int(data, "workers_prod", 9),
        "max_cron_threads_preprod": _int(data, "max_cron_threads_preprod", 1),
        "max_cron_threads_prod": _int(data, "max_cron_threads_prod", 2),
        "limit_memory_hard": _size(data, "limit_memory_hard"),
        "limit_memory_soft": _size(data, "limit_memory_soft"),
        "limit_memory_hard_prod": _size(data, "limit_memory_hard_prod"),
        "limit_memory_soft_prod": _size(data, "limit_memory_soft_prod"),
        "limit_time_cpu": _int_optional(data, "limit_time_cpu"),
        "limit_time_real": _int_optional(data, "limit_time_real"),
        "limit_time_cpu_prod": _int_optional(data, "limit_time_cpu_prod"),
        "limit_time_real_prod": _int_optional(data, "limit_time_real_prod"),
        "db_maxconn": _int_optional(data, "db_maxconn"),
        "db_maxconn_prod": _int_optional(data, "db_maxconn_prod"),
        "smoke_min_modules": _int_optional(data, "smoke_min_modules"),
        "maintenance_page": _flag(data, "maintenance_page"),
        "enterprise_source": enterprise_source,
        "enterprise_ref": enterprise_ref,
        "repos": repos["repos"],
        "local_addons": repos["local"],
        "modules": repos["modules"],
        "shadowed_modules": [item.strip() for item in shadowed if item.strip()],
        "update_modules": update_modules,
    }


def env_lines(result: dict) -> str:
    mapping = {
        "PROJECT_SLUG": result["project"],
        "PROJECT_CLIENT": result["client"],
        "DOMAIN": result["domain"],
        "FQDN": result["fqdn"],
        "PRODUCTION_FQDN": result["production_fqdn"],
        "RUNNER_TAG": result["runner_tag"],
        "ODOO_VERSION": result["odoo_version"],
        "BASE_IMAGE": result["base_image"],
        "POSTGRES_IMAGE": result["postgres_image"],
        "APP_CONTAINER_PORT": result["http_port"],
        "ODOO_WS_PORT": result["ws_port"],
        "HEALTH_PATH": result["health_path"],
        "ODOO_WORKERS_PREPROD": result["workers_preprod"],
        "ODOO_WORKERS_PROD": result["workers_prod"],
        "ODOO_MAX_CRON_THREADS_PREPROD": result["max_cron_threads_preprod"],
        "ODOO_MAX_CRON_THREADS_PROD": result["max_cron_threads_prod"],
        "ENTERPRISE_SOURCE": result["enterprise_source"],
        "ENTERPRISE_REF": result["enterprise_ref"],
        "REPOS_JSON": json.dumps(result["repos"], separators=(",", ":")),
        "LOCAL_ADDONS": " ".join(result["local_addons"]),
        "ODOO_MODULES": ",".join(result["modules"]),
        "SHADOWED_MODULES": " ".join(result["shadowed_modules"]),
        "ODOO_UPDATE_MODULES": ",".join(result["update_modules"]),
        "ODOO_DB_MAXCONN": result["db_maxconn"] or "",
        "ODOO_DB_MAXCONN_PROD": result["db_maxconn_prod"] or "",
        "SMOKE_MIN_MODULES": result["smoke_min_modules"] or "",
        "MAINTENANCE_PAGE": result["maintenance_page"],
        "ODOO_LIMIT_MEMORY_HARD": result["limit_memory_hard"],
        "ODOO_LIMIT_MEMORY_SOFT": result["limit_memory_soft"],
        "ODOO_LIMIT_TIME_CPU": result["limit_time_cpu"] or "",
        "ODOO_LIMIT_TIME_REAL": result["limit_time_real"] or "",
        "ODOO_LIMIT_MEMORY_HARD_PROD": result["limit_memory_hard_prod"],
        "ODOO_LIMIT_MEMORY_SOFT_PROD": result["limit_memory_soft_prod"],
        "ODOO_LIMIT_TIME_CPU_PROD": result["limit_time_cpu_prod"] or "",
        "ODOO_LIMIT_TIME_REAL_PROD": result["limit_time_real_prod"] or "",
    }
    lines = []
    for key, value in mapping.items():
        if value == "":
            continue
        lines.append(f"export {key}={shlex.quote(str(value))}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Valida deploy.yml (Odoo)")
    parser.add_argument("--file", required=True)
    parser.add_argument("--repos", default="")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--env-out")
    args = parser.parse_args(argv)
    repos_path = Path(args.repos) if args.repos else Path(args.file).parent / "odoo" / "repos.yaml"
    try:
        result = validate(Path(args.file), repos_path)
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
