"""Janela principal do XApp Studio Bass (Fase 2 - Janela e navegação).

Usa XApp.GtkWindow com Gtk.HeaderBar, Gtk.StackSidebar + Gtk.Stack
para as cinco telas, e PlayerBar fixa no rodapé (doc 06).
"""

from __future__ import annotations

import logging
from pathlib import Path

import gi

try:
    gi.require_version("Gtk", "3.0")
except ValueError:
    pass  # ja carregado
gi.require_version("XApp", "1.0")

from gi.repository import Gtk, XApp  # noqa: E402

from .paths import build as build_paths
from .domain.errors import PlaybackError
from .ui.views.home_view import HomeView
from .ui.views.converter_view import ConverterView
from .ui.views.stems_view import StemsView
from .ui.views.library_view import LibraryView
from .ui.views.settings_view import SettingsView
from .ui.widgets.player_bar import PlayerBar

_logger = logging.getLogger(__name__)

NOME_APLICACAO = "XApp Studio Bass"

TELA_INICIO = "home"
TELA_CONVERSOR = "conversor"
TELA_STEMS = "stems"
TELA_BIBLIOTECA = "biblioteca"
TELA_CONFIGURACOES = "settings"

TITULOS_TELAS = {
    TELA_INICIO: "Início",
    TELA_CONVERSOR: "Conversor",
    TELA_STEMS: "Separar Stems",
    TELA_BIBLIOTECA: "Biblioteca",
    TELA_CONFIGURACOES: "Configurações",
}

LINHAS_MENU: dict[str, str] = {
    "linha_inicio": TELA_INICIO,
    "linha_conversor": TELA_CONVERSOR,
    "linha_stems": TELA_STEMS,
    "linha_biblioteca": TELA_BIBLIOTECA,
    "linha_configuracoes": TELA_CONFIGURACOES,
}


class XAppStudioBassWindow(XApp.GtkWindow):
    """Janela principal com navegação lateral e barra do player fixa."""

    def __init__(self, application=None, backend_service=None, **kwargs) -> None:
        super().__init__(application=application, title=NOME_APLICACAO, **kwargs)

        self.backend = backend_service
        self.caminhos = build_paths()
        self.caminhos.ensure_directories()

        self.set_default_size(1100, 720)
        self.set_size_request(900, 600)

        # Carrega tamanho e última tela salvos no GSettings
        settings = self.backend.settings if self.backend else None
        largura = 1100
        altura = 720
        ultima_tela = TELA_INICIO
        if settings:
            w = settings.get("window-width") or 1100
            h = settings.get("window-height") or 720
            ultima_tela = settings.get("last-view") or TELA_INICIO
            try:
                largura = int(w)
                altura = int(h)
            except (TypeError, ValueError):
                pass
        self.set_default_size(largura, altura)

        # --- HeaderBar ---
        header = Gtk.HeaderBar()
        header.set_show_close_button(True)
        header.set_title(NOME_APLICACAO)
        header.set_subtitle("Estúdio de áudio para o Linux Mint")
        self.set_titlebar(header)

        # Campo de busca na header
        self.entry_busca = Gtk.SearchEntry()
        self.entry_busca.set_placeholder_text("Buscar…")
        self.entry_busca.set_hexpand(False)
        self.entry_busca.set_width_chars(20)
        header.pack_start(self.entry_busca)

        # Botão menu (⋮)
        menu_button = Gtk.MenuButton()
        menu_button.set_icon_name("open-menu-symbolic")
        menu_button.set_tooltip_text("Menu")
        header.pack_end(menu_button)

        # --- Conteúdo principal: StackSidebar + Stack ---
        caixa_principal = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.add(caixa_principal)

        self.sidebar = Gtk.StackSidebar()
        self.sidebar.set_hexpand(False)
        caixa_principal.pack_start(self.sidebar, False, False, 0)

        self.stack = Gtk.Stack()
        self.stack.set_hexpand(True)
        self.stack.set_vexpand(True)
        caixa_principal.pack_start(self.stack, True, True, 0)
        self.sidebar.set_stack(self.stack)

        # --- Telas ---
        self.tela_inicio = HomeView(
            ao_tocar=self._ao_tocar_musica,
            ao_separar=self._ao_separar_musica,
            ao_excluir=self._ao_excluir_musica,
            ao_salvar_copia=self._ao_salvar_copia,
            ao_abrir_arquivo=self._ao_abrir_arquivo,
            ao_analisar=self._ao_analisar_atual,
            ao_mudar_volume_stem=self._ao_mudar_volume_stem,
        )
        self.tela_conversor = ConverterView(
            ao_convertir=self._ao_converter,
            ao_cancelar=self._ao_cancelar_conversao,
            ao_escolher_pasta=self._ao_escolher_pasta_destino,
        )
        self.tela_stems = StemsView(
            ao_separar=self._ao_separar,
            ao_cancelar=self._ao_cancelar_separacao,
            ao_tocar=self._ao_tocar_stem,
        )
        self.tela_biblioteca = LibraryView(
            ao_tocar=self._ao_tocar_musica,
            ao_abrir_pasta=self._ao_abrir_pasta,
            ao_remover_registro=self._ao_remover_registro,
            ao_excluir_arquivos=self._ao_excluir_arquivos,
            ao_analisar=self._ao_analisar,
        )
        self.tela_configuracoes = SettingsView(
            ao_alterar_pasta=self._ao_alterar_pasta,
            ao_alterar_preferencia=self._ao_alterar_preferencia,
            ao_limpar_cache=self._ao_limpar_cache,
            ao_abrir_logs=self._ao_abrir_logs,
            ao_instalar_componente=self._ao_instalar_componente,
            ao_remover_componente=self._ao_remover_componente,
            ao_detectar_hardware=self._ao_detectar_hardware,
        )

        # Adiciona páginas ao stack com nomes para navegação
        self.stack.add_titled(self.tela_inicio, TELA_INICIO, TITULOS_TELAS[TELA_INICIO])
        self.stack.add_titled(self.tela_conversor, TELA_CONVERSOR, TITULOS_TELAS[TELA_CONVERSOR])
        self.stack.add_titled(self.tela_stems, TELA_STEMS, TITULOS_TELAS[TELA_STEMS])
        self.stack.add_titled(self.tela_biblioteca, TELA_BIBLIOTECA, TITULOS_TELAS[TELA_BIBLIOTECA])
        self.stack.add_titled(self.tela_configuracoes, TELA_CONFIGURACOES, TITULOS_TELAS[TELA_CONFIGURACOES])

        # --- Barra do player no rodapé ---
        self.barra_player = PlayerBar(
            ao_tocar=self._ao_play_pause,
            ao_anterior=self._ao_faixa_anterior,
            ao_proximo=self._ao_faixa_proxima,
            ao_buscar=self._ao_buscar,
            ao_mudar_volume=self._ao_mudar_volume,
            ao_mudar_mudo=self._ao_mudar_mudo,
            ao_favoritar=self._ao_favoritar,
            ao_salvar_copia=self._ao_salvar_copia,
            ao_abrir_fila=self._ao_abrir_biblioteca,
        )
        caixa_principal.pack_end(self.barra_player, False, False, 0)

        # --- Navegação inicial ---
        self.stack.set_visible_child_name(ultima_tela)
        self._atualizar_titulo_janela(ultima_tela)

        # Conecta mudança de tela
        self.stack.connect("notify::visible-child", self._ao_mudou_tela)

        self.show_all()

        # Conecta EventBus do backend para atualizar a UI em tempo real
        if self.backend:
            self.backend._bus.subscribe("task.progress", self._ao_task_progress)
            self.backend._bus.subscribe("task.finished", self._ao_task_finished)
        self.backend._bus.subscribe("task.finished", self._ao_notificar_tarefa)
            self.backend._bus.subscribe("library.changed", self._ao_library_changed)
            # Eventos do player
            self.backend._bus.subscribe("player.state", self._ao_player_estado)
            self.backend._bus.subscribe("player.position", self._ao_player_posicao)
            self.backend._bus.subscribe("player.eos", self._ao_player_eos)
            self.backend._bus.subscribe("player.error", self._ao_player_erro)
            self.backend._bus.subscribe("player.metadata", self._ao_player_metadados)
            self.backend._bus.subscribe("dependency.changed", self._ao_dependency_changed)

            # Conecta volume salvo nas preferências
            try:
                volume = self.backend.settings.get("volume") or 0.8
                self.backend.player.set_volume(volume)
                self.barra_player.definir_volume(volume)
            except Exception:
                pass

        _logger.info("Janela principal inicializada (Fase 2)")

    # ------------------------------------------------------------------
    # Navegação
    # ------------------------------------------------------------------
    def _ao_mudou_tela(self, stack, _pspec) -> None:
        nome = stack.get_visible_child_name()
        self._atualizar_titulo_janela(nome)
        if self.backend:
            try:
                self.backend.settings.set("last-view", nome)
            except Exception:
                pass
            # Atualiza tabela de componentes ao abrir Configurações
            if nome == TELA_CONFIGURACOES:
                try:
                    deps = self.backend.component_status()
                    self.tela_configuracoes.mostrar_dependencias(deps)
                except Exception:
                    pass

    def _atualizar_titulo_janela(self, tela: str) -> None:
        self.set_subtitle(TITULOS_TELAS.get(tela, NOME_APLICACAO))

    def navegar_para(self, destino: str) -> None:
        """Troca a tela visível."""
        if destino in TITULOS_TELAS:
            self.stack.set_visible_child_name(destino)

    # ------------------------------------------------------------------
    # Callbacks de navegação e ações (placeholders Fase 2)
    # ------------------------------------------------------------------
    def _ao_tocar_musica(self, caminho: str) -> None:
        _logger.info("Tocar: %s", caminho)
        if self.backend and hasattr(self.backend, "player"):
            try:
                self.backend.player.load(caminho)
                self.backend.player.play()
                nome = Path(caminho).name
                self.barra_player.definir_faixa(nome)
                self.barra_player.definir_estado("playing")
                self.barra_player.definir_carregado(True)
            except PlaybackError as e:
                from ..ui.widgets.dialogs import error
                error(self, "Erro ao tocar", e.user_message or str(e), e.detail)
            except Exception as e:  # pragma: no cover
                _logger.exception("Erro ao tocar música")

    def _ao_separar_musica(self, caminho: str) -> None:
        _logger.info("Separar: %s", caminho)
        self.navegar_para(TELA_STEMS)
        self.tela_stems.cmb_faixa.append(caminho, caminho.split("/")[-1])
        self.tela_stems.cmb_faixa.set_active_id(caminho)

    def _ao_excluir_musica(self, caminho: str) -> None:
        _logger.info("Excluir: %s", caminho)

    def _ao_salvar_copia(self, caminho: str | None = None) -> None:
        _logger.info("Salvar cópia: %s", caminho)

    def _ao_abrir_arquivo(self) -> None:
        _logger.info("Abrir arquivo")

    def _ao_analisar_atual(self) -> None:
        _logger.info("Analisar atual")

    def _ao_analisar(self, caminho: str) -> None:
        _logger.info("Analisar: %s", caminho)

    def _ao_mudar_volume_stem(self, stem: str, volume: float) -> None:
        _logger.info("Volume stem %s: %s", stem, volume)

    def _ao_converter(self, url: str, fmt: str) -> None:
        _logger.info("Converter: %s -> %s", url, fmt)
        if self.backend:
            tarefa = self.backend.start_download_and_convert(url, {"format": fmt})
            self.tela_conversor.adicionar_tarefa(tarefa.id, url)

    def _ao_cancelar_conversao(self) -> None:
        _logger.info("Cancelar conversão")

    def _ao_escolher_pasta_destino(self) -> None:
        from .ui.widgets.dialogs import escolher_pasta
        pasta = escolher_pasta(self, "Escolher pasta de destino")
        if pasta:
            self.tela_conversor.definir_destino(pasta)

    def _ao_separar(self, modelo: str, dispositivo: str) -> None:
        _logger.info("Separar stems: modelo=%s dispositivo=%s", modelo, dispositivo)
        if self.backend:
            # Encontra a faixa selecionada na tela de stems
            iter_ = self.tela_stems.cmb_faixa.get_active_iter()
            if iter_ is None:
                self.tela_stems.definir_estado("Selecione uma faixa primeiro.")
                return
            modelo_tree = self.tela_stems.cmb_faixa.get_model()
            caminho = modelo_tree.get_value(iter_, 0)
            # Encontra o track_id pelo caminho
            track_id = None
            for t in self.backend.list_tracks():
                if t.get("path") == caminho:
                    track_id = t["id"]
                    break
            if track_id is None:
                self.tela_stems.definir_estado("Faixa nao encontrada na biblioteca.")
                return
            tarefa = self.backend.separate(track_id, modelo, dispositivo)
            self.tela_stems.definir_estado(f"Separando com {modelo} em {dispositivo}…")

    def _ao_cancelar_separacao(self) -> None:
        _logger.info("Cancelar separação")

    def _ao_tocar_stem(self, caminho: str) -> None:
        _logger.info("Tocar stem: %s", caminho)

    # --- Player (callbacks da PlayerBar -> backend.player) ---
    def _ao_play_pause(self) -> None:
        if self.backend and hasattr(self.backend, "player"):
            try:
                self.backend.player.toggle()
            except PlaybackError as e:
                from ..ui.widgets.dialogs import error
                error(self, "Erro do player", e.user_message or str(e), e.detail)

    def _ao_faixa_anterior(self) -> None:
        if self.backend and hasattr(self.backend, "player"):
            try:
                self.backend.player.previous()
            except Exception as e:
                _logger.exception("Erro na faixa anterior")

    def _ao_faixa_proxima(self) -> None:
        if self.backend and hasattr(self.backend, "player"):
            try:
                self.backend.player.next()
            except Exception as e:
                _logger.exception("Erro na próxima faixa")

    def _ao_buscar(self, segundos: float) -> None:
        if self.backend and hasattr(self.backend, "player"):
            try:
                self.backend.player.seek(segundos)
            except Exception as e:
                _logger.exception("Erro ao buscar posição")

    def _ao_mudar_volume(self, volume: float) -> None:
        _logger.info("Volume: %s", volume)
        if self.backend and hasattr(self.backend, "player"):
            self.backend.player.set_volume(volume)
            try:
                self.backend.settings.set("volume", volume)
            except Exception:
                pass

    def _ao_mudar_mudo(self, mudo: bool) -> None:
        _logger.info("Mudo: %s", mudo)
        if self.backend and hasattr(self.backend, "player"):
            self.backend.player.set_mute(mudo)

    def _ao_favoritar(self, favorito: bool) -> None:
        _logger.info("Favorito: %s", favorito)
        self.barra_player.definir_favorito(favorito)

    def _ao_abrir_biblioteca(self) -> None:
        self.navegar_para(TELA_BIBLIOTECA)

    # --- Callbacks da biblioteca (UI -> backend) ---
    def _ao_remover_registro(self, track_id: int) -> None:
        if self.backend:
            self.backend.remove_track(track_id, delete_files=False)

    def _ao_excluir_arquivos(self, track_id: int) -> None:
        if self.backend:
            self.backend.remove_track(track_id, delete_files=True)

    def _ao_abrir_pasta(self, caminho: str) -> None:
        _logger.info("Abrir pasta: %s", caminho)
        import subprocess
        try:
            subprocess.Popen(["nemo", caminho])
        except Exception:
            _logger.exception("Não foi possível abrir a pasta")

    def _ao_analisar(self, caminho: str) -> None:
        _logger.info("Analisar: %s", caminho)
        if self.backend:
            # Encontra o track_id pelo caminho
            for t in self.backend.list_tracks():
                if t.get("path") == caminho:
                    self.backend.analyze(t["id"])
                    break

    # --- Callbacks de eventos do player (EventBus -> UI) ---
    def _ao_player_estado(self, estado: str) -> None:
        self.barra_player.definir_estado(estado)
        if estado == "stopped":
            self.barra_player.definir_carregado(False)
        elif estado in ("playing", "paused"):
            self.barra_player.definir_carregado(True)

    def _ao_player_posicao(self, position: float, duration: float) -> None:
        self.barra_player.definir_tempo(position, duration)

    def _ao_player_eos(self) -> None:
        """Fim da faixa: para o player e notifica."""
        self.barra_player.definir_estado("stopped")
        self.barra_player.definir_carregado(False)
        _logger.info("Fim da faixa atingido")

    def _ao_player_erro(self, mensagem: str) -> None:
        from ..ui.widgets.dialogs import error
        error(self, "Erro do player", mensagem)

    def _ao_player_metadados(self, metadados: dict[str, str]) -> None:
        titulo = metadados.get("title", "")
        artista = metadados.get("artist", "")
        if titulo:
            self.barra_player.definir_faixa(titulo)
        _logger.info("Metadados: %s - %s", artista, titulo)

    def _ao_alterar_pasta(self, chave: str) -> None:
        from .ui.widgets.dialogs import escolher_pasta
        pasta = escolher_pasta(self, f"Escolher pasta ({chave})")
        if pasta and self.backend:
            self.backend.settings.set(chave, pasta)

    def _ao_alterar_preferencia(self, *args) -> None:
        pass

    def _ao_limpar_cache(self) -> None:
        _logger.info("Limpar cache")

    def _ao_abrir_logs(self) -> None:
        _logger.info("Abrir logs")

    def _ao_instalar_componente(self, nome: str) -> None:
        """Instala um componente opcional via backend."""
        if not self.backend:
            return
        self.tela_configuracoes.atualizar_progresso_instalacao(0, f"Instalando {nome}…")
        try:
            self.backend.install_component(nome)
        except Exception as e:  # pragma: no cover
            _logger.exception("Erro ao instalar componente %s", nome)
            from ..ui.widgets.dialogs import error
            error(self, "Erro ao instalar", str(e))

    def _ao_remover_componente(self, nome: str) -> None:
        """Remove um componente opcional via backend."""
        if not self.backend:
            return
        try:
            from ..infrastructure.dependencies import ComponentInstaller
            instalador = ComponentInstaller(self.backend.caminhos)
            instalador.uninstall_component(nome)
            # Atualiza a tabela de componentes
            deps = instalador.all_status()
            self.tela_configuracoes.mostrar_dependencias(deps)
        except Exception as e:  # pragma: no cover
            _logger.exception("Erro ao remover componente %s", nome)
            from ..ui.widgets.dialogs import error
            error(self, "Erro ao remover", str(e))

    def _ao_detectar_hardware(self) -> None:
        """Detecta hardware de separação (GPU, CUDA, VRAM)."""
        if not self.backend:
            return
        try:
            dispositivos = self.backend.separation.detect_devices()
            linhas = []
            for d in dispositivos:
                if d.get("cuda"):
                    linhas.append(f"GPU: {d.get('nome', 'N/A')} ({d.get('vram_gb', 0)} GB VRAM)")
                else:
                    linhas.append(f"CPU: {d.get('nome', 'N/A')}")
            self.tela_configuracoes.lbl_hardware.set_text(" · ".join(linhas))
        except Exception as e:  # pragma: no cover
            _logger.exception("Erro ao detectar hardware")
            self.tela_configuracoes.lbl_hardware.set_text(f"Erro: {e}")

    # ------------------------------------------------------------------
    # Callbacks do EventBus (atualiza UI em tempo real)
    # ------------------------------------------------------------------
    def _ao_task_progress(self, task_id: int, progress: float, message: str) -> None:
        self.tela_conversor.atualizar_tarefa(task_id, progress, message)

    def _ao_task_finished(self, task_id: int, state: str) -> None:
        self.tela_conversor.finalizar_tarefa(task_id, state)
        # Atualiza biblioteca após tarefa de download/conversão
        if state == "succeeded" and self.backend:
            try:
                tracks = self.backend.list_tracks()
                self.tela_biblioteca.mostrar_musicas(tracks)
                self.tela_inicio.mostrar_musicas([
                    (t.get("title", ""), t.get("path", "")) for t in tracks
                ])
            except Exception:
                pass

    def _ao_library_changed(self) -> None:
        if self.backend:
            try:
                tracks = self.backend.list_tracks()
                self.tela_biblioteca.mostrar_musicas(tracks)
                self.tela_inicio.mostrar_musicas([
                    (t.get("title", ""), t.get("path", "")) for t in tracks
                ])
            except Exception:
                pass

    def _ao_dependency_changed(self, component: str = "") -> None:
        """Atualiza a tabela de componentes após instalação/remoção."""
        if not self.backend:
            return
        try:
            from ..infrastructure.dependencies import ComponentInstaller
            instalador = ComponentInstaller(self.backend.caminhos)
            deps = instalador.all_status()
            self.tela_configuracoes.mostrar_dependencias(deps)
        except Exception:  # pragma: no cover
            _logger.exception("Erro ao atualizar dependências")

    def _ao_notificar_tarefa(self, task_id: int, estado: str) -> None:
        """Envia notificacao do sistema quando uma tarefa conclui ou falha."""
        if self.application:
            self.application.notificar_tarefa(task_id, estado, "")

