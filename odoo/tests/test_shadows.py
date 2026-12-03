#!/usr/bin/env python3
"""Tests de la detección de módulos sombreados."""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "check_shadows.py"
spec = importlib.util.spec_from_file_location("check_shadows", SCRIPT)
check_shadows = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_shadows)


def make_module(root: Path, name: str) -> None:
    path = root / name
    path.mkdir(parents=True, exist_ok=True)
    (path / "__manifest__.py").write_text("{'name': '%s'}\n" % name, encoding="utf-8")


class ShadowTest(unittest.TestCase):
    def test_detecta_colision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom, oca, enterprise = root / "custom", root / "oca", root / "enterprise"
            make_module(custom, "invoice_merging")
            make_module(oca, "invoice_merging")
            make_module(custom, "product_generic_offer")
            make_module(oca, "mis_builder")
            collisions = check_shadows.scan(custom, [oca, enterprise])
            self.assertEqual([item["module"] for item in collisions], ["invoice_merging"])

    def test_colision_entre_varios_repos(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom, oca, enterprise = root / "custom", root / "oca", root / "enterprise"
            make_module(custom, "web")
            make_module(enterprise, "web")
            collisions = check_shadows.scan(custom, [oca, enterprise])
            self.assertEqual(len(collisions), 1)
            self.assertIn("enterprise", collisions[0]["shadowed"])

    def test_sin_colisiones(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom, oca = root / "custom", root / "oca"
            make_module(custom, "custom_mod")
            make_module(oca, "mis_builder")
            self.assertEqual(check_shadows.scan(custom, [oca]), [])

    def test_directorios_inexistentes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom = root / "custom"
            make_module(custom, "solo_custom")
            self.assertEqual(check_shadows.scan(custom, [root / "no_existe"]), [])

    def test_main_falla_sin_allowlist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom, oca = root / "custom", root / "oca"
            make_module(custom, "invoice_merging")
            make_module(oca, "invoice_merging")
            code = check_shadows.main(["--custom", str(custom), "--path", str(oca)])
            self.assertEqual(code, 1)

    def test_main_permite_con_allowlist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom, oca = root / "custom", root / "oca"
            make_module(custom, "invoice_merging")
            make_module(oca, "invoice_merging")
            code = check_shadows.main(
                ["--custom", str(custom), "--path", str(oca), "--allow", "invoice_merging"]
            )
            self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
