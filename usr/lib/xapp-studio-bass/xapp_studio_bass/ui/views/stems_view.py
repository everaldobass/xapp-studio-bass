"""Tela Separar Stems (doc 06 - Interface GTK3 + XApp)."""

from __future__ import annotations

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk


class StemsView(Gtk.Box):
    """Tela de separação de stems com Demucs."""

    def __init__(self, **callbacks) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_hexpand(True)
        self.set_vexpand(True)

        self.ao_separar = callbacks.get("ao_separar")
        self.ao_cancelar = callbacks.get("ao_cancelar")
        self.ao_tocar = callbacks.get("ao_tocar")
        self.ao_instalar_componente = callbacks.get("ao_instalar_componente")

        # --- Seletor de faixa ---
        box_faixa = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box_faixa.set_border_width(6)

        lbl = Gtk.Label(label="Faixa:")
        box_faixa.pack_start(lbl, False, False, 0)

        self.cmb_faixa = Gtk.ComboBoxText()
        self.cmb_faixa.set_hexpand(True)
        box_faixa.pack_start(self.cmb_faixa, True, True, 0)

        btn_procurar = Gtk.Button(label="Escolher arquivo…")
        btn_procurar.connect("clicked", self._clicar_procurar)
        box_faixa.pack_start(btn_procurar, False, False, 0)

        self.pack_start(box_faixa, False, False, 0)

        # --- Modelo e dispositivo ---
        box_opcoes = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box_opcoes.set_border_width(6)

        lbl_modelo = Gtk.Label(label="Modelo:")
        box_opcoes.pack_start(lbl_modelo, False, False, 0)

        self.cmb_modelo = Gtk.ComboBoxText()
        self.cmb_modelo.append("htdemucs", "HT Demucs (padrão)")
        self.cmb_modelo.append("htdemucs_ft", "HT Demucs fine-tuned")
        self.cmb_modelo.append("mdx_extra", "MDX Extra")
        self.cmb_modelo.set_active(0)
        box_opcoes.pack_start(self.cmb_modelo, False, False, 0)

        lbl_disp = Gtk.Label(label="Dispositivo:")
        box_opcoes.pack_start(lbl_disp, False, False, 0)

        self.cmb_dispositivo = Gtk.ComboBoxText()
        self.cmb_dispositivo.append("auto", "Automático")
        self.cmb_dispositivo.append("cpu", "CPU")
        self.cmb_dispositivo.append("gpu", "GPU")
        self.cmb_dispositivo.set_active(0)
        box_opcoes.pack_start(self.cmb_dispositivo, False, False, 0)

        self.pack_start(box_opcoes, False, False, 0)

        # --- InfoBar de componentes ausentes ---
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
        # Gtk.Box.show_all() da janela volta a mostrar todos os filhos; o estado
        # real e reaplicado por Window._atualizar_disponibilidade_stems().
        self.pack_start(self.infobar, False, False, 0)

        # --- Botão Separar ---
        self.btn_separar = Gtk.Button(label="Separar stems")
        self.btn_separar.get_style_context().add_class("suggested-action")
        self.btn_separar.set_hexpand(True)
        self.btn_separar.connect("clicked", self._clicar_separar)
        self.pack_start(self.btn_separar, False, False, 0)

        # --- Resultado ---
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)
        self.box_resultado = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        scrolled.add(self.box_resultado)
        self.pack_start(scrolled, True, True, 0)

        self.lbl_estado = Gtk.Label(label="")
        self.lbl_estado.set_halign(Gtk.Align.START)
        self.pack_start(self.lbl_estado, False, False, 0)

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------
    def definir_estado(self, mensagem: str, progresso: int | None = None) -> None:
        if progresso is not None:
            self.lbl_estado.set_text(f"{mensagem} ({progresso}%)")
        else:
            self.lbl_estado.set_text(mensagem)

    def iniciar(self) -> None:
        self.btn_separar.set_sensitive(False)

    def finalizar(self) -> None:
        self.btn_separar.set_sensitive(True)

    def mostrar_ambiente(self, texto: str, cuda: bool = False) -> None:
        self.lbl_estado.set_text(texto)

    def mostrar_stems(self, stems: list[dict]) -> None:
        """stem: dict com 'kind', 'path', 'duracao'."""
        for filho in self.box_resultado.get_children():
            self.box_resultado.remove(filho)

        for s in stems:
            linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            linha.set_border_width(6)

            lbl = Gtk.Label(label=s.get("kind", ""))
            lbl.set_hexpand(True)
            linha.pack_start(lbl, True, True, 0)
            caminho_stem = s.get("path")

            btn_tocar = Gtk.Button.new_from_icon_name(
                "media-playback-start-symbolic", Gtk.IconSize.SMALL_TOOLBAR
            )
            btn_tocar.set_tooltip_text("Ouvir stem")
            btn_tocar.connect("clicked", lambda _b, p=caminho_stem: self._ao_tocar_stem(p))
            linha.pack_start(btn_tocar, False, False, 0)

            btn_exportar = Gtk.Button.new_from_icon_name(
                "document-save-as-symbolic", Gtk.IconSize.SMALL_TOOLBAR
            )
            btn_exportar.set_tooltip_text("Exportar stem")
            btn_exportar.connect("clicked", lambda _b, p=caminho_stem: self._ao_exportar_stem(p))
            linha.pack_start(btn_exportar, False, False, 0)

            btn_mixer = Gtk.Button.new_from_icon_name(
                "audio-x-generic-symbolic", Gtk.IconSize.SMALL_TOOLBAR
            )
            btn_mixer.set_tooltip_text("Abrir no mixer")
            btn_mixer.connect("clicked", lambda _b, p=caminho_stem: self._ao_abrir_mixer(p))
            linha.pack_start(btn_mixer, False, False, 0)

            self.box_resultado.pack_start(linha, False, False, 0)

        self.box_resultado.show_all()

    def set_componentes_disponiveis(self, disponiveis: bool) -> None:
        """Mostra/oculta o aviso conforme a presença real do Demucs no venv."""
        self.infobar.set_visible(not disponiveis)
        self.lbl_aviso.set_text(
            "O Demucs não está instalado. A separação de stems está indisponível."
        )
        self.btn_instalar.set_sensitive(True)
        self.btn_instalar.set_label("Instalar componente")
        self.btn_separar.set_sensitive(disponiveis)

    def mostrar_instalacao(self, mensagem: str) -> None:
        """Feedback imediato enquanto o pip roda em background."""
        self.definir_estado(mensagem)
        self.btn_instalar.set_sensitive(False)
        self.btn_instalar.set_label("Instalando…")

    # ------------------------------------------------------------------
    # Callbacks internos
    # ------------------------------------------------------------------
    def _clicar_procurar(self, _btn) -> None:
        from ..widgets.dialogs import escolher_arquivo

        caminho = escolher_arquivo(self.get_toplevel(), "Selecionar arquivo de áudio")
        if caminho:
            nome = caminho.split("/")[-1]
            self.cmb_faixa.append(caminho, nome)
            self.cmb_faixa.set_active_id(caminho)

    def _clicar_instalar(self, _btn) -> None:
        """Instala o componente de separação sem sair desta tela."""
        if not self.ao_instalar_componente:
            self.definir_estado("Instalação indisponível nesta sessão.")
            return
        self.mostrar_instalacao(
            "Instalando Demucs (torch CPU + librosa podem levar alguns minutos)…"
        )
        self.ao_instalar_componente("separation")

    def _clicar_separar(self, _btn) -> None:
        iter_ = self.cmb_faixa.get_active_iter()
        if iter_ is None:
            self.definir_estado("Selecione uma faixa primeiro.")
            return
        modelo = self.cmb_modelo.get_active_id() or "htdemucs"
        dispositivo = self.cmb_dispositivo.get_active_id() or "auto"
        if self.ao_separar:
            self.ao_separar(modelo, dispositivo)

    def _ao_tocar_stem(self, caminho: str) -> None:
        if self.ao_tocar:
            self.ao_tocar(caminho)

    def _ao_exportar_stem(self, caminho: str) -> None:
        pass  # Implementado na Fase 7

    def _ao_abrir_mixer(self, caminho: str) -> None:
        pass  # Implementado na Fase 7
