"""Tela Biblioteca (doc 06 e 11 - Interface GTK3 + Biblioteca/Historico).

Faixas com busca, ordenacao, remocao e historico de tarefas.
"""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")

from gi.repository import Gtk, Gdk

from ..widgets.dialogs import confirm, info


class LibraryView(Gtk.Box):
    """Tela de biblioteca com abas Faixas e Historico."""

    def __init__(self, **callbacks) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_hexpand(True)
        self.set_vexpand(True)

        self.ao_tocar = callbacks.get("ao_tocar")
        self.ao_adicionar_arquivo = callbacks.get("ao_adicionar_arquivo")
        self.ao_separar = callbacks.get("ao_separar")
        self.ao_abrir_pasta = callbacks.get("ao_abrir_pasta")
        self.ao_remover_registro = callbacks.get("ao_remover_registro")
        self.ao_excluir_arquivos = callbacks.get("ao_excluir_arquivos")
        self.ao_analisar = callbacks.get("ao_analisar")

        # --- Busca ---
        self.entrada_busca = Gtk.SearchEntry()
        self.entrada_busca.set_placeholder_text("Buscar por título ou artista…")
        self.entrada_busca.set_hexpand(True)
        self.pack_start(self.entrada_busca, False, False, 0)

        # --- Abas Faixas / Historico ---
        self.notebook = Gtk.Notebook()
        self.notebook.set_hexpand(True)
        self.notebook.set_vexpand(True)

        # Aba Faixas
        self.pagina_faixas = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.pagina_faixas.set_border_width(6)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)

        self.tree_faixas = Gtk.TreeView()
        self.tree_faixas.set_hexpand(True)
        self.tree_faixas.set_vexpand(True)
        self.tree_faixas.set_rules_hint(True)
        self.tree_faixas.get_selection().set_mode(Gtk.SelectionMode.SINGLE)
        scrolled.add(self.tree_faixas)
        self.pagina_faixas.pack_start(scrolled, True, True, 0)

        self.notebook.append_page(self.pagina_faixas, Gtk.Label(label="Faixas"))

        # Aba Historico
        self.pagina_historico = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.pagina_historico.set_border_width(6)

        scrolled_h = Gtk.ScrolledWindow()
        scrolled_h.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled_h.set_vexpand(True)

        self.tree_historico = Gtk.TreeView()
        self.tree_historico.set_hexpand(True)
        self.tree_historico.set_vexpand(True)
        self.tree_historico.set_rules_hint(True)
        self.tree_historico.get_selection().set_mode(Gtk.SelectionMode.SINGLE)
        scrolled_h.add(self.tree_historico)
        self.pagina_historico.pack_start(scrolled_h, True, True, 0)

        self.notebook.append_page(self.pagina_historico, Gtk.Label(label="Historico de tarefas"))

        self.pack_start(self.notebook, True, True, 0)

        # --- Botoes de acao (abaixo das tabelas) ---
        botoes = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        botoes.set_border_width(6)

        self.btn_adicionar = Gtk.Button(label="Adicionar arquivo…")
        self.btn_adicionar.connect("clicked", self._clicar_adicionar_arquivo)
        botoes.pack_start(self.btn_adicionar, False, False, 0)

        self.btn_tocar = Gtk.Button(label="Tocar")
        self.btn_tocar.set_sensitive(False)
        self.btn_tocar.connect("clicked", self._clicar_tocar)
        botoes.pack_start(self.btn_tocar, False, False, 0)

        self.btn_analisar = Gtk.Button(label="Analisar BPM/Tom")
        self.btn_analisar.set_sensitive(False)
        self.btn_analisar.connect("clicked", self._clicar_analisar)
        botoes.pack_start(self.btn_analisar, False, False, 0)

        self.btn_abrir_pasta = Gtk.Button(label="Abrir pasta")
        self.btn_abrir_pasta.set_sensitive(False)
        self.btn_abrir_pasta.connect("clicked", self._clicar_abrir_pasta)
        botoes.pack_start(self.btn_abrir_pasta, False, False, 0)

        self.btn_remover = Gtk.Button(label="Remover registro")
        self.btn_remover.set_sensitive(False)
        self.btn_remover.connect("clicked", self._clicar_remover_registro)
        botoes.pack_start(self.btn_remover, False, False, 0)

        self.btn_excluir = Gtk.Button(label="Excluir arquivo")
        self.btn_excluir.set_sensitive(False)
        self.btn_excluir.connect("clicked", self._clicar_excluir_arquivo)
        botoes.pack_start(self.btn_excluir, False, False, 0)

        botoes.pack_end(Gtk.Label(), True, True, 0)

        btn_limpar = Gtk.Button(label="Limpar historico")
        btn_limpar.connect("clicked", self._clicar_limpar_historico)
        botoes.pack_start(btn_limpar, False, False, 0)

        self.pack_start(botoes, False, False, 0)

        # --- Estado vazio ---
        self.lbl_vazio = Gtk.Label(label="Nenhuma faixa na biblioteca.")
        self.lbl_vazio.set_halign(Gtk.Align.CENTER)
        self.lbl_vazio.set_valign(Gtk.Align.CENTER)
        self.lbl_vazio.get_style_context().add_class("dim-label")
        self.pack_start(self.lbl_vazio, False, False, 0)

        # --- Estado interno ---
        self._selecao_atual: dict | None = None
        self._selecao_historico: dict | None = None

        # Conecta selecao da tabela de faixas
        sel = self.tree_faixas.get_selection()
        sel.connect("changed", self._ao_selecao_mudou_faixas)

        # Conecta selecao da tabela de historico
        sel_h = self.tree_historico.get_selection()
        sel_h.connect("changed", self._ao_selecao_mudou_historico)

        # Conecta busca
        self.entrada_busca.connect("search-changed", lambda _e: self._ao_busca_mudou())

        # Doble-clique toca
        self.tree_faixas.connect("row-activated", self._ao_duplo_clique_faixa)

        # Menu de contexto (clique direito)
        self._setup_menu_contexto()

    # ------------------------------------------------------------------
    # Menu de contexto
    # ------------------------------------------------------------------
    def _setup_menu_contexto(self) -> None:
        """Configura menu de contexto para a tabela de faixas."""
        self.menu_contexto = Gtk.Menu()

        item_tocar = Gtk.MenuItem(label="Tocar")
        item_tocar.connect("activate", lambda _i: self._clicar_tocar())
        self.menu_contexto.append(item_tocar)

        item_analisar = Gtk.MenuItem(label="Analisar BPM e tom")
        item_analisar.connect("activate", lambda _i: self._clicar_analisar())
        self.menu_contexto.append(item_analisar)

        item_separar = Gtk.MenuItem(label="Separar stems")
        item_separar.connect("activate", lambda _i: self._clicar_separar())
        self.menu_contexto.append(item_separar)

        self.menu_contexto.append(Gtk.SeparatorMenuItem())

        item_abrir = Gtk.MenuItem(label="Abrir pasta")
        item_abrir.connect("activate", lambda _i: self._clicar_abrir_pasta())
        self.menu_contexto.append(item_abrir)

        item_remover = Gtk.MenuItem(label="Remover registro")
        item_remover.connect("activate", lambda _i: self._clicar_remover_registro())
        self.menu_contexto.append(item_remover)

        item_excluir = Gtk.MenuItem(label="Excluir arquivo do disco")
        item_excluir.connect("activate", lambda _i: self._clicar_excluir_arquivo())
        self.menu_contexto.append(item_excluir)

        self.menu_contexto.show_all()

        self.tree_faixas.connect("button-press-event", self._ao_botao_pressionado)

    def _ao_botao_pressionado(self, _tree, evento) -> bool:
        if evento.type == Gdk.EventType.BUTTON_PRESS and evento.button == 3:
            self.menu_contexto.popup(None, None, None, None, evento.button, evento.time)
            return True
        return False

    def _clicar_separar(self) -> None:
        if self._selecao_atual and self.ao_separar:
            self.ao_separar(self._selecao_atual["path"])

    def _clicar_adicionar_arquivo(self, _btn=None) -> None:
        if self.ao_adicionar_arquivo:
            self.ao_adicionar_arquivo()

    # ------------------------------------------------------------------
    # Selecoes
    # ------------------------------------------------------------------
    def _ao_selecao_mudou_faixas(self, selecao) -> None:
        model, tree_iter = selecao.get_selected()
        if tree_iter is not None:
            self._selecao_atual = {
                "id": model.get_value(tree_iter, 6),
                "title": model.get_value(tree_iter, 0),
                "artist": model.get_value(tree_iter, 1),
                "path": model.get_value(tree_iter, 7),
            }
            self.btn_tocar.set_sensitive(True)
            self.btn_analisar.set_sensitive(True)
            self.btn_abrir_pasta.set_sensitive(True)
            self.btn_remover.set_sensitive(True)
            self.btn_excluir.set_sensitive(True)
        else:
            self._selecao_atual = None
            self.btn_tocar.set_sensitive(False)
            self.btn_analisar.set_sensitive(False)
            self.btn_abrir_pasta.set_sensitive(False)
            self.btn_remover.set_sensitive(False)
            self.btn_excluir.set_sensitive(False)

    def _ao_selecao_mudou_historico(self, selecao) -> None:
        model, tree_iter = selecao.get_selected()
        if tree_iter is not None:
            self._selecao_historico = {
                "id": model.get_value(tree_iter, 0),
                "titulo": model.get_value(tree_iter, 1),
                "detalhe": model.get_value(tree_iter, 2),
            }
        else:
            self._selecao_historico = None

    # ------------------------------------------------------------------
    # API publica
    # ------------------------------------------------------------------
    def mostrar_musicas(self, musicas: list[dict]) -> None:
        """musicas: lista de dict com chaves id, title, artist, duration_s,
        format, bpm, key, created_at, path."""
        modelo = Gtk.ListStore(str, str, str, str, str, str, int, str)
        self.tree_faixas.set_model(modelo)

        colunas = [
            ("Titulo", "title", 0),
            ("Artista", "artist", 1),
            ("Duracao", "duration_s", 2),
            ("Formato", "format", 3),
            ("BPM", "bpm", 4),
            ("Tom", "key", 5),
            ("ID", "id", 6),
            ("Caminho", "path", 7),
        ]

        # Remove colunas existentes
        for col in self.tree_faixas.get_columns():
            self.tree_faixas.remove_column(col)

        for _i, (titulo, chave, col_idx) in enumerate(colunas):
            renderer = Gtk.CellRendererText()
            coluna = Gtk.TreeViewColumn(titulo, renderer, text=col_idx)
            coluna.set_sort_column_id(col_idx)
            coluna.set_resizable(True)
            # Oculta colunas internas (ID, Caminho)
            if chave in ("id", "path"):
                coluna.set_visible(False)
            self.tree_faixas.append_column(coluna)

        for m in musicas:
            duracao = m.get("duration_s")
            duracao_str = self._formatar_duracao(duracao) if duracao else ""
            bpm = m.get("bpm")
            bpm_str = f"{bpm:.0f}" if bpm else ""
            modelo.append(
                [
                    m.get("title", ""),
                    m.get("artist", "") or "",
                    duracao_str,
                    m.get("format", "") or "",
                    bpm_str,
                    m.get("key", "") or "",
                    m.get("id", 0),
                    m.get("path", ""),
                ]
            )

        tem = len(musicas) > 0
        self.lbl_vazio.set_visible(not tem)

    def _formatar_duracao(self, segundos) -> str:
        try:
            s = int(float(segundos))
            m, s = divmod(s, 60)
            h, m = divmod(m, 60)
            if h > 0:
                return f"{h:02d}:{m:02d}:{s:02d}"
            return f"{m:02d}:{s:02d}"
        except (TypeError, ValueError):
            return ""

    def mostrar_historico(self, historico: list[tuple[int, str, str]]) -> None:
        """historico: lista de (id, titulo, detalhe)."""
        modelo = Gtk.ListStore(int, str, str)
        self.tree_historico.set_model(modelo)

        for col in self.tree_historico.get_columns():
            self.tree_historico.remove_column(col)

        renderer = Gtk.CellRendererText()
        col_id = Gtk.TreeViewColumn("ID", renderer, text=0)
        col_titulo = Gtk.TreeViewColumn("Titulo", renderer, text=1)
        col_detalhe = Gtk.TreeViewColumn("Detalhe", renderer, text=2)
        self.tree_historico.append_column(col_id)
        self.tree_historico.append_column(col_titulo)
        self.tree_historico.append_column(col_detalhe)

        for item in historico:
            modelo.append(list(item))

    def texto_busca(self) -> str:
        return self.entrada_busca.get_text()

    def esta_vazia(self) -> bool:
        modelo = self.tree_faixas.get_model()
        return modelo is None or len(modelo) == 0

    def rotulo_vazio(self) -> Gtk.Label:
        return self.lbl_vazio

    def filtro_selecionado(self) -> str | None:
        return None

    def mostrar_analise(self, caminho: str, texto: str) -> None:
        """Atualiza a linha da faixa com o resultado da analise."""
        pass  # Implementado nas fases posteriores

    # ------------------------------------------------------------------
    # Callbacks de acoes
    # ------------------------------------------------------------------
    def _ao_duplo_clique_faixa(self, _tree, path, _col) -> None:
        if self._selecao_atual and self.ao_tocar:
            self.ao_tocar(self._selecao_atual["path"])

    def _clicar_tocar(self, _btn=None) -> None:
        if self._selecao_atual and self.ao_tocar:
            self.ao_tocar(self._selecao_atual["path"])

    def _clicar_analisar(self, _btn=None) -> None:
        if self._selecao_atual and self.ao_analisar:
            self.ao_analisar(self._selecao_atual["path"])

    def _clicar_abrir_pasta(self, _btn=None) -> None:
        if self._selecao_atual and self.ao_abrir_pasta:
            import os

            pasta = os.path.dirname(self._selecao_atual["path"])
            self.ao_abrir_pasta(pasta)

    def _clicar_remover_registro(self, _btn=None) -> None:
        if not self._selecao_atual:
            return
        track_id = self._selecao_atual["id"]
        titulo = self._selecao_atual["title"]
        if confirm(self, "Remover registro", f'Remover "{titulo}" da biblioteca?'):
            if self.ao_remover_registro:
                self.ao_remover_registro(track_id)

    def _clicar_excluir_arquivo(self, _btn=None) -> None:
        if not self._selecao_atual:
            return
        track_id = self._selecao_atual["id"]
        titulo = self._selecao_atual["title"]
        self._selecao_atual["path"]
        if confirm(
            self,
            "Excluir arquivo",
            f'O arquivo "{titulo}" sera apagado do disco. Esta acao nao pode ser desfeita.',
        ):
            if self.ao_excluir_arquivos:
                self.ao_excluir_arquivos(track_id)

    def _clicar_limpar_historico(self, _btn=None) -> None:
        if confirm(
            self, "Limpar historico", "Todas as tarefas concluidas serao removidas. Continuar?"
        ):
            info(
                self,
                "Limpar historico",
                "Limpeza de historico sera implementada na proxima versao.",
            )
