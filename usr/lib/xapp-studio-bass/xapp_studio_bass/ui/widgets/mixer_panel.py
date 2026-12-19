"""Painel do mixer de stems (doc 06 - Interface GTK3 + XApp).

Um canal por stem: volume vertical, mudo (M) e solo (S).
"""

from __future__ import annotations

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk  # noqa: E402

STEMS = [("vocals", "Vocais"), ("drums", "Bateria"), ("bass", "Baixo"), ("other", "Outros")]


class MixerPanel(Gtk.Box):
    """Mixer com um canal vertical por stem."""

    def __init__(self, ao_mudar_volume_stem=None, ao_mudar_mudo_stem=None, ao_mudar_solo_stem=None) -> None:
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.set_hexpand(True)
        self.set_vexpand(False)
        self.set_border_width(6)

        self.ao_mudar_volume_stem = ao_mudar_volume_stem
        self.ao_mudar_mudo_stem = ao_mudar_mudo_stem
        self.ao_mudar_solo_stem = ao_mudar_solo_stem

        self.canais: dict[str, dict] = {}

        # Título
        lbl_titulo = Gtk.Label(label="Mixer de stems")
        lbl_titulo.get_style_context().add_class("title")
        self.pack_start(lbl_titulo, False, False, 0)

        for kind, nome in STEMS:
            canal = self._criar_canal(kind, nome)
            self.canais[kind] = canal
            self.pack_start(canal["box"], True, True, 0)

    def _criar_canal(self, kind: str, nome: str) -> dict:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_hexpand(True)
        box.set_vexpand(True)

        lbl_nome = Gtk.Label(label=nome)
        lbl_nome.set_halign(Gtk.Align.CENTER)
        box.pack_start(lbl_nome, False, False, 0)

        scale = Gtk.Scale.new_with_range(Gtk.Orientation.VERTICAL, 0, 1.5, 0.1)
        scale.set_value(1.0)
        scale.set_inverted(True)
        scale.set_vexpand(True)
        scale.set_size_request(60, 120)
        scale.connect("value-changed", lambda s: self._ao_volume(kind, s.get_value()))
        box.pack_start(scale, True, True, 0)

        btn_mudo = Gtk.ToggleButton(label="M")
        btn_mudo.set_tooltip_text(f"Mudo: {nome}")
        btn_mudo.connect("toggled", lambda b: self._ao_mudo(kind, b.get_active()))
        box.pack_start(btn_mudo, False, False, 0)

        btn_solo = Gtk.ToggleButton(label="S")
        btn_solo.set_tooltip_text(f"Solo: {nome}")
        btn_solo.connect("toggled", lambda b: self._ao_solo(kind, b.get_active()))
        box.pack_start(btn_solo, False, False, 0)

        return {"box": box, "scale": scale, "btn_mudo": btn_mudo, "btn_solo": btn_solo}

    def _ao_volume(self, kind: str, valor: float) -> None:
        if self.ao_mudar_volume_stem:
            self.ao_mudar_volume_stem(kind, valor)

    def _ao_mudo(self, kind: str, mudo: bool) -> None:
        if self.ao_mudar_mudo_stem:
            self.ao_mudar_mudo_stem(kind, mudo)

    def _ao_solo(self, kind: str, solo: bool) -> None:
        if self.ao_mudar_solo_stem:
            self.ao_mudar_solo_stem(kind, solo)

    def definir_volumes(self, volumes: dict[str, float]) -> None:
        """Atualiza as escalas com os valores atuais (sem disparar callbacks)."""
        for kind, valor in volumes.items():
            if kind in self.canais:
                scale = self.canais[kind]["scale"]
                handler_ids = scale.handler_block_by_func(lambda s: self._ao_volume(kind, s.get_value()))
                scale.set_value(max(0.0, min(1.5, valor)))
                for h in handler_ids:
                    scale.handler_unblock(h)

    def set_visivel(self, visivel: bool) -> None:
        self.set_visible(visivel)
