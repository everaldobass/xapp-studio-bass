"""Testes de arquivos .ui e validação de interface (doc 06 - Interface GTK3 + XApp)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

UI_DIR = Path(__file__).resolve().parents[2] / "usr" / "share" / "xapp-studio-bass" / "views"


@pytest.mark.skipif(os.environ.get("DISPLAY") == "" and "GDK_BACKEND" not in os.environ,
                    reason="Sem display GTK disponível")
def test_window_ui_carrega():
    """O arquivo window.ui deve carregar com Gtk.Builder."""
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk

    builder = Gtk.Builder()
    builder.add_from_file(str(UI_DIR / "window.ui"))
    window = builder.get_object("main-window")
    assert window is not None
    assert window.get_title() == "XApp Studio Bass"
