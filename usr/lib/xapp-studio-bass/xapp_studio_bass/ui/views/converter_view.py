"""Tela Conversor (doc 06 - Interface GTK3 + XApp).

Dois modos: Por URL e Por arquivo, com Gtk.StackSwitcher.
"""

from __future__ import annotations

from pathlib import Path

import gi

try:
    gi.require_version("Gdk", "3.0")
except ValueError:
    pass  # ja carregado
try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gdk, Gtk

from ..widgets.task_row import TaskRow


class ConverterView(Gtk.Box):
    """Tela de download e conversão de áudio."""

    def __init__(self, **callbacks) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_hexpand(True)
        self.set_vexpand(True)

        self.ao_convertir = callbacks.get("ao_convertir")
        self.ao_converter_arquivos = callbacks.get("ao_converter_arquivos")
        self.ao_cancelar = callbacks.get("ao_cancelar")
        self.ao_escolher_pasta = callbacks.get("ao_escolher_pasta")

        # --- Stack com dois modos ---
        self.stack = Gtk.Stack()
        self.stack.set_hexpand(True)
        self.stack.set_vexpand(True)

        switcher = Gtk.StackSwitcher()
        switcher.set_stack(self.stack)

        # Cabeçalho com o switcher
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        header_box.set_halign(Gtk.Align.CENTER)
        header_box.pack_start(switcher, True, True, 0)
        self.pack_start(header_box, False, False, 0)

        # --- Modo: Por URL ---
        pag_url = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        pag_url.set_border_width(12)
        pag_url.set_hexpand(True)
        pag_url.set_vexpand(True)

        lbl_url = Gtk.Label(label="URL do áudio:")
        lbl_url.set_halign(Gtk.Align.START)
        pag_url.pack_start(lbl_url, False, False, 0)

        self.entry_url = Gtk.Entry()
        self.entry_url.set_placeholder_text("Cole a URL aqui (YouTube, etc.)")
        self.entry_url.set_hexpand(True)
        pag_url.pack_start(self.entry_url, False, False, 0)

        btn_colar = Gtk.Button(label="Colar")
        btn_colar.connect("clicked", self._clicar_colar)
        pag_url.pack_start(btn_colar, False, False, 0)

        btn_limpar = Gtk.Button(label="Limpar URL")
        btn_limpar.connect("clicked", self._clicar_limpar_url)
        pag_url.pack_start(btn_limpar, False, False, 0)

        # Aviso de direitos autorais
        infobar = Gtk.InfoBar()
        infobar.set_message_type(Gtk.MessageType.WARNING)
        infobar.set_show_close_button(False)
        infobar.get_content_area().add(
            Gtk.Label(
                label="Baixe apenas conteúdo que você tem direito de usar. Respeite os direitos autorais."
            )
        )
        pag_url.pack_start(infobar, False, False, 0)

        self.stack.add_titled(pag_url, "url", "Por URL")

        # --- Modo: Por arquivo ---
        pag_arquivo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        pag_arquivo.set_border_width(12)
        pag_arquivo.set_hexpand(True)
        pag_arquivo.set_vexpand(True)

        btn_adicionar = Gtk.Button(label="Adicionar arquivos de áudio…")
        btn_adicionar.connect("clicked", self._clicar_adicionar_arquivos)
        pag_arquivo.pack_start(btn_adicionar, False, False, 0)

        self.lista_arquivos = Gtk.ListBox()
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)
        scrolled.add(self.lista_arquivos)
        pag_arquivo.pack_start(scrolled, True, True, 0)

        self.stack.add_titled(pag_arquivo, "arquivo", "Por arquivo")
        self.stack.connect("notify::visible-child", self._ao_mudou_modo)
        self.modo = "url"

        self.pack_start(self.stack, True, True, 0)

        # --- Formato e destino ---
        opcoes = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        opcoes.set_border_width(6)

        lbl_fmt = Gtk.Label(label="Formato:")
        opcoes.pack_start(lbl_fmt, False, False, 0)

        self.cmb_formato = Gtk.ComboBoxText()
        for fmt in ("mp3", "flac", "wav", "ogg", "m4a"):
            self.cmb_formato.append(fmt, fmt.upper())
        self.cmb_formato.set_active(0)
        opcoes.pack_start(self.cmb_formato, False, False, 0)

        self.btn_destino = Gtk.Button(label="Escolher pasta de destino…")
        self.btn_destino.connect("clicked", self._clicar_destino)
        opcoes.pack_start(self.btn_destino, False, False, 0)

        self.pack_start(opcoes, False, False, 0)

        # --- Botão Converter ---
        self.btn_converter = Gtk.Button(label="Converter")
        self.btn_converter.get_style_context().add_class("suggested-action")
        self.btn_converter.set_hexpand(True)
        self.btn_converter.connect("clicked", self._clicar_converter)
        self.pack_start(self.btn_converter, False, False, 0)

        self.lbl_estado = Gtk.Label(label="")
        self.lbl_estado.set_halign(Gtk.Align.START)
        self.lbl_estado.set_line_wrap(True)
        self.pack_start(self.lbl_estado, False, False, 0)

        # --- Lista de tarefas ativas ---
        self.lbl_tarefas = Gtk.Label(label="Tarefas")
        self.lbl_tarefas.set_halign(Gtk.Align.START)
        self.lbl_tarefas.get_style_context().add_class("title")
        self.pack_start(self.lbl_tarefas, False, False, 0)

        scrolled_tarefas = Gtk.ScrolledWindow()
        scrolled_tarefas.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled_tarefas.set_vexpand(True)
        self.box_tarefas = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        scrolled_tarefas.add(self.box_tarefas)
        self.pack_start(scrolled_tarefas, True, True, 0)

        self.tarefas: dict[int, TaskRow] = {}
        self.destino = ""
        self.arquivos_selecionados: list[str] = []

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------
    def definir_estado(self, mensagem: str, progresso: float | None = None) -> None:
        """Atualiza a mensagem de estado (chamado pelo progresso da tarefa)."""
        texto = f"{mensagem} ({progresso:.0f}%)" if progresso is not None else mensagem
        self.lbl_estado.set_text(texto)

    def _adicionar_arquivos_a_lista(self, caminhos: list[str]) -> None:
        """Preenche a aba 'Por arquivo' com os arquivos escolhidos."""
        self.modo = "arquivo"
        for caminho in caminhos:
            if caminho in self.arquivos_selecionados:
                continue
            self.arquivos_selecionados.append(caminho)
            row = Gtk.ListBoxRow()
            caixa = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            nome = Gtk.Label(label=Path(caminho).name)
            nome.set_hexpand(True)
            nome.set_halign(Gtk.Align.START)
            nome.set_ellipsize(0)  # Pango.EllipsizeMode.NONE
            caixa.pack_start(nome, True, True, 0)

            btn_remover = Gtk.Button.new_from_icon_name(
                "list-remove-symbolic", Gtk.IconSize.SMALL_TOOLBAR
            )
            btn_remover.set_tooltip_text("Remover da lista")
            btn_remover.connect("clicked", self._ao_remover_arquivo, caminho)
            caixa.pack_start(btn_remover, False, False, 0)

            row._caminho_arquivo = caminho  # type: ignore[attr-defined]
            row.add(caixa)
            row.show_all()
            self.lista_arquivos.add(row)

    def _ao_remover_arquivo(self, _btn, caminho: str) -> None:
        if caminho in self.arquivos_selecionados:
            self.arquivos_selecionados.remove(caminho)
        for row in self.lista_arquivos.get_children():
            if getattr(row, "_caminho_arquivo", None) == caminho:
                self.lista_arquivos.remove(row)
                break

    def iniciar(self) -> None:
        self.btn_converter.set_sensitive(False)

    def finalizar(self) -> None:
        self.btn_converter.set_sensitive(True)

    def definir_destino(self, pasta: str) -> None:
        self.destino = pasta

    def adicionar_tarefa(self, tarefa_id: int, titulo: str) -> None:
        row = TaskRow(tarefa_id, titulo, ao_cancelar=self._ao_cancelar_tarefa)
        self.box_tarefas.pack_start(row, False, False, 0)
        row.show_all()
        self.tarefas[tarefa_id] = row

    def atualizar_tarefa(self, tarefa_id: int, progresso: float | None, mensagem: str) -> None:
        row = self.tarefas.get(tarefa_id)
        if row:
            row.atualizar(progresso, mensagem)

    def finalizar_tarefa(self, tarefa_id: int, estado: str) -> None:
        row = self.tarefas.get(tarefa_id)
        if row:
            row.definir_estado(estado)

    # ------------------------------------------------------------------
    # Callbacks internos
    # ------------------------------------------------------------------
    def _ao_mudou_modo(self, _stack, _pspec) -> None:
        nome = self.stack.get_visible_child_name()
        if nome in ("url", "arquivo"):
            self.modo = nome

    def _clicar_colar(self, _btn) -> None:
        try:
            clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
            texto = clipboard.wait_for_text() or ""
        except Exception:
            texto = ""
        texto = texto.strip()
        self.modo = "url"
        if texto:
            self.entry_url.set_text(texto)
            self.definir_estado("URL colada da área de transferência.")
        else:
            self.definir_estado("A área de transferência não contém texto.")

    def _clicar_limpar_url(self, _btn) -> None:
        """Limpa o campo de URL."""
        self.entry_url.set_text("")
        self.definir_estado("URL limpa.")

    def _clicar_adicionar_arquivos(self, _btn) -> None:
        from ..widgets.dialogs import escolher_arquivo

        caminhos = escolher_arquivo(self.get_toplevel(), "Selecionar arquivos de áudio", mult=True)
        if isinstance(caminhos, str):
            caminhos = [caminhos]
        if caminhos:
            self._adicionar_arquivos_a_lista(caminhos)
            self.definir_estado(f"{len(caminhos)} arquivo(s) adicionado(s).")
            self.stack.set_visible_child_name("arquivo")

    def _clicar_destino(self, _btn) -> None:
        if self.ao_escolher_pasta:
            self.ao_escolher_pasta()

    def _clicar_converter(self, _btn) -> None:
        fmt = self.cmb_formato.get_active_id() or "mp3"

        if self.modo == "arquivo":
            if not self.arquivos_selecionados:
                from ..widgets.dialogs import error

                error(
                    self.get_toplevel(),
                    "Nenhum arquivo",
                    "Adicione arquivos de áudio antes de converter.",
                )
                return
            if self.ao_converter_arquivos:
                self.ao_converter_arquivos(list(self.arquivos_selecionados), fmt)
            return

        url = self.entry_url.get_text().strip()
        if not url:
            from ..widgets.dialogs import error

            error(self.get_toplevel(), "URL inválida", "Digite uma URL válida.")
            return
        if self.ao_convertir:
            self.ao_convertir(url, fmt)

    def _ao_cancelar_tarefa(self, tarefa_id: int) -> None:
        if self.ao_cancelar:
            self.ao_cancelar(tarefa_id)
