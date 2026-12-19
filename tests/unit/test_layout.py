"""Testes de regressão do layout principal (player fixo no footer).

Garante que a estrutura refatorada não volte a colocar o player como
uma coluna vertical dentro do HBox de conteúdo.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[3] / "usr" / "lib" / "xapp-studio-bass" / "xapp_studio_bass"


@pytest.mark.skipif(
    os.environ.get("DISPLAY") == "" and "GDK_BACKEND" not in os.environ,
    reason="Sem display GTK disponível",
)
def test_estrutura_raiz_com_footer_fixo():
    """O player deve ser filho do VBox raiz, fora da área de conteúdo."""
    import sys

    gi = pytest.importorskip("gi")
    gi.require_version("Gtk", "3.0")
    gi.require_version("XApp", "1.0")
    from gi.repository import Gtk

    sys.path.insert(0, str(SRC))
    from xapp_studio_bass.window import XAppStudioBassWindow

    win = XAppStudioBassWindow(application=None, backend_service=None)
    win.show_all()
    while Gtk.events_pending():
        Gtk.main_iteration()

    raiz = win.get_child()
    assert isinstance(raiz, Gtk.Box)
    assert raiz.get_orientation() == Gtk.Orientation.VERTICAL

    filhos = raiz.get_children()
    assert len(filhos) == 2, "Raiz deve ter áreas de conteúdo + player"

    area_conteudo, player = filhos
    assert area_conteudo.get_vexpand() is True
    assert isinstance(player, type(win.barra_player))
    assert player is win.barra_player
    assert player.get_vexpand() is False, "Player não deve expandir na vertical"
    assert player.get_allocated_height() <= 90, "Footer deve ter altura fixa e compacta"

    # Sidebar com largura fixa + área de conteúdo rolável
    assert win.sidebar.get_allocated_width() == 190
    scroll = win.stack.get_ancestor(Gtk.ScrolledWindow.__gtype__)
    assert scroll is not None, "O stack deve estar dentro de um ScrolledWindow"


@pytest.mark.skipif(
    os.environ.get("DISPLAY") == "" and "GDK_BACKEND" not in os.environ,
    reason="Sem display GTK disponível",
)
def test_mixer_linhas_horizontais():
    """O mixer deve usar linhas horizontais, não colunas verticais."""
    import sys

    gi = pytest.importorskip("gi")
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk

    sys.path.insert(0, str(SRC))
    from xapp_studio_bass.ui.widgets.mixer_panel import MixerPanel

    mixer = MixerPanel()
    assert mixer.get_orientation() == Gtk.Orientation.VERTICAL
    assert len(mixer.canais) == 4

    for canal in mixer.canais.values():
        linha = canal["linha"]
        assert linha.get_orientation() == Gtk.Orientation.HORIZONTAL
        assert canal["scale"].get_orientation() == Gtk.Orientation.HORIZONTAL
