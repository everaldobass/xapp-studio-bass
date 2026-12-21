"""Tela Player (doc 06 - Interface GTK3 + XApp).

Playlist da fila de reprodução, mixer de stems e análise na barra inferior.
"""

from __future__ import annotations

import logging

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk

from ..widgets.dialogs import confirm

_logger = logging.getLogger(__name__)


class HomeView(Gtk.Box):
    """Tela inicial: playlist + mixer fixo no rodapé."""

    def __init__(self, **callbacks) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_hexpand(True)
        self.set_vexpand(True)

        self.ao_tocar = callbacks.get("ao_tocar")
        self.ao_separar = callbacks.get("ao_separar")
        self.ao_remover = callbacks.get("ao_remover")
        self.ao_excluir = callbacks.get("ao_excluir")
        self.ao_salvar_copia = callbacks.get("ao_salvar_copia")
        self.ao_abrir_arquivo = callbacks.get("ao_abrir_arquivo")
        self.ao_analisar = callbacks.get("ao_analisar")
        self.ao_mudar_volume_stem = callbacks.get("ao_mudar_volume_stem")
        self.ao_mudar_mudo_stem = callbacks.get("ao_mudar_mudo_stem")
        self.ao_mudar_solo_stem = callbacks.get("ao_mudar_solo_stem")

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

        # --- Status de processamento (separação de stems) ---
        self.lbl_estado = Gtk.Label(label="")
        self.lbl_estado.set_halign(Gtk.Align.START)
        self.lbl_estado.get_style_context().add_class("status-processamento")
        self.pack_start(self.lbl_estado, False, False, 0)

        # --- Mixer fixo no rodapé (sempre visível, habilitado apenas após separação) ---
        from ..widgets.mixer_panel import MixerPanel

        self.mixer = MixerPanel(
            ao_mudar_volume_stem=self.ao_mudar_volume_stem,
            ao_mudar_mudo_stem=self.ao_mudar_mudo_stem,
            ao_mudar_solo_stem=self.ao_mudar_solo_stem,
        )
        # Mixer sempre visível; inicialmente desabilitado até haver stems separados
        self.mixer.set_visivel(True)
        self.mixer.set_habilitado(False)
        self.pack_start(self.mixer, False, False, 0)

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------
    def mostrar_musicas(self, musicas: list[tuple[str, str]]) -> None:
        """musicas: lista de (titulo, caminho). So mostra arquivos que existem no disco."""
        from pathlib import Path

        # Limpa
        for filho in self.lista.get_children():
            self.lista.remove(filho)

        # Filtra apenas arquivos que existem no disco
        musicas_existentes = []
        for titulo, caminho in musicas:
            if Path(caminho).exists():
                musicas_existentes.append((titulo, caminho))

        tem_musicas = len(musicas_existentes) > 0
        self.lbl_vazio.set_visible(not tem_musicas)

        for titulo, caminho in musicas_existentes:
            linha = Gtk.ListBoxRow()
            caixa = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            caixa.set_hexpand(True)
            caixa.set_border_width(6)

            lbl = Gtk.Label(label=titulo)
            lbl.set_halign(Gtk.Align.START)
            lbl.set_hexpand(True)
            lbl.set_tooltip_text(caminho)
            caixa.pack_start(lbl, True, True, 0)

            btn_tocar = Gtk.Button.new_from_icon_name(
                "media-playback-start-symbolic", Gtk.IconSize.SMALL_TOOLBAR
            )
            btn_tocar.set_tooltip_text("Tocar")
            btn_tocar.connect("clicked", lambda _b, c=caminho: self._ao_tocar_musica(c))
            caixa.pack_start(btn_tocar, False, False, 0)

            btn_separar = Gtk.Button.new_from_icon_name(
                "audio-x-generic-symbolic", Gtk.IconSize.SMALL_TOOLBAR
            )
            btn_separar.set_tooltip_text("Separar stems")
            btn_separar.connect("clicked", lambda _b, c=caminho: self._ao_separar_musica(c))
            caixa.pack_start(btn_separar, False, False, 0)

            btn_remover = Gtk.Button.new_from_icon_name(
                "edit-delete-symbolic", Gtk.IconSize.SMALL_TOOLBAR
            )
            btn_remover.set_tooltip_text("Remover da biblioteca")
            btn_remover.connect("clicked", lambda _b, c=caminho: self._ao_remover_musica(c))
            caixa.pack_start(btn_remover, False, False, 0)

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

    def definir_estado(self, mensagem: str, progresso: int | None = None) -> None:
        """Atualiza o status do processamento de separação na tela Player."""
        if progresso is not None:
            self.lbl_estado.set_text(f"{mensagem} ({progresso}%)")
        else:
            self.lbl_estado.set_text(mensagem)

    def definir_mixer(self, stems) -> None:
        """Habilita ou desabilita o mixer conforme houver stems separados."""
        habilitado = stems is not None and len(stems) > 0
        _logger.info(
            "definir_mixer: stems=%s, habilitado=%s, mixer_visible=%s",
            stems,
            habilitado,
            self.mixer.get_visible(),
        )
        self.mixer.set_habilitado(habilitado)

    def definir_volumes_stems(self, volumes: dict) -> None:
        self.mixer.definir_volumes(volumes)

    def _ao_remover_musica(self, caminho: str) -> None:
        """Remove uma faixa da biblioteca pelo caminho."""
        if not self.ao_remover:
            return
        # Encontra o titulo pelo caminho para mostrar na confirmacao
        titulo = caminho
        # O callback ao_remover recebe o caminho e resolve o track_id na janela
        if confirm(self, "Remover da biblioteca", f'Remover "{titulo}" da biblioteca?'):
            self.ao_remover(caminho)
