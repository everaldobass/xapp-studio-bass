"""Teste de dependencia entre camadas (doc 05 - Arquitetura).

Verifica que ui nao importa infrastructure nem services diretamente.
"""

from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[3] / "usr" / "lib" / "xapp-studio-bass" / "xapp_studio_bass"


def _imports(arquivo: Path) -> list[str]:
    tree = ast.parse(arquivo.read_text())
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module:
                imports.append(node.module)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
    return imports


def test_ui_nao_importa_infrastructure_nem_services():
    ui_dir = SRC / "ui"
    for py in ui_dir.rglob("*.py"):
        mods = _imports(py)
        proibidos = [
            m
            for m in mods
            if m
            and (
                m.startswith("xapp_studio_bass.infrastructure")
                or m.startswith("xapp_studio_bass.services")
            )
        ]
        assert not proibidos, f"{py} importa camadas proibidas: {proibidos}"
