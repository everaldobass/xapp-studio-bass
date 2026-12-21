"""Utilitarios de UI (doc 06 - Interface GTK3 + XApp).

Carregamento de .ui, ícones, formatacao de tempo.
Diálogos e seletores de arquivo/pasta ficam em ui/widgets/dialogs.py.
"""

from __future__ import annotations

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk


def load_ui(caminho_ui: str) -> Gtk.Builder:
    """Carrega um arquivo .ui com Gtk.Builder."""
    builder = Gtk.Builder()
    builder.add_from_path(caminho_ui)
    return builder


def icon_name_simbolico(nome_base: str) -> str:
    """Retorna o nome do icone simbolico a partir do nome base."""
    return f"{nome_base}-symbolic"


def format_tempo(segundos: float | None) -> str:
    """Formata segundos como MM:SS ou HH:MM:SS."""
    if segundos is None or segundos < 0:
        return "--:--"
    segundos = int(segundos)
    h, resto = divmod(segundos, 3600)
    m, s = divmod(resto, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"
