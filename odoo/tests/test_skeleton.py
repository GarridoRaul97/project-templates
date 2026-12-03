#!/usr/bin/env python3
"""Comprueba que el esqueleto del proyecto es coherente y valida."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKELETON = ROOT / "skeleton"

spec = importlib.util.spec_from_file_location("validate_manifest", ROOT / "scripts" / "validate_manifest.py")
validate_manifest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate_manifest)


class SkeletonTest(unittest.TestCase):
    def test_deploy_manifest_is_valid(self) -> None:
        result = validate_manifest.validate(
            SKELETON / "deploy.yml", SKELETON / "odoo" / "repos.yaml"
        )
        self.assertEqual(result["project"], "mi-cliente")
        self.assertTrue(result["runner_tag"].endswith("-prod-odoo"))

    def test_required_files_exist(self) -> None:
        for name in (
            "deploy.yml",
            "docker/Dockerfile.prod",
            "docker/compose.dev.yml",
            "docker-compose.prod.yml",
            ".github/workflows/ci.yml",
            ".gitignore",
            "AGENTS.md",
            "scripts/dev.sh",
            "odoo/repos.yaml",
            "odoo/repos.lock.yaml",
            "odoo/requirements.txt",
        ):
            self.assertTrue((SKELETON / name).is_file(), f"falta {name}")

    def test_compose_files_are_valid_yaml(self) -> None:
        for name in ("docker-compose.prod.yml", "docker/compose.dev.yml", ".github/workflows/ci.yml"):
            data = yaml.safe_load((SKELETON / name).read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict, name)

    def test_prod_compose_mounts_conf_and_data(self) -> None:
        data = yaml.safe_load((SKELETON / "docker-compose.prod.yml").read_text(encoding="utf-8"))
        service = data["services"]["odoo"]
        mounts = " ".join(service["volumes"])
        self.assertIn("${ODOO_CONF_FILE}", mounts)
        self.assertIn("${APP_STORAGE_DIR}", mounts)
        self.assertEqual(len(service["ports"]), 2)

    def test_skills_present(self) -> None:
        skills = {item.name for item in (SKELETON / ".ai" / "skills").glob("*.md")}
        self.assertTrue({"odoo-module.md", "testing.md", "deploy.md", "review.md"} <= skills)


if __name__ == "__main__":
    unittest.main()
