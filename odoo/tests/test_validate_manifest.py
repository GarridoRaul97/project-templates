#!/usr/bin/env python3
"""Tests del validador de manifiestos Odoo (sin dependencias externas salvo PyYAML)."""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "validate_manifest.py"

spec = importlib.util.spec_from_file_location("validate_manifest", SCRIPT)
validate_manifest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate_manifest)

VALID = """
project: cliente-x
client: "Cliente X, S.L."
domain: example.com
fqdn: cliente-x.example.com
production_fqdn: cliente-x.example.org
runner_tag: cliente-x-prod-odoo
odoo_version: "17.0"
base_image: ghcr.io/myorg/odoo-base:17.0
postgres_image: postgres:15
http_port: 8069
ws_port: 8072
enterprise:
  source: myorg/enterprise-17.0
  ref: "17.0"
"""

REPOS = """
odoo_version: "17.0"
repos:
  - url: https://github.com/OCA/server-tools
    ref: "17.0"
    modules: [auditlog]
  - url: myorg/odoo-addons
    ref: "17.0"
    modules: [custom_processing_user]
local:
  - custom_addons
"""


class ManifestTest(unittest.TestCase):
    def _write(self, text: str, name: str) -> Path:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8")
        tmp.write(text)
        tmp.close()
        return Path(tmp.name)

    def test_valid_manifest(self) -> None:
        deploy = self._write(VALID, "deploy.yml")
        repos = self._write(REPOS, "repos.yaml")
        result = validate_manifest.validate(deploy, repos)
        self.assertEqual(result["project"], "cliente-x")
        self.assertEqual(result["odoo_version"], "17.0")
        self.assertEqual(result["enterprise_source"], "myorg/enterprise-17.0")
        self.assertEqual(len(result["repos"]), 2)
        self.assertEqual(result["modules"], ["auditlog", "custom_processing_user"])
        self.assertEqual(result["http_port"], 8069)
        self.assertEqual(result["ws_port"], 8072)

    def test_env_output(self) -> None:
        deploy = self._write(VALID, "deploy.yml")
        repos = self._write(REPOS, "repos.yaml")
        env = validate_manifest.env_lines(validate_manifest.validate(deploy, repos))
        self.assertIn("export PROJECT_SLUG=cliente-x", env)
        self.assertIn("export APP_CONTAINER_PORT=8069", env)
        self.assertIn("export ODOO_WS_PORT=8072", env)
        self.assertIn("export REPOS_JSON=", env)
        self.assertIn("export ODOO_MODULES=auditlog,custom_processing_user", env)

    def test_rejects_odoo_13(self) -> None:
        deploy = self._write(VALID.replace('"17.0"', '"13.0"'), "deploy.yml")
        with self.assertRaises(validate_manifest.ManifestError):
            validate_manifest.validate(deploy)

    def test_rejects_base_image_without_version(self) -> None:
        deploy = self._write(
            VALID.replace("odoo-base:17.0", "odoo-base:latest"), "deploy.yml"
        )
        with self.assertRaises(validate_manifest.ManifestError):
            validate_manifest.validate(deploy)

    def test_rejects_sentinel_runner(self) -> None:
        deploy = self._write(
            VALID.replace("cliente-x-prod-odoo", "unset-prod-runner"), "deploy.yml"
        )
        with self.assertRaises(validate_manifest.ManifestError):
            validate_manifest.validate(deploy)

    def test_rejects_enterprise_without_ref(self) -> None:
        deploy = self._write(
            VALID.replace('  ref: "17.0"\n', ""), "deploy.yml"
        )
        with self.assertRaises(validate_manifest.ManifestError):
            validate_manifest.validate(deploy)

    def test_rejects_repos_version_mismatch(self) -> None:
        deploy = self._write(VALID, "deploy.yml")
        repos = self._write(REPOS.replace('"17.0"', '"18.0"', 1), "repos.yaml")
        with self.assertRaises(validate_manifest.ManifestError):
            validate_manifest.validate(deploy, repos)

    def test_enterprise_false(self) -> None:
        deploy = self._write(VALID.replace(
            'enterprise:\n  source: myorg/enterprise-17.0\n  ref: "17.0"\n',
            "enterprise: false\n",
        ), "deploy.yml")
        result = validate_manifest.validate(deploy)
        self.assertEqual(result["enterprise_source"], "")

    def test_reserved_slug(self) -> None:
        deploy = self._write(VALID.replace("project: cliente-x", "project: odoo"), "deploy.yml")
        with self.assertRaises(validate_manifest.ManifestError):
            validate_manifest.validate(deploy)


if __name__ == "__main__":
    unittest.main()


class TuningTest(unittest.TestCase):
    def _valid(self, extra: str) -> str:
        return VALID + extra

    def test_tamano_con_sufijo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            deploy = Path(tmp) / "deploy.yml"
            deploy.write_text(self._valid("limit_memory_hard: 2G\n"))
            repos = Path(tmp) / "repos.yaml"
            repos.write_text("odoo_version: \"17.0\"\nrepos: []\nlocal: []\n")
            result = validate_manifest.validate(deploy, repos)
        self.assertEqual(result["limit_memory_hard"], "2147483648")

    def test_db_maxconn_prod_se_exporta(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            deploy = Path(tmp) / "deploy.yml"
            deploy.write_text(self._valid("db_maxconn: 8\ndb_maxconn_prod: 10\n"))
            repos = Path(tmp) / "repos.yaml"
            repos.write_text("odoo_version: \"17.0\"\nrepos: []\nlocal: []\n")
            result = validate_manifest.validate(deploy, repos)
            salida = validate_manifest.env_lines(result)
        self.assertIn("ODOO_DB_MAXCONN=8", salida)
        self.assertIn("ODOO_DB_MAXCONN_PROD=10", salida)

    def test_tamano_invalido(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            deploy = Path(tmp) / "deploy.yml"
            deploy.write_text(self._valid("limit_memory_hard: muchas\n"))
            repos = Path(tmp) / "repos.yaml"
            repos.write_text("odoo_version: \"17.0\"\nrepos: []\nlocal: []\n")
            with self.assertRaises(validate_manifest.ManifestError):
                validate_manifest.validate(deploy, repos)

    def test_smoke_min_modules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            deploy = Path(tmp) / "deploy.yml"
            deploy.write_text(self._valid("smoke_min_modules: 600\n"))
            repos = Path(tmp) / "repos.yaml"
            repos.write_text("odoo_version: \"17.0\"\nrepos: []\nlocal: []\n")
            result = validate_manifest.validate(deploy, repos)
            salida = validate_manifest.env_lines(result)
        self.assertIn("SMOKE_MIN_MODULES=600", salida)
