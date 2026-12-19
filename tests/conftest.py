"""Configuracao do pytest.

Forca GTK 3.0 antes de qualquer outro modulo, para evitar conflito
com versao 4.0 que pode ser carregada indiretamente.
"""

from __future__ import annotations

import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "usr" / "lib" / "xapp-studio-bass"))


def pytest_configure(config):
    config.addinivalue_line("markers", "optional: testes que requerem dependencias opcionais")
