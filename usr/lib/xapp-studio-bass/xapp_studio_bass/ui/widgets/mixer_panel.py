"""Painel do mixer de stems (doc 06 - Interface GTK3 + XApp).

Uma LINHA HORIZONTAL por stem: rótulo + slider horizontal + valor em %,
seguido dos botões de mudo (M) e solo (S). Nenhum filho força expansão
vertical — o painel mantém altura compacta.
"""

from __future__ import annotations

import logging

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk

_logger = logging.getLogger(__name__)

STEMS = [("vocals", "Vocais"), ("drums", "Bateria"), ("bass", "Baixo"), ("other", "Outros")]


class MixerPanel(Gtk.Box):
    """Mixer compacto com uma linha horizontal por stem."""

    def __init__(
        self, ao_mudar_volume_stem=None, ao_mudar_mudo_stem=None, ao_mudar_solo_stem=None
    ) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.set_hexpand(True)
        self.set_vexpand(False)
        self.set_border_width(6)
        self.get_style_context().add_class("mixer-panel")

        self.ao_mudar_volume_stem = ao_mudar_volume_stem
        self.ao_mudar_mudo_stem = ao_mudar_mudo_stem
        self.ao_mudar_solo_stem = ao_mudar_solo_stem

        self.canais: dict[str, dict] = {}

        for kind, nome in STEMS:
            canal = self._criar_canal(kind, nome)
            self.canais[kind] = canal
            self.pack_start(canal["linha"], False, False, 0)

    def _criar_canal(self, kind: str, nome: str) -> dict:
        """Cria uma linha horizontal: rótulo + slider + % + M/S."""
        linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        linha.set_hexpand(True)
        linha.set_vexpand(False)
        linha.get_style_context().add_class("mixer-row")

        lbl_nome = Gtk.Label(label=nome)
        lbl_nome.set_width_chars(10)
        lbl_nome.set_halign(Gtk.Align.START)
        lbl_nome.set_valign(Gtk.Align.CENTER)
        lbl_nome.get_style_context().add_class("mixer-label")
        linha.pack_start(lbl_nome, False, False, 0)

        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1.5, 0.01)
        scale.set_value(1.0)
        scale.set_hexpand(True)
        scale.set_vexpand(False)
        scale.set_valign(Gtk.Align.CENTER)
        scale.set_draw_value(False)
        scale.set_size_request(120, -1)
        scale.get_style_context().add_class("mixer-scale")
        handler = scale.connect(
            "value-changed", lambda s, k=kind: self._ao_volume(k, s.get_value(), s)
        )
        linha.pack_start(scale, True, True, 0)

        lbl_valor = Gtk.Label(label="100%")
        lbl_valor.set_width_chars(5)
        lbl_valor.set_halign(Gtk.Align.END)
        lbl_valor.set_valign(Gtk.Align.CENTER)
        lbl_valor.get_style_context().add_class("mixer-value")
        linha.pack_start(lbl_valor, False, False, 0)

        btn_mudo = Gtk.ToggleButton(label="M")
        btn_mudo.set_tooltip_text(f"Mudo: {nome}")
        btn_mudo.set_valign(Gtk.Align.CENTER)
        btn_mudo.get_style_context().add_class("mixer-btn-m")
        btn_mudo.connect("toggled", lambda b, k=kind: self._ao_mudo(k, b.get_active()))
        linha.pack_start(btn_mudo, False, False, 0)

        btn_solo = Gtk.ToggleButton(label="S")
        btn_solo.set_tooltip_text(f"Solo: {nome}")
        btn_solo.set_valign(Gtk.Align.CENTER)
        btn_solo.get_style_context().add_class("mixer-btn-s")
        btn_solo.connect("toggled", lambda b, k=kind: self._ao_solo(k, b.get_active()))
        linha.pack_start(btn_solo, False, False, 0)

        return {
            "linha": linha,
            "scale": scale,
            "handler": handler,
            "lbl_valor": lbl_valor,
            "btn_mudo": btn_mudo,
            "btn_solo": btn_solo,
        }

    def _ao_volume(self, kind: str, valor: float, scale=None) -> None:
        """Atualiza o rótulo de % e notifica o callback (se não estiver bloqueado)."""
        canal = self.canais.get(kind)
        if canal is not None:
            canal["lbl_valor"].set_text(f"{round(valor * 100)}%")
        if self.ao_mudar_volume_stem:
            self.ao_mudar_volume_stem(kind, valor)

    def _ao_mudo(self, kind: str, mudo: bool) -> None:
        if self.ao_mudar_mudo_stem:
            self.ao_mudar_mudo_stem(kind, mudo)

    def _ao_solo(self, kind: str, solo: bool) -> None:
        if self.ao_mudar_solo_stem:
            self.ao_mudar_solo_stem(kind, solo)

    def definir_volumes(self, volumes: dict[str, float]) -> None:
        """Atualiza as escalas e os rótulos (sem disparar callbacks)."""
        for kind, valor in volumes.items():
            if kind not in self.canais:
                continue
            canal = self.canais[kind]
            scale = canal["scale"]
            handler = canal["handler"]
            # Bloqueia apenas o handler deste slider para evitar loop.
            scale.handler_block(handler)
            valor = max(0.0, min(1.5, valor))
            scale.set_value(valor)
            scale.handler_unblock(handler)
            canal["lbl_valor"].set_text(f"{round(valor * 100)}%")

    def set_visivel(self, visivel: bool) -> None:
        self.set_visible(visivel)

    def set_habilitado(self, habilitado: bool) -> None:
        """Habilita ou desabilita todos os controles do mixer (sliders, M, S)."""
        _logger.info(
            "MixerPanel.set_habilitado: %s, canais=%s", habilitado, list(self.canais.keys())
        )
        for kind, canal in self.canais.items():
            canal["scale"].set_sensitive(habilitado)
            canal["btn_mudo"].set_sensitive(habilitado)
            canal["btn_solo"].set_sensitive(habilitado)
