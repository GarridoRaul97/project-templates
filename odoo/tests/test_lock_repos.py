#!/usr/bin/env python3
"""Tests del generador de repos.lock.yaml (usa repositorios git locales)."""
from __future__ import annotations

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "lock_repos.py"
spec = importlib.util.spec_from_file_location("lock_repos", SCRIPT)
lock_repos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lock_repos)

DEPLOY = """
project: demo
client: Demo
runner_tag: demo-prod-odoo
odoo_version: "17.0"
base_image: odoo:17.0
enterprise:
  source: {enterprise}
  ref: "17.0"
"""

REPOS = """
odoo_version: "17.0"
repos:
  - url: {repo}
    ref: "17.0"
    modules: []
local:
  - custom_addons
"""


def make_repo(root: Path) -> tuple[Path, str]:
    repo = root / "modulo"
    repo.mkdir()
    (repo / "README.md").write_text("demo\n")
    subprocess.run(["git", "init", "-q", "-b", "17.0"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True
    ).stdout.strip()
    return repo, sha


class LockTest(unittest.TestCase):
    def test_lock_local_repos(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, sha = make_repo(root)
            deploy = root / "deploy.yml"
            repos = root / "repos.yaml"
            deploy.write_text(DEPLOY.format(enterprise=repo.as_posix()), encoding="utf-8")
            repos.write_text(REPOS.format(repo=repo.as_posix()), encoding="utf-8")
            data = lock_repos.lock(deploy, repos)
            self.assertEqual(data["odoo_version"], "17.0")
            self.assertEqual(data["repos"][repo.as_posix()]["commit"], sha)
            self.assertEqual(data["enterprise"]["commit"], sha)
            self.assertEqual(data["unresolved"], [])
            text = lock_repos.render(data)
            self.assertIn("repos:", text)
            self.assertIn(sha, text)
            self.assertIn("enterprise:", text)

    def test_unresolved_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            deploy = root / "deploy.yml"
            repos = root / "repos.yaml"
            deploy.write_text(DEPLOY.format(enterprise="no/existe"), encoding="utf-8")
            repos.write_text(REPOS.format(repo="/no/existe"), encoding="utf-8")
            data = lock_repos.lock(deploy, repos)
            self.assertEqual(len(data["unresolved"]), 2)

    def test_render_without_enterprise(self) -> None:
        data = {
            "odoo_version": "17.0",
            "locked_at": "2026-01-01T00:00:00+00:00",
            "repos": {},
            "enterprise": None,
            "unresolved": [],
        }
        text = lock_repos.render(data)
        self.assertIn("repos: {}", text)
        self.assertIn("enterprise: false", text)


if __name__ == "__main__":
    unittest.main()
