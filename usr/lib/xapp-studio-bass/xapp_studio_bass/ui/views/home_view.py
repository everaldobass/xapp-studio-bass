"""Tela Início (doc 06 - Interface GTK3 + XApp).

Playlist da fila de reprodução, mixer e análise na barra inferior.
"""

from __future__ import annotations

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk  # noqa: E402


class HomeView(Gtk.Box):
    """Tela inicial: playlist + mixer fixo no rodapé."""

    def __init__(self, **callbacks) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_hexpand(True)
        self.set_vexpand(True)

        self.ao_tocar = callbacks.get("ao_tocar")
        self.ao_separar = callbacks.get("ao_separar")
        self.ao_excluir = callbacks.get("ao_excluir")
        self.ao_salvar_copia = callbacks.get("ao_salvar_copia")
        self.ao_abrir_arquivo = callbacks.get("ao_abrir_arquivo")
        self.ao_analisar = callbacks.get("ao_analisar")
        self.ao_mudar_volume_stem = callbacks.get("ao_mudar_volume_stem")

        # --- Área rolável com a playlist ---
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)

        self.lista = Gtk.ListBox()
        self.lista.set_selection_mode(Gtk.SelectionMode.SINGLE)
        scrolled.add(self.lista)
        self.pack_start(scrolled, True, True, 0)

        # --- Estado vazio ---
        self.lbl_vazio = Gtk.Label(label="Nenhuma faixa na biblioteca.")
        self.lbl_vazio.set_halign(Gtk.Align.CENTER)
        self.lbl_vazio.set_valign(Gtk.Align.CENTER)
        self.lbl_vazio.get_style_context().add_class("dim-label")
        self.pack_start(self.lbl_vazio, False, False, 0)

        # --- Mixer fixo no rodapé ---
        from ..widgets.mixer_panel import MixerPanel
        self.mixer = MixerPanel(
            ao_mudar_volume_stem=self.ao_mudar_volume_stem,
        )
        self.mixer.set_visivel(False)
        self.pack_start(self.mixer, False, False, 0)

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------
    def mostrar_musicas(self, musicas: list[tuple[str, str]]) -> None:
        """musicas: lista de (titulo, caminho)."""
        # Limpa
        for filho in self.lista.get_children():
            self.lista.remove(filho)

        tem_musicas = len(musicas) > 0
        self.lbl_vazio.set_visible(not tem_musicas)

        for titulo, caminho in musicas:
            linha = Gtk.ListBoxRow()
            caixa = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            caixa.set_hexpand(True)
            caixa.set_border_width(6)

            lbl = Gtk.Label(label=titulo)
            lbl.set_halign(Gtk.Align.START)
            lbl.set_hexpand(True)
            lbl.set_tooltip_text(caminho)
            caixa.pack_start(lbl, True, True, 0)

            btn_tocar = Gtk.Button.new_from_icon_name("media-playback-start-symbolic", Gtk.IconSize.SMALL_TOOLBAR)
            btn_tocar.set_tooltip_text("Tocar")
            btn_tocar.connect("clicked", lambda _b, c=caminho: self._ao_tocar_musica(c))
            caixa.pack_start(btn_tocar, False, False, 0)

            btn_separar = Gtk.Button.new_from_icon_name("audio-x-generic-symbolic", Gtk.IconSize.SMALL_TOOLBAR)
            btn_separar.set_tooltip_text("Separar stems")
            btn_separar.connect("clicked", lambda _b, c=caminho: self._ao_separar_musica(c))
            caixa.pack_start(btn_separar, False, False, 0)

            linha.add(caixa)
            self.lista.add(linha)

        self.lista.show_all()

    def _ao_tocar_musica(self, caminho: str) -> None:
        if self.ao_tocar:
            self.ao_tocar(caminho)

    def _ao_separar_musica(self, caminho: str) -> None:
        if self.ao_separar:
            self.ao_separar(caminho)

    def definir_analisando(self, analisando: bool) -> None:
        pass  # Implementado nas fases posteriores

    def definir_analise(self, analise) -> None:
        pass

    def definir_mixer(self, stems) -> None:
        self.mixer.set_visivel(stems is not None and len(stems) > 0)

    def definir_volumes_stems(self, volumes: dict) -> None:
        self.mixer.definir_volumes(volumes)

    def esta_vazia(self) -> bool:
        return self.lista.get_children() == []
