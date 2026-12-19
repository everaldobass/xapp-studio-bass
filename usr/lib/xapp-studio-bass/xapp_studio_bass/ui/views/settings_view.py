"""Tela Configurações (doc 06 e 12 - Interface GTK3 + GSettings).

StackSidebar com 7 abas: Geral, Download, Conversão, Reprodução,
Separação, Componentes, Avançado.
"""

from __future__ import annotations

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado

from gi.repository import Gtk

from ...config.settings import AppSettings


class SettingsView(Gtk.Box):
    """Tela de configurações com StackSidebar."""

    def __init__(self, **callbacks) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_hexpand(True)
        self.set_vexpand(True)

        self.ao_alterar_pasta = callbacks.get("ao_alterar_pasta")
        self.ao_alterar_preferencia = callbacks.get("ao_alterar_preferencia")
        self.ao_limpar_cache = callbacks.get("ao_limpar_cache")
        self.ao_abrir_logs = callbacks.get("ao_abrir_logs")
        self.ao_instalar_componente = callbacks.get("ao_instalar_componente")
        self.ao_remover_componente = callbacks.get("ao_remover_componente")
        self.ao_detectar_hardware = callbacks.get("ao_detectar_hardware")

        self.settings = AppSettings()

        # --- StackSidebar principal ---
        self.stack_sidebar = Gtk.StackSidebar()
        self.stack = Gtk.Stack()
        self.stack.set_hexpand(True)
        self.stack.set_vexpand(True)

        caixa_principal = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        caixa_principal.set_hexpand(True)
        caixa_principal.set_vexpand(True)
        caixa_principal.pack_start(self.stack_sidebar, False, False, 0)
        caixa_principal.pack_start(self.stack, True, True, 0)
        self.stack_sidebar.set_stack(self.stack)

        self.pack_start(caixa_principal, True, True, 0)

        # --- Abas ---
        self._aba_geral()
        self._aba_download()
        self._aba_conversao()
        self._aba_reproducao()
        self._aba_separacao()
        self._aba_componentes()
        self._aba_avancado()

    # ------------------------------------------------------------------
    # Abas individuais
    # ------------------------------------------------------------------
    def _aba_geral(self) -> None:
        pagina = Gtk.Grid()
        pagina.set_column_homogeneous(False)
        pagina.set_column_spacing(12)
        pagina.set_row_spacing(12)
        pagina.set_border_width(12)

        row = 0
        # Pasta da biblioteca
        lbl = Gtk.Label(label="Pasta da biblioteca:")
        lbl.set_halign(Gtk.Align.START)
        pagina.attach(lbl, 0, row, 1, 1)

        btn_pasta = Gtk.Button(label="Escolher pasta…")
        btn_pasta.connect("clicked", self._clicar_pasta_biblioteca)
        pagina.attach(btn_pasta, 1, row, 1, 1)
        row += 1

        # Tarefas em paralelo
        lbl2 = Gtk.Label(label="Tarefas em paralelo:")
        lbl2.set_halign(Gtk.Align.START)
        pagina.attach(lbl2, 0, row, 1, 1)

        spin = Gtk.SpinButton()
        spin.set_range(1, 4)
        spin.set_value(self.settings.get("max-parallel-tasks") or 2)
        spin.connect("value-changed", self._ao_spin_parallel)
        pagina.attach(spin, 1, row, 1, 1)
        row += 1

        # Notificações
        sw_notif = Gtk.Switch()
        sw_notif.set_active(self.settings.get("notify-on-finish") or True)
        sw_notif.connect("notify::active", self._ao_switch_notify)
        lbl3 = Gtk.Label(label="Notificar ao concluir tarefas")
        lbl3.set_halign(Gtk.Align.START)
        pagina.attach(lbl3, 0, row, 1, 1)
        pagina.attach(sw_notif, 1, row, 1, 1)

        self.stack.add_titled(pagina, "geral", "Geral")

    def _aba_download(self) -> None:
        pagina = Gtk.Grid()
        pagina.set_column_spacing(12)
        pagina.set_row_spacing(12)
        pagina.set_border_width(12)

        lbl = Gtk.Label(label="Pasta de downloads:")
        lbl.set_halign(Gtk.Align.START)
        pagina.attach(lbl, 0, 0, 1, 1)

        btn_pasta = Gtk.Button(label="Escolher pasta…")
        btn_pasta.connect("clicked", self._clicar_pasta_downloads)
        pagina.attach(btn_pasta, 1, 0, 1, 1)

        sw = Gtk.Switch()
        sw.set_active(self.settings.get("analyze-after-download") or False)
        sw.connect("notify::active", self._ao_switch_analise)
        lbl2 = Gtk.Label(label="Analisar BPM e tom após baixar")
        lbl2.set_halign(Gtk.Align.START)
        pagina.attach(lbl2, 0, 1, 1, 1)
        pagina.attach(sw, 1, 1, 1, 1)

        self.stack.add_titled(pagina, "download", "Download")

    def _aba_conversao(self) -> None:
        pagina = Gtk.Grid()
        pagina.set_column_spacing(12)
        pagina.set_row_spacing(12)
        pagina.set_border_width(12)

        lbl = Gtk.Label(label="Formato de saída:")
        lbl.set_halign(Gtk.Align.START)
        pagina.attach(lbl, 0, 0, 1, 1)

        cmb = Gtk.ComboBoxText()
        for fmt in ("mp3", "flac", "wav", "ogg", "m4a"):
            cmb.append(fmt, fmt.upper())
        atual = self.settings.get("output-format") or "mp3"
        cmb.set_active_id(atual)
        cmb.connect("changed", self._ao_cmb_formato)
        pagina.attach(cmb, 1, 0, 1, 1)

        sw = Gtk.Switch()
        sw.set_active(self.settings.get("write-tags") or True)
        sw.connect("notify::active", self._ao_switch_tags)
        lbl2 = Gtk.Label(label="Gravar tags nos arquivos")
        lbl2.set_halign(Gtk.Align.START)
        pagina.attach(lbl2, 0, 1, 1, 1)
        pagina.attach(sw, 1, 1, 1, 1)

        self.stack.add_titled(pagina, "conversao", "Conversão")

    def _aba_reproducao(self) -> None:
        pagina = Gtk.Grid()
        pagina.set_column_spacing(12)
        pagina.set_row_spacing(12)
        pagina.set_border_width(12)

        sw = Gtk.Switch()
        sw.set_active(self.settings.get("accurate-seek") or False)
        sw.connect("notify::active", self._ao_switch_busca_precisa)
        lbl = Gtk.Label(label="Busca precisa")
        lbl.set_halign(Gtk.Align.START)
        pagina.attach(lbl, 0, 0, 1, 1)
        pagina.attach(sw, 1, 0, 1, 1)

        sw2 = Gtk.Switch()
        sw2.set_active(self.settings.get("restore-queue") or True)
        sw2.connect("notify::active", self._ao_switch_restore_queue)
        lbl2 = Gtk.Label(label="Restaurar fila ao abrir")
        lbl2.set_halign(Gtk.Align.START)
        pagina.attach(lbl2, 0, 1, 1, 1)
        pagina.attach(sw2, 1, 1, 1, 1)

        self.stack.add_titled(pagina, "reproducao", "Reprodução")

    def _aba_separacao(self) -> None:
        pagina = Gtk.Grid()
        pagina.set_column_spacing(12)
        pagina.set_row_spacing(12)
        pagina.set_border_width(12)

        lbl = Gtk.Label(label="Modelo de separação:")
        lbl.set_halign(Gtk.Align.START)
        pagina.attach(lbl, 0, 0, 1, 1)

        cmb = Gtk.ComboBoxText()
        for m in ("htdemucs", "htdemucs_ft", "mdx_extra"):
            cmb.append(m, m.replace("_", " ").title())
        atual = self.settings.get("separation-model") or "htdemucs"
        cmb.set_active_id(atual)
        cmb.connect("changed", self._ao_cmb_modelo)
        pagina.attach(cmb, 1, 0, 1, 1)

        lbl2 = Gtk.Label(label="Dispositivo:")
        lbl2.set_halign(Gtk.Align.START)
        pagina.attach(lbl2, 0, 1, 1, 1)

        cmb2 = Gtk.ComboBoxText()
        for d in ("auto", "cpu", "gpu"):
            cmb2.append(d, d.title())
        atual2 = self.settings.get("separation-device") or "auto"
        cmb2.set_active_id(atual2)
        cmb2.connect("changed", self._ao_cmb_dispositivo)
        pagina.attach(cmb2, 1, 1, 1, 1)

        sw = Gtk.Switch()
        sw.set_active(self.settings.get("separation-fallback-cpu") or True)
        sw.connect("notify::active", self._ao_switch_fallback_cpu)
        lbl3 = Gtk.Label(label="Voltar para CPU em caso de erro na GPU")
        lbl3.set_halign(Gtk.Align.START)
        pagina.attach(lbl3, 0, 2, 1, 1)
        pagina.attach(sw, 1, 2, 1, 1)

        btn_detectar = Gtk.Button(label="Detectar hardware")
        btn_detectar.connect("clicked", self._clicar_detectar_hardware)
        pagina.attach(btn_detectar, 1, 3, 1, 1)

        self.lbl_hardware = Gtk.Label(label="")
        self.lbl_hardware.set_halign(Gtk.Align.START)
        pagina.attach(self.lbl_hardware, 0, 4, 2, 1)

        self.stack.add_titled(pagina, "separacao", "Separação")

    def _aba_componentes(self) -> None:
        """Aba Componentes: tabela de componentes com instalação via pip."""
        pagina = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        pagina.set_border_width(12)

        lbl = Gtk.Label(label="Componentes opcionais")
        lbl.get_style_context().add_class("title")
        pagina.pack_start(lbl, False, False, 0)

        # Texto explicativo
        lbl_ajuda = Gtk.Label(
            "Componentes pesados (yt-dlp atualizado, PyTorch, Demucs, librosa) "
            "são instalados sob demanda no diretório do usuário."
        )
        lbl_ajuda.set_halign(Gtk.Align.START)
        lbl_ajuda.set_line_wrap(True)
        lbl_ajuda.set_hexpand(True)
        lbl_ajuda.get_style_context().add_class("dim-label")
        pagina.pack_start(lbl_ajuda, False, False, 0)

        # Tabela de componentes
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_hexpand(True)
        scrolled.set_vexpand(True)

        self.box_componentes = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        scrolled.add(self.box_componentes)
        pagina.pack_start(scrolled, True, True, 0)

        # Área de saída do pip (recolhível)
        self.expander_saida = Gtk.Expander()
        self.expander_saida.set_label("Saída da instalação")
        self.expander_saida.set_expanded(False)
        self.txt_saida = Gtk.TextView()
        self.txt_saida.set_editable(False)
        self.txt_saida.set_monospace(True)
        self.txt_saida.set_hexpand(True)
        self.txt_saida.set_vexpand(True)
        buf = self.txt_saida.get_buffer()
        buf.set_text("")
        self.expander_saida.add(self.txt_saida)
        pagina.pack_start(self.expander_saida, False, False, 0)

        # Barra de progresso
        self.progresso_instalacao = Gtk.ProgressBar()
        self.progresso_instalacao.set_show_text(True)
        self.progresso_instalacao.set_fraction(0.0)
        self.progresso_instalacao.set_text("")
        pagina.pack_start(self.progresso_instalacao, False, False, 0)

        # Botão diagnóstico
        btn_diagnostico = Gtk.Button(label="Diagnóstico completo")
        btn_diagnostico.connect("clicked", self._clicar_diagnostico)
        pagina.pack_start(btn_diagnostico, False, False, 0)

        self.stack.add_titled(pagina, "componentes", "Componentes")

    def _aba_avancado(self) -> None:
        pagina = Gtk.Grid()
        pagina.set_column_spacing(12)
        pagina.set_row_spacing(12)
        pagina.set_border_width(12)

        row = 0
        # URL do índice PyTorch
        lbl = Gtk.Label(label="URL do índice PyTorch:")
        lbl.set_halign(Gtk.Align.START)
        pagina.attach(lbl, 0, row, 1, 1)

        entry = Gtk.Entry()
        entry.set_text(self.settings.get("pytorch-index-url") or "")
        entry.connect("changed", self._ao_entry_pytorch)
        pagina.attach(entry, 1, row, 1, 1)
        row += 1

        # Log detalhado
        sw = Gtk.Switch()
        sw.set_active(self.settings.get("debug-logging") or False)
        sw.connect("notify::active", self._ao_switch_debug)
        lbl2 = Gtk.Label(label="Log detalhado")
        lbl2.set_halign(Gtk.Align.START)
        pagina.attach(lbl2, 0, row, 1, 1)
        pagina.attach(sw, 1, row, 1, 1)
        row += 1

        btn_logs = Gtk.Button(label="Abrir pasta de logs")
        btn_logs.connect("clicked", self._clicar_abrir_logs)
        pagina.attach(btn_logs, 0, row, 1, 1)

        btn_cache = Gtk.Button(label="Limpar cache de análise")
        btn_cache.connect("clicked", self._clicar_limpar_cache)
        pagina.attach(btn_cache, 1, row, 1, 1)
        row += 1

        btn_reset = Gtk.Button(label="Restaurar padrões")
        btn_reset.connect("clicked", self._clicar_restaurar_padroes)
        pagina.attach(btn_reset, 0, row, 1, 1)

        self.stack.add_titled(pagina, "avancado", "Avançado")

    # ------------------------------------------------------------------
    # API pública
    # ------------------------------------------------------------------
    def mostrar_pastas(self, pastas: dict[str, str]) -> None:
        pass

    def mostrar_preferencias(self, prefs) -> None:
        pass

    def mostrar_dependencias(self, deps) -> None:
        """Mostra o diagnóstico de componentes na aba Componentes."""
        for filho in self.box_componentes.get_children():
            self.box_componentes.remove(filho)

        for dep in deps:
            linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            linha.set_hexpand(True)
            linha.set_border_width(6)

            lbl_nome = Gtk.Label(label=dep.name)
            lbl_nome.set_hexpand(True)
            lbl_nome.set_halign(Gtk.Align.START)
            linha.pack_start(lbl_nome, True, True, 0)

            status = "Instalado" if dep.installed else "Não instalado"
            versao = dep.version or ""
            caminho = dep.path or ""
            lbl_info = Gtk.Label(label=f"{status}  {versao}  {caminho}")
            lbl_info.set_halign(Gtk.Align.START)
            lbl_info.set_hexpand(True)
            lbl_info.get_style_context().add_class("dim-label")
            linha.pack_start(lbl_info, True, True, 0)

            if dep.installed:
                btn = Gtk.Button(label="Remover")
                btn.connect("clicked", lambda _b, n=dep.name: self._clicar_remover_componente(n))
            else:
                btn = Gtk.Button(label="Instalar")
                btn.get_style_context().add_class("suggested-action")
                btn.connect("clicked", lambda _b, n=dep.name: self._clicar_instalar_componente(n))
            linha.pack_start(btn, False, False, 0)

            self.box_componentes.pack_start(linha, False, False, 0)

        self.box_componentes.show_all()

    def set_componentes_disponiveis(self, disponiveis: bool) -> None:
        pass

    def atualizar_progresso_instalacao(self, fracao: float, texto: str) -> None:
        """Atualiza a barra de progresso e texto durante instalação."""
        self.progresso_instalacao.set_fraction(max(0.0, min(1.0, fracao / 100.0)))
        self.progresso_instalacao.set_text(texto)
        while Gtk.events_pending():
            Gtk.iteration_do(False)

    def adicionar_saida_instalacao(self, texto: str) -> None:
        """Adiciona texto à área de saída da instalação."""
        buf = self.txt_saida.get_buffer()
        fim = buf.get_end_iter()
        buf.insert(fim, texto + "\n")
        # Rolagem para o final
        marca = buf.create_mark("fim", fim, left_gravity=False)
        self.txt_saida.scroll_to_mark(marca, 0.0, True, 1.0, 0.0)

    def limpar_saida_instalacao(self) -> None:
        """Limpa a área de saída da instalação."""
        buf = self.txt_saida.get_buffer()
        buf.set_text("")

    # ------------------------------------------------------------------
    # Callbacks internos
    # ------------------------------------------------------------------
    def _clicar_pasta_biblioteca(self, _btn) -> None:
        if self.ao_alterar_pasta:
            self.ao_alterar_pasta("library-dir")

    def _clicar_pasta_downloads(self, _btn) -> None:
        if self.ao_alterar_pasta:
            self.ao_alterar_pasta("download-dir")

    def _ao_spin_parallel(self, spin) -> None:
        self.settings.set("max-parallel-tasks", int(spin.get_value()))

    def _ao_switch_notify(self, sw, _pspec) -> None:
        self.settings.set("notify-on-finish", sw.get_active())

    def _ao_switch_analise(self, sw, _pspec) -> None:
        self.settings.set("analyze-after-download", sw.get_active())

    def _ao_cmb_formato(self, cmb) -> None:
        self.settings.set("output-format", cmb.get_active_id() or "mp3")

    def _ao_switch_tags(self, sw, _pspec) -> None:
        self.settings.set("write-tags", sw.get_active())

    def _ao_switch_busca_precisa(self, sw, _pspec) -> None:
        self.settings.set("accurate-seek", sw.get_active())

    def _ao_switch_restore_queue(self, sw, _pspec) -> None:
        self.settings.set("restore-queue", sw.get_active())

    def _ao_cmb_modelo(self, cmb) -> None:
        self.settings.set("separation-model", cmb.get_active_id() or "htdemucs")

    def _ao_cmb_dispositivo(self, cmb) -> None:
        self.settings.set("separation-device", cmb.get_active_id() or "auto")

    def _ao_switch_fallback_cpu(self, sw, _pspec) -> None:
        self.settings.set("separation-fallback-cpu", sw.get_active())

    def _clicar_detectar_hardware(self, _btn) -> None:
        self.lbl_hardware.set_text("Detectando hardware...")
        if self.ao_detectar_hardware:
            self.ao_detectar_hardware()

    def _clicar_diagnostico(self, _btn) -> None:
        from ..widgets.dialogs import info

        info(self.get_toplevel(), "Diagnóstico", "Diagnóstico completo será exibido aqui.")

    def _clicar_instalar_componente(self, nome: str) -> None:
        if self.ao_instalar_componente:
            self.limpar_saida_instalacao()
            self.progresso_instalacao.set_fraction(0.0)
            self.progresso_instalacao.set_text(f"Instalando {nome}…")
            self.ao_instalar_componente(nome)

    def _clicar_remover_componente(self, nome: str) -> None:
        if self.ao_remover_componente:
            self.ao_remover_componente(nome)

    def _ao_entry_pytorch(self, entry) -> None:
        self.settings.set("pytorch-index-url", entry.get_text())

    def _ao_switch_debug(self, sw, _pspec) -> None:
        self.settings.set("debug-logging", sw.get_active())

    def _clicar_abrir_logs(self, _btn) -> None:
        if self.ao_abrir_logs:
            self.ao_abrir_logs()

    def _clicar_limpar_cache(self, _btn) -> None:
        if self.ao_limpar_cache:
            self.ao_limpar_cache()

    def _clicar_restaurar_padroes(self, _btn) -> None:
        for chave in [
            "window-width",
            "window-height",
            "window-maximized",
            "last-view",
            "library-dir",
            "max-parallel-tasks",
            "notify-on-finish",
            "download-dir",
            "analyze-after-download",
            "copyright-notice-shown",
            "output-format",
            "output-preset",
            "write-tags",
            "volume",
            "accurate-seek",
            "restore-queue",
            "bpm-octave-fix",
            "separation-model",
            "separation-device",
            "separation-fallback-cpu",
            "pytorch-index-url",
            "debug-logging",
        ]:
            self.settings.reset(chave)
