"""Tela Separar Stems (única interface unificada).

Tela que reúne playlist, reprodução, separação de stems e Mixer de Stems.

Layout:
- Playlist na parte superior (músicas da Biblioteca com botões Tocar,
  Separar Stems e Remover da Biblioteca)
- Lista de arquivos processados (stems) com fundo verde escuro
- Mixer de stems abaixo da playlist (canais Vocais, Bateria, Baixo, Outros)
- Status do processamento na parte inferior

Após a unificação, os campos Faixa, Escolher arquivo, Modelo e Dispositivo
não aparecem nesta interface. A separação utiliza o arquivo da música
selecionada na playlist e o modelo/dispositivo de Configurações → Separação.
"""

from __future__ import annotations

from pathlib import Path

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk, Pango

from ..widgets.dialogs import confirm


class _StemRow(Gtk.ListBoxRow):
    """Linha de um stem processado: nome + botao de reproducao + indicador de selecao."""

    def __init__(self, kind: str, caminho: str, ao_tocar=None) -> None:
        super().__init__()
        self.kind = kind
        self.caminho = caminho
        self.selecionado = False
        self.ao_tocar = ao_tocar

        caixa = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        caixa.set_border_width(6)
        caixa.set_hexpand(True)

        # Nome do stem à esquerda
        lbl_nome = Gtk.Label(label=kind.title())
        lbl_nome.set_halign(Gtk.Align.START)
        lbl_nome.set_hexpand(True)
        lbl_nome.get_style_context().add_class("stem-nome")
        caixa.pack_start(lbl_nome, True, True, 0)

        # Botao de reproducao à direita
        btn_tocar = Gtk.Button.new_from_icon_name(
            "media-playback-start-symbolic", Gtk.IconSize.SMALL_TOOLBAR
        )
        btn_tocar.set_tooltip_text(f"Ouvir {kind.title()}")
        btn_tocar.connect("clicked", self._ao_tocar)
        caixa.pack_start(btn_tocar, False, False, 0)

        self.add(caixa)
        self._atualizar_estilo()

    def _atualizar_estilo(self) -> None:
        """Aplica fundo verde escuro e contorno azul/ciano quando selecionado."""
        ctx = self.get_style_context()
        ctx.remove_class("stem-selecionado")
        ctx.remove_class("stem-normal")
        if self.selecionado:
            ctx.add_class("stem-selecionado")
        else:
            ctx.add_class("stem-normal")

    def set_selecionado(self, valor: bool) -> None:
        self.selecionado = valor
        self._atualizar_estilo()

    def _ao_tocar(self, _btn) -> None:
        if self.ao_tocar:
            self.ao_tocar(self.caminho)


class StemsView(Gtk.Box):
    """Tela unificada Separar Stems: playlist + reproducao + separacao + Mixer."""

    def __init__(self, **callbacks) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_hexpand(True)
        self.set_vexpand(True)

        self.ao_tocar = callbacks.get("ao_tocar")
        self.ao_separar = callbacks.get("ao_separar")
        self.ao_remover = callbacks.get("ao_remover")
        self.ao_cancelar = callbacks.get("ao_cancelar")
        self.ao_instalar_componente = callbacks.get("ao_instalar_componente")
        self.ao_mudar_volume_stem = callbacks.get("ao_mudar_volume_stem")
        self.ao_mudar_mudo_stem = callbacks.get("ao_mudar_mudo_stem")
        self.ao_mudar_solo_stem = callbacks.get("ao_mudar_solo_stem")

        # ===================================================================
        # Playlist (parte superior) - musicas da Biblioteca
        # Segue o mesmo padrao da tela Biblioteca: titulo com banner + faixas abaixo
        # ===================================================================
        # Container da secao PlayList (igual ao padrão da Biblioteca: border_width)
        secao_playlist = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        secao_playlist.set_border_width(6)
        secao_playlist.set_hexpand(True)
        secao_playlist.set_vexpand(True)

        # Titulo com banner
        lbl_playlist = Gtk.Label(label="PlayList")
        lbl_playlist.set_halign(Gtk.Align.START)
        lbl_playlist.set_valign(Gtk.Align.START)
        lbl_playlist.set_size_request(60, 32)
        lbl_playlist.get_style_context().add_class("banner-playlist")
        secao_playlist.pack_start(lbl_playlist, False, False, 0)

        # Card container da playlist (apenas esta area rola)
        card_playlist = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        card_playlist.get_style_context().add_class("card-playlist")
        card_playlist.set_hexpand(True)
        card_playlist.set_vexpand(True)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)
        scrolled.set_size_request(-1, 400)

        self.lista = Gtk.ListBox()
        self.lista.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.lista.get_style_context().add_class("playlist")
        scrolled.add(self.lista)
        card_playlist.pack_start(scrolled, True, True, 0)

        secao_playlist.pack_start(card_playlist, True, True, 0)

        self.pack_start(secao_playlist, True, True, 0)

        # Estado vazio
        self.lbl_vazio = Gtk.Label(label="Nenhuma faixa na biblioteca.")
        self.lbl_vazio.set_halign(Gtk.Align.CENTER)
        self.lbl_vazio.set_valign(Gtk.Align.CENTER)
        self.lbl_vazio.get_style_context().add_class("dim-label")
        self.pack_start(self.lbl_vazio, False, False, 0)

        # ===================================================================
        # InfoBar de componentes ausentes
        # ===================================================================
        self.infobar = Gtk.InfoBar()
        self.infobar.set_message_type(Gtk.MessageType.WARNING)
        self.infobar.set_show_close_button(False)
        self.lbl_aviso = Gtk.Label(
            label="O Demucs não está instalado. A separação de stems está indisponível."
        )
        self.btn_instalar = Gtk.Button(label="Instalar componente")
        self.btn_instalar.connect("clicked", self._clicar_instalar)
        self.infobar.get_content_area().pack_start(self.lbl_aviso, False, False, 0)
        self.infobar.get_action_area().pack_start(self.btn_instalar, False, False, 0)
        self.infobar.set_visible(False)
        self.pack_start(self.infobar, False, False, 0)

        # ===================================================================
        # Arquivos Processados + Mixer de Stems (bloco fixo, nao rola)
        # ===================================================================
        card_mixer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        card_mixer.get_style_context().add_class("card-mixer")
        card_mixer.set_hexpand(True)
        card_mixer.set_vexpand(False)

        # Cabecalho do card: titulo + status
        box_header_stems = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box_header_stems.set_hexpand(True)

        lbl_lista = Gtk.Label(label="Arquivos Processados:")
        lbl_lista.set_halign(Gtk.Align.START)
        lbl_lista.get_style_context().add_class("titulo-secao")
        box_header_stems.pack_start(lbl_lista, True, True, 0)

        self.lbl_status_stems = Gtk.Label(label="")
        self.lbl_status_stems.set_halign(Gtk.Align.END)
        self.lbl_status_stems.get_style_context().add_class("status-processamento")
        box_header_stems.pack_start(self.lbl_status_stems, False, False, 0)

        card_mixer.pack_start(box_header_stems, False, False, 0)

        # Lista de arquivos processados (sem scroll - so a playlist rola)
        self.lista_stems = Gtk.ListBox()
        self.lista_stems.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.lista_stems.get_style_context().add_class("lista-stems")
        card_mixer.pack_start(self.lista_stems, False, False, 0)

        # Container interno do Mixer de Stems (scroll apenas dentro da faixa de musica)
        from ..widgets.mixer_panel import MixerPanel

        container_mixer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        container_mixer.get_style_context().add_class("mixer-container")
        container_mixer.set_hexpand(True)
        container_mixer.set_vexpand(False)

        scrolled_mixer = Gtk.ScrolledWindow()
        scrolled_mixer.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled_mixer.set_vexpand(False)
        scrolled_mixer.set_size_request(-1, 200)

        self.mixer_panel = MixerPanel(
            ao_mudar_volume_stem=self.ao_mudar_volume_stem,
            ao_mudar_mudo_stem=self.ao_mudar_mudo_stem,
            ao_mudar_solo_stem=self.ao_mudar_solo_stem,
        )
        self.mixer_panel.get_style_context().add_class("mixer-panel")
        # Mixer sempre visível; inicialmente desabilitado até haver stems separados
        self.mixer_panel.set_habilitado(False)
        scrolled_mixer.add(self.mixer_panel)
        container_mixer.pack_start(scrolled_mixer, False, False, 0)

        card_mixer.pack_start(container_mixer, False, False, 0)
        self.pack_start(card_mixer, False, False, 0)

        # ===================================================================
        # Status do processamento (5.6) - parte inferior esquerda
        # ===================================================================
        self.lbl_estado = Gtk.Label(label="Aguardando processamento.")
        self.lbl_estado.set_halign(Gtk.Align.START)
        self.lbl_estado.get_style_context().add_class("status-processamento")
        self.pack_start(self.lbl_estado, False, False, 0)

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------
    def mostrar_musicas(self, musicas: list) -> None:
        """Mostra as músicas da Biblioteca na playlist.

        Aceita lista de dict (chaves title/path) ou lista de tuplas (titulo, caminho).
        """
        from pathlib import Path

        # Limpa
        for filho in self.lista.get_children():
            self.lista.remove(filho)

        # Normaliza para lista de tuplas (titulo, caminho)
        musicas_normalizadas = []
        for m in musicas:
            if isinstance(m, dict):
                musicas_normalizadas.append((m.get("title", ""), m.get("path", "")))
            else:
                musicas_normalizadas.append((m[0], m[1]))

        # Filtra apenas arquivos que existem no disco
        musicas_existentes = []
        for titulo, caminho in musicas_normalizadas:
            if Path(caminho).exists():
                musicas_existentes.append((titulo, caminho))

        tem_musicas = len(musicas_existentes) > 0
        self.lbl_vazio.set_visible(not tem_musicas)

        for titulo, caminho in musicas_existentes:
            linha = Gtk.ListBoxRow()
            linha.get_style_context().add_class("playlist-item")
            caixa = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            caixa.set_hexpand(True)
            caixa.set_border_width(6)

            lbl = Gtk.Label(label=titulo)
            lbl.set_halign(Gtk.Align.START)
            lbl.set_hexpand(True)
            lbl.set_tooltip_text(caminho)
            lbl.set_ellipsize(Pango.EllipsizeMode.END)
            caixa.pack_start(lbl, True, True, 0)

            btn_tocar = Gtk.Button.new_from_icon_name(
                "media-playback-start-symbolic", Gtk.IconSize.SMALL_TOOLBAR
            )
            btn_tocar.set_tooltip_text("Tocar")
            btn_tocar.get_style_context().add_class("transport-btn")
            btn_tocar.connect("clicked", lambda _b, c=caminho: self._ao_tocar_musica(c))
            caixa.pack_start(btn_tocar, False, False, 0)

            btn_separar = Gtk.Button.new_from_icon_name(
                "audio-x-generic-symbolic", Gtk.IconSize.SMALL_TOOLBAR
            )
            btn_separar.set_tooltip_text("Separar stems")
            btn_separar.get_style_context().add_class("extra-btn")
            btn_separar.connect("clicked", lambda _b, c=caminho: self._ao_separar_musica(c))
            caixa.pack_start(btn_separar, False, False, 0)

            btn_remover = Gtk.Button.new_from_icon_name(
                "edit-delete-symbolic", Gtk.IconSize.SMALL_TOOLBAR
            )
            btn_remover.set_tooltip_text("Remover da biblioteca")
            btn_remover.get_style_context().add_class("extra-btn")
            btn_remover.connect("clicked", lambda _b, c=caminho: self._ao_remover_musica(c))
            caixa.pack_start(btn_remover, False, False, 0)

            linha.add(caixa)
            self.lista.add(linha)

        self.lista.show_all()

    def definir_estado(self, mensagem: str, progresso: int | None = None) -> None:
        """Atualiza o status do processamento (5.6)."""
        if progresso is not None:
            self.lbl_estado.set_text(f"{mensagem} ({progresso}%)")
        else:
            self.lbl_estado.set_text(mensagem)

    def mostrar_ambiente(self, texto: str, cuda: bool = False) -> None:
        self.lbl_estado.set_text(texto)

    def mostrar_stems(self, stems: list[dict]) -> None:
        """Mostra os arquivos processados na lista (5.4).

        stem: dict com 'kind', 'path', 'duracao'.
        """
        # Limpa lista atual
        for filho in self.lista_stems.get_children():
            self.lista_stems.remove(filho)

        self.stems_por_kind: dict[str, str] = {}

        for s in stems:
            kind = s.get("kind", "")
            caminho = s.get("path", "")
            self.stems_por_kind[kind] = caminho

            row = _StemRow(kind, caminho, ao_tocar=self.ao_tocar)
            self.lista_stems.add(row)

            # Seleciona o primeiro stem por padrao
            if kind == "vocals":
                row.set_selecionado(True)

        self.lista_stems.show_all()

    def definir_mixer(self, stems) -> None:
        """Habilita ou desabilita o mixer conforme houver stems separados."""
        habilitado = stems is not None and len(stems) > 0
        self.mixer_panel.set_habilitado(habilitado)

    def definir_volumes_stems(self, volumes: dict) -> None:
        """Atualiza os volumes e rotulos do mixer (5.5)."""
        self.mixer_panel.definir_volumes(volumes)

    def set_componentes_disponiveis(self, disponiveis: bool) -> None:
        """Mostra/oculta o aviso conforme a presença real do Demucs no venv."""
        self.infobar.set_visible(not disponiveis)
        self.lbl_aviso.set_text(
            "O Demucs não está instalado. A separação de stems está indisponível."
        )
        self.btn_instalar.set_sensitive(True)
        self.btn_instalar.set_label("Instalar componente")

    def mostrar_instalacao(self, mensagem: str) -> None:
        """Feedback imediato enquanto o pip roda em background."""
        self.definir_estado(mensagem)
        self.btn_instalar.set_sensitive(False)
        self.btn_instalar.set_label("Instalando…")

    # ------------------------------------------------------------------
    # Callbacks internos da playlist
    # ------------------------------------------------------------------
    def _ao_tocar_musica(self, caminho: str) -> None:
        if self.ao_tocar:
            self.ao_tocar(caminho)

    def _ao_separar_musica(self, caminho: str) -> None:
        if self.ao_separar:
            self.ao_separar(caminho)

    def _ao_remover_musica(self, caminho: str) -> None:
        """Remove uma faixa da biblioteca pelo caminho."""
        if not self.ao_remover:
            return
        titulo = caminho
        if confirm(self, "Remover da biblioteca", f'Remover "{titulo}" da biblioteca?'):
            self.ao_remover(caminho)

    # ------------------------------------------------------------------
    # Callbacks internos (separacao)
    # ------------------------------------------------------------------
    def _clicar_instalar(self, _btn) -> None:
        """Instala o componente de separação sem sair desta tela."""
        if not self.ao_instalar_componente:
            self.definir_estado("Instalação indisponível nesta sessão.")
            return
        self.mostrar_instalacao(
            "Instalando Demucs (torch CPU + librosa podem levar alguns minutos)…"
        )
        self.ao_instalar_componente("separation")

    def _ao_tocar_stem(self, caminho: str) -> None:
        if self.ao_tocar:
            self.ao_tocar(caminho)

    def _ao_exportar_stem(self, caminho: str) -> None:
        pass  # Implementado na Fase 7

    def _ao_abrir_mixer(self, caminho: str) -> None:
        pass  # Implementado na Fase 7