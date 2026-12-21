"""Ponto de entrada da aplicacao XApp Studio Bass.

Configura: signal.SIGINT (padrao P13), setproctitle, gettext, logging,
e o Gtk.Application com instancia unica (application_id).
"""

from __future__ import annotations

import gettext
import logging
import signal
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("XApp", "1.0")

from gi.repository import Gdk, GLib, Gio, Gtk

from . import __version__
from .paths import build as build_paths
from .infrastructure.logging_setup import setup_logging

_logger = logging.getLogger(__name__)

APPLICATION_ID = "com.github.everaldobass.XAppStudioBass"
GETTEXT_PACKAGE = "xapp-studio-bass"
LOCALEDIR = "/usr/share/locale"


def _setup_gettext() -> None:
    """Configura traducoes (gettext) para a interface em pt-BR."""
    try:
        gettext.bindtextdomain(GETTEXT_PACKAGE, LOCALEDIR)
        gettext.textdomain(GETTEXT_PACKAGE)
        gettext.install(GETTEXT_PACKAGE, LOCALEDIR)
    except Exception:  # pragma: no cover - falha nao bloqueia o app
        _logger.debug("Nao foi possível configurar gettext", exc_info=True)


class XAppStudioBassApplication(Gtk.Application):
    """Aplicacao singleton (instancia unica).

    Segunda execucao envia os argumentos (arquivos e acoes) para a
    instancia existente, permitindo que as acoes do Nemo adicionem
    tarefas sem abrir janelas duplicadas.
    """

    def __init__(self) -> None:
        super().__init__(
            application_id=APPLICATION_ID,
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self.caminhos = build_paths()
        self.caminhos.ensure_directories()
        setup_logging(self.caminhos.log_dir)

        self._window: Gtk.Window | None = None
        self.backend: object | None = None

        # Acoes da aplicacao
        self.create_action("quit", lambda *_: self.quit(), ["<control>q"])
        self.create_action("about", self._on_about)
        self.create_action("preferences", self._on_preferences)

    # ------------------------------------------------------------------
    # Ciclo de vida
    # ------------------------------------------------------------------
    def do_startup(self) -> None:
        Gtk.Application.do_startup(self)
        GLib.set_prgname("xapp-studio-bass")
        self._load_css()

    def _load_css(self) -> None:
        """Aplica o CSS da aplicação (layout do player/mixer/sidebar)."""
        try:
            # Caminho do CSS compartilhado no sistema
            arquivo = Path("/usr/share/xapp-studio-bass/xapp-studio-bass.css")
            if not arquivo.is_file():
                # Fallback: tentar caminho local do repositorio em desenvolvimento
                arquivo = self.caminhos.DATA_DIR / "xapp-studio-bass.css"
            if not arquivo.is_file():
                _logger.debug("CSS não encontrado: %s", arquivo)
                return
            provider = Gtk.CssProvider()
            provider.load_from_path(str(arquivo))
            screen = Gdk.Screen.get_default()
            if screen is None:  # pragma: no cover - sem display
                return
            Gtk.StyleContext.add_provider_for_screen(
                screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
        except Exception:  # pragma: no cover - falha no CSS não bloqueia o app
            _logger.debug("Não foi possível carregar o CSS", exc_info=True)

    def _ensure_backend(self) -> object:
        if self.backend is None:
            from .backend_service import BackendService

            self.backend = BackendService()
        return self.backend

    def do_activate(self) -> None:
        win = self.props.active_window
        if not win:
            from .window import XAppStudioBassWindow

            backend = self._ensure_backend()
            win = XAppStudioBassWindow(application=self, backend_service=backend)
        win.present()
        self._window = win

        # Instalacao automatica na primeira execucao, como usuario normal:
        # cria o venv e instala yt-dlp/librosa/torch CPU/demucs em background.
        self._ensure_backend().auto_install_components()

    def do_command_line(self, command_line: Gio.ApplicationCommandLine) -> int:
        """Trata argumentos de linha de comando (incluindo %F do .desktop)."""
        argv = command_line.get_arguments()[1:] if command_line else []
        self._handle_command_line(argv)
        backend = self._ensure_backend()
        win = self.props.active_window
        if not win:
            from .window import XAppStudioBassWindow

            win = XAppStudioBassWindow(application=self, backend_service=backend)
            win.present()
            self._window = win
        else:
            win.present()

        # do_command_line tem precedencia sobre do_activate quando o app eh
        # aberto pelo .desktop/lancador; garante a instalacao automatica.
        backend.auto_install_components()
        return 0

    # ------------------------------------------------------------------
    # Acoes
    # ------------------------------------------------------------------
    def _on_about(self, *args) -> None:
        about = Gtk.AboutDialog()
        about.set_program_name("XApp Studio Bass")
        about.set_version(__version__)
        about.set_copyright("© 2026 Everaldo Bass")
        about.set_comments("Estudio de audio para o Linux Mint")
        about.set_website("https://github.com/everaldobass/xapp-studio-bass")
        about.set_license_type(Gtk.License.GPL_3_0)
        about.set_translator_credits(_("translator-credits"))
        about.set_authors(["Everaldo Bass"])
        about.present(self.props.active_window)

    def _on_preferences(self, *args) -> None:
        if self._window is not None:
            self._window.navegar_para("settings")

    # ------------------------------------------------------------------
    # Notificacoes (doc 13 - Integracao desktop)
    # ------------------------------------------------------------------
    def notificar_tarefa(self, tarefa_id: int, estado: str, mensagem: str) -> None:
        """Envia notificacao do sistema quando uma tarefa conclui ou falha.

        So mostra se a janela nao tem foco e notify-on-finish estiver ligado.
        """
        if not self._window:
            return
        if not self.backend:
            return
        try:
            notify = self.backend.settings.get("notify-on-finish")
            if not notify:
                return
        except Exception:
            return

        if estado == "succeeded":
            titulo = "Tarefa concluída"
            corpo = mensagem or f"Tarefa #{tarefa_id} concluída com sucesso."
            icone = "emblem-ok-symbolic"
        elif estado == "failed":
            titulo = "Tarefa falhou"
            corpo = mensagem or f"Tarefa #{tarefa_id} falhou."
            icone = "emblem-attention-symbolic"
        elif estado == "cancelled":
            return  # Nao notifica cancelamento
        else:
            return

        try:
            notificacao = Gio.Notification.new(titulo)
            notificacao.set_body(corpo)
            notificacao.set_icon(Gtk.IconTheme.get_default().load_icon(icone, 64, 0))
            notificacao.set_urgency(Gio.NotificationUrgency.NORMAL)
            self.send_notification(f"tarefa-{tarefa_id}", notificacao)
        except Exception:  # pragma: no cover
            _logger.debug("Nao foi possível enviar notificacao", exc_info=True)

    # ------------------------------------------------------------------
    # Linha de comando / Nemo actions
    # ------------------------------------------------------------------
    def _handle_command_line(self, argv: list[str]) -> None:
        """Processa arquivos recebidos por linha de comando ou Nemo."""
        if not argv:
            return
        # Arquivos recebidos pelo .desktop/Nemo são importados para a biblioteca.
        caminhos: list[str] = []
        for arquivo in argv:
            try:
                if arquivo.startswith("file://"):
                    resultado = GLib.filename_from_uri(arquivo)
                    caminho = resultado[0] if isinstance(resultado, tuple) else resultado
                else:
                    caminho = arquivo
            except Exception:
                continue
            if Path(caminho).is_file():
                caminhos.append(str(caminho))
                _logger.info("Arquivo recebido pela linha de comando: %s", caminho)

        if not caminhos:
            return
        try:
            backend = self._ensure_backend()
            backend.import_local_files(caminhos)
            if self._window is not None:
                self._window.tela_biblioteca.mostrar_musicas(backend.list_tracks())
        except Exception:  # pragma: no cover
            _logger.exception("Falha ao importar arquivos da linha de comando")

    # ------------------------------------------------------------------
    # Utilitarios
    # ------------------------------------------------------------------
    def create_action(self, name, callback, shortcuts=None) -> None:
        action = Gio.SimpleAction.new(name, None)
        action.connect("activate", callback)
        self.add_action(action)
        if shortcuts:
            self.set_accels_for_action(f"app.{name}", shortcuts)


def run(argv: list[str]) -> int:
    """Ponto de entrada chamado por usr/bin/xapp-studio-bass."""
    signal.signal(signal.SIGINT, signal.SIG_DFL)  # padrao P13

    try:
        from setproctitle import setproctitle

        setproctitle("xapp-studio-bass")
    except Exception:  # pragma: no cover - setproctitle opcional
        pass

    _setup_gettext()
    app = XAppStudioBassApplication()
    return app.run(argv)
