#!/usr/bin/env python3
"""Lee un commit del lock de referencias.

Uso:
    lock_commit.py --lock odoo/repos.lock.yaml --enterprise
    lock_commit.py --lock odoo/repos.lock.yaml --url myorg/odoo-addons
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Commit fijado en repos.lock.yaml")
    parser.add_argument("--lock", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--enterprise", action="store_true")
    group.add_argument("--url", default="")
    args = parser.parse_args(argv)
    path = Path(args.lock)
    if not path.is_file():
        return 0
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if args.enterprise:
        enterprise = data.get("enterprise") or {}
        print(enterprise.get("commit") or "")
        return 0
    repos = data.get("repos") or {}
    entry = repos.get(args.url) or {}
    if not entry:
        sys.stderr.write(f"AVISO: {args.url} no está en el lock\n")
    print(entry.get("commit") or "")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
