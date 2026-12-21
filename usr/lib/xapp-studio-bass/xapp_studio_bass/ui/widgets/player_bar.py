"""Barra do player fixa no rodapé da janela (doc 06 - Interface GTK3 + XApp)."""

from __future__ import annotations

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk, Pango

from ..helpers import format_tempo


class PlayerBar(Gtk.Box):
    """Barra de reproducao sempre visível no rodapé da janela.

    Sinais/callbacks esperados (setados pela janela principal):
    - ao_tocar, ao_anterior, ao_proximo, ao_buscar, ao_mudar_volume,
      ao_mudar_mudo, ao_favoritar, ao_salvar_copia, ao_abrir_fila
    """

    def __init__(self, **callbacks) -> None:
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.set_hexpand(True)
        self.set_vexpand(False)
        # Altura fixa do footer: nunca estica na vertical junto com o stack.
        self.set_size_request(-1, 80)
        self.set_border_width(6)
        self.get_style_context().add_class("player-bar")

        # Callbacks
        self.ao_tocar = callbacks.get("ao_tocar")
        self.ao_anterior = callbacks.get("ao_anterior")
        self.ao_proximo = callbacks.get("ao_proximo")
        self.ao_buscar = callbacks.get("ao_buscar")
        self.ao_mudar_volume = callbacks.get("ao_mudar_volume")
        self.ao_mudar_mudo = callbacks.get("ao_mudar_mudo")
        self.ao_favoritar = callbacks.get("ao_favoritar")
        self.ao_salvar_copia = callbacks.get("ao_salvar_copia")
        self.ao_abrir_fila = callbacks.get("ao_abrir_fila")

        # --- Controles de transporte ---
        self.btn_anterior = Gtk.Button.new_from_icon_name(
            "media-skip-backward-symbolic", Gtk.IconSize.SMALL_TOOLBAR
        )
        self.btn_anterior.set_tooltip_text("Faixa anterior")
        self.btn_anterior.get_style_context().add_class("transport-btn")
        self.btn_anterior.connect("clicked", self._clicar_anterior)
        self.pack_start(self.btn_anterior, False, False, 0)

        self.btn_play = Gtk.Button.new_from_icon_name(
            "media-playback-start-symbolic", Gtk.IconSize.SMALL_TOOLBAR
        )
        self.btn_play.set_tooltip_text("Tocar / Pausar")
        self.btn_play.get_style_context().add_class("play-btn")
        self.btn_play.connect("clicked", self._clicar_tocar)
        self.pack_start(self.btn_play, False, False, 0)

        self.btn_proximo = Gtk.Button.new_from_icon_name(
            "media-skip-forward-symbolic", Gtk.IconSize.SMALL_TOOLBAR
        )
        self.btn_proximo.set_tooltip_text("Próxima faixa")
        self.btn_proximo.get_style_context().add_class("transport-btn")
        self.btn_proximo.connect("clicked", self._clicar_proximo)
        self.pack_start(self.btn_proximo, False, False, 0)

        # Separador
        separador = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        self.pack_start(separador, False, False, 6)

        # --- Faixa atual ---
        self.lbl_faixa = Gtk.Label(label="Nenhuma faixa selecionada")
        self.lbl_faixa.set_hexpand(True)
        self.lbl_faixa.set_halign(Gtk.Align.START)
        self.lbl_faixa.set_valign(Gtk.Align.CENTER)
        self.lbl_faixa.set_ellipsize(Pango.EllipsizeMode.END)
        self.lbl_faixa.set_max_width_chars(32)
        self.lbl_faixa.get_style_context().add_class("lbl-faixa")
        self.pack_start(self.lbl_faixa, True, True, 0)

        # --- Barra de progresso ---
        self.scale_posicao = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.scale_posicao.set_hexpand(True)
        self.scale_posicao.set_valign(Gtk.Align.CENTER)
        self.scale_posicao.set_size_request(120, -1)
        self.scale_posicao.set_draw_value(False)
        self.scale_posicao.connect("value-changed", self._ao_buscar_escala)
        self.scale_posicao.get_style_context().add_class("player-scale")
        self.pack_start(self.scale_posicao, True, True, 0)

        self.lbl_tempo_atual = Gtk.Label(label="--:--")
        self.lbl_tempo_atual.set_width_chars(5)
        self.lbl_tempo_atual.get_style_context().add_class("lbl-faixa-dim")
        self.pack_start(self.lbl_tempo_atual, False, False, 0)

        self.lbl_tempo_total = Gtk.Label(label="--:--")
        self.lbl_tempo_total.set_width_chars(5)
        self.lbl_tempo_total.get_style_context().add_class("lbl-faixa-dim")
        self.pack_start(self.lbl_tempo_total, False, False, 0)

        # --- Volume ---
        self.btn_mudo = Gtk.Button.new_from_icon_name(
            "audio-volume-high-symbolic", Gtk.IconSize.SMALL_TOOLBAR
        )
        self.btn_mudo.set_tooltip_text("Mudo")
        self.btn_mudo.get_style_context().add_class("extra-btn")
        self.btn_mudo.connect("clicked", self._clicar_mudo)
        self.pack_start(self.btn_mudo, False, False, 0)

        self.scale_volume = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 0.01)
        self.scale_volume.set_value(0.8)
        self.scale_volume.set_hexpand(False)
        self.scale_volume.set_size_request(100, -1)
        self.scale_volume.connect("value-changed", self._ao_mudar_volume_escala)
        self.scale_volume.get_style_context().add_class("volume-scale")
        self.pack_start(self.scale_volume, False, False, 0)

        # --- BPM / Tom ---
        self.lbl_analise = Gtk.Label(label="")
        self.lbl_analise.set_halign(Gtk.Align.END)
        self.lbl_analise.get_style_context().add_class("lbl-faixa-dim")
        self.pack_start(self.lbl_analise, False, False, 0)

        # --- Botões extras ---
        self.btn_mixer = Gtk.Button.new_from_icon_name(
            "audio-x-generic-symbolic", Gtk.IconSize.SMALL_TOOLBAR
        )
        self.btn_mixer.set_tooltip_text("Abrir mixer de stems")
        self.btn_mixer.get_style_context().add_class("extra-btn")
        self.pack_start(self.btn_mixer, False, False, 0)

        self.btn_copia = Gtk.Button.new_from_icon_name(
            "document-save-as-symbolic", Gtk.IconSize.SMALL_TOOLBAR
        )
        self.btn_copia.set_tooltip_text("Salvar cópia")
        self.btn_copia.get_style_context().add_class("extra-btn")
        self.btn_copia.connect("clicked", self._clicar_copia)
        self.pack_start(self.btn_copia, False, False, 0)

        self.btn_fila = Gtk.Button.new_from_icon_name(
            "view-paging-symbolic", Gtk.IconSize.SMALL_TOOLBAR
        )
        self.btn_fila.set_tooltip_text("Abrir fila / biblioteca")
        self.btn_fila.get_style_context().add_class("extra-btn")
        self.btn_fila.connect("clicked", self._clicar_fila)
        self.pack_start(self.btn_fila, False, False, 0)

        self.btn_favorito = Gtk.Button.new_from_icon_name(
            "emblem-favorite-symbolic", Gtk.IconSize.SMALL_TOOLBAR
        )
        self.btn_favorito.set_tooltip_text("Favorito")
        self.btn_favorito.get_style_context().add_class("extra-btn")
        self.btn_favorito.connect("clicked", self._clicar_favorito)
        self.pack_start(self.btn_favorito, False, False, 0)

        self._estado = "stopped"
        self._carregado = False

    # ------------------------------------------------------------------
    # Callbacks internos
    # ------------------------------------------------------------------
    def _clicar_anterior(self, _btn) -> None:
        if self.ao_anterior:
            self.ao_anterior()

    def _clicar_tocar(self, _btn) -> None:
        if self.ao_tocar:
            self.ao_tocar()

    def _clicar_proximo(self, _btn) -> None:
        if self.ao_proximo:
            self.ao_proximo()

    def _ao_buscar_escala(self, _escala) -> None:
        if self.ao_buscar:
            self.ao_buscar(self.scale_posicao.get_value())

    def _ao_mudar_volume_escala(self, _escala) -> None:
        if self.ao_mudar_volume:
            self.ao_mudar_volume(self.scale_volume.get_value())

    def _clicar_mudo(self, _btn) -> None:
        if self.ao_mudar_mudo:
            self.ao_mudar_mudo(not self._mudo())

    def _clicar_copia(self, _btn) -> None:
        if self.ao_salvar_copia:
            self.ao_salvar_copia()

    def _clicar_fila(self, _btn) -> None:
        if self.ao_abrir_fila:
            self.ao_abrir_fila()

    def _clicar_favorito(self, _btn) -> None:
        if self.ao_favoritar:
            self.ao_favoritar(not self._favorito_ativo())

    # ------------------------------------------------------------------
    # API pública (chamada pela janela principal)
    # ------------------------------------------------------------------
    def _mudo(self) -> bool:
        return self.btn_mudo.get_icon_name() == "audio-volume-muted-symbolic"

    def _favorito_ativo(self) -> bool:
        return self.btn_favorito.get_icon_name() == "emblem-favorite-symbolic"

    def definir_faixa(self, titulo: str) -> None:
        self.lbl_faixa.set_text(titulo or "Nenhuma faixa selecionada")

    def definir_tempo(self, posicao: float, duracao: float) -> None:
        self.lbl_tempo_atual.set_text(format_tempo(posicao))
        self.lbl_tempo_total.set_text(format_tempo(duracao))
        if duracao > 0:
            self.scale_posicao.set_range(0, duracao)
            self.scale_posicao.set_value(posicao)

    def _set_icon(self, btn, icon_name: str) -> None:
        """Define o ícone de um botão (GTK 3 não tem Button.set_icon_name)."""
        img = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.SMALL_TOOLBAR)
        btn.set_image(img)

    def definir_estado(self, estado: str) -> None:
        self._estado = estado
        if estado == "playing":
            self._set_icon(self.btn_play, "media-playback-pause-symbolic")
        elif estado in ("paused", "stopped", "error"):
            self._set_icon(self.btn_play, "media-playback-start-symbolic")

    def definir_carregado(self, carregado: bool) -> None:
        self._carregado = carregado
        self.btn_play.set_sensitive(carregado)
        self.btn_anterior.set_sensitive(carregado)
        self.btn_proximo.set_sensitive(carregado)

    def definir_volume(self, volume: float) -> None:
        self.scale_volume.set_value(max(0.0, min(1.0, volume)))
        icon = "audio-volume-muted-symbolic" if volume <= 0 else "audio-volume-high-symbolic"
        self._set_icon(self.btn_mudo, icon)

    def definir_mudo(self, mudo: bool) -> None:
        icon = "audio-volume-muted-symbolic" if mudo else "audio-volume-high-symbolic"
        self._set_icon(self.btn_mudo, icon)

    def definir_analise(self, analise) -> None:
        """analise: objeto com bpm e key, ou None."""
        if analise is not None:
            bpm = getattr(analise, "bpm", None)
            key = getattr(analise, "key", None)
            partes = []
            if bpm is not None:
                partes.append(f"BPM {bpm:.0f}")
            if key:
                partes.append(f"Tom {key}")
            self.lbl_analise.set_text(" · ".join(partes))
        else:
            self.lbl_analise.set_text("")

    def definir_favorito(self, favorito: bool) -> None:
        icon = "emblem-favorite" if favorito else "emblem-favorite-symbolic"
        self._set_icon(self.btn_favorito, icon)
        if favorito:
            self.btn_favorito.get_style_context().add_class("btn-favorito-ativo")
        else:
            self.btn_favorito.get_style_context().remove_class("btn-favorito-ativo")

    def definir_navegacao(self, tem_anterior: bool, tem_proximo: bool) -> None:
        self.btn_anterior.set_sensitive(tem_anterior and self._carregado)
        self.btn_proximo.set_sensitive(tem_proximo and self._carregado)
