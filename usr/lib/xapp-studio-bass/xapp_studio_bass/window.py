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
try:
    gi.require_version("Gdk", "3.0")
except ValueError:
    pass  # ja carregado
gi.require_version("XApp", "1.0")

from gi.repository import Gdk, GLib, Gtk, XApp

from .paths import build as build_paths
from .domain.errors import PlaybackError
from .ui.views.converter_view import ConverterView
from .ui.views.stems_view import StemsView
from .ui.views.library_view import LibraryView
from .ui.views.settings_view import SettingsView
from .ui.widgets.player_bar import PlayerBar

_logger = logging.getLogger(__name__)

NOME_APLICACAO = "XApp Studio Bass"

TELA_STEMS = "stems"
TELA_CONVERSOR = "conversor"
TELA_BIBLIOTECA = "biblioteca"
TELA_CONFIGURACOES = "settings"

TITULOS_TELAS = {
    TELA_STEMS: "Separar Stems",
    TELA_CONVERSOR: "Conversor",
    TELA_BIBLIOTECA: "Biblioteca",
    TELA_CONFIGURACOES: "Configurações",
}

LINHAS_MENU: dict[str, str] = {
    "linha_stems": TELA_STEMS,
    "linha_conversor": TELA_CONVERSOR,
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
        self._task_instalacao_stems: int | None = None
        self._task_separacao_atual: int | None = None
        self._track_separando: int | None = None
        self._caminho_faixa_atual: str | None = None

        self.set_default_size(1100, 720)
        self.set_size_request(900, 600)

        # Carrega tamanho e última tela salvos no GSettings
        settings = self.backend.settings if self.backend else None
        largura = 1100
        altura = 720
        ultima_tela = TELA_STEMS
        if settings:
            w = settings.get("window-width") or 1100
            h = settings.get("window-height") or 720
            ultima_tela = settings.get("last-view") or TELA_STEMS
            try:
                largura = int(w)
                altura = int(h)
            except (TypeError, ValueError):
                pass
        self.set_default_size(largura, altura)

        # --- HeaderBar ---
        header = Gtk.HeaderBar()
        header.set_show_close_button(True)
        header.set_title("XApp Studio Bass")
        header.set_subtitle("Separar Stems")
        header.get_style_context().add_class("header-bar")
        self.set_titlebar(header)
        self.header = header

        # Campo de busca na header
        self.entry_busca = Gtk.SearchEntry()
        self.entry_busca.set_placeholder_text("Buscar…")
        self.entry_busca.set_hexpand(False)
        self.entry_busca.set_width_chars(20)
        self.entry_busca.get_style_context().add_class("header-search")
        header.pack_start(self.entry_busca)

        # Botão menu (⋮)
        menu_button = Gtk.MenuButton()
        menu_button.set_image(
            Gtk.Image.new_from_icon_name("open-menu-symbolic", Gtk.IconSize.BUTTON)
        )
        menu_button.set_tooltip_text("Menu")
        header.pack_end(menu_button)

        # --- Estrutura raiz (padrão da referência) -------------------------
        # VBox único: área de conteúdo (sidebar + stack) no topo e footer
        # do player FIXO na base, visível em todas as abas.
        raiz = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(raiz)

        # Área superior: coluna esquerda (sidebar) + coluna direita (stack)
        area_conteudo = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        area_conteudo.set_hexpand(True)
        area_conteudo.set_vexpand(True)
        raiz.pack_start(area_conteudo, True, True, 0)

        # Coluna esquerda: sidebar de navegação com largura fixa
        self.sidebar = Gtk.StackSidebar()
        self.sidebar.set_hexpand(False)
        self.sidebar.set_vexpand(True)
        self.sidebar.set_size_request(190, -1)
        self.sidebar.get_style_context().add_class("app-sidebar")
        area_conteudo.pack_start(self.sidebar, False, False, 0)

        # Coluna direita: stack com rolagem interna e vexpand=True
        self.stack = Gtk.Stack()
        self.stack.set_hexpand(True)
        self.stack.set_vexpand(True)
        area_scroll = Gtk.ScrolledWindow()
        area_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        area_scroll.set_hexpand(True)
        area_scroll.set_vexpand(True)
        area_scroll.get_style_context().add_class("content-area")
        area_scroll.add(self.stack)
        area_conteudo.pack_start(area_scroll, True, True, 0)
        self.sidebar.set_stack(self.stack)

        # --- Telas ---
        self.tela_conversor = ConverterView(
            ao_convertir=self._ao_converter,
            ao_converter_arquivos=self._ao_converter_arquivos,
            ao_cancelar=self._ao_cancelar_conversao,
            ao_escolher_pasta=self._ao_escolher_pasta_destino,
        )
        self.tela_stems = StemsView(
            ao_tocar=self._ao_tocar_musica,
            ao_separar=self._ao_separar_musica,
            ao_remover=self._ao_remover_musica_por_caminho,
            ao_cancelar=self._ao_cancelar_separacao,
            ao_instalar_componente=self._ao_instalar_componente_stems,
            ao_mudar_volume_stem=self._ao_mudar_volume_stem_stems,
            ao_mudar_mudo_stem=self._ao_mudar_mudo_stem_stems,
            ao_mudar_solo_stem=self._ao_mudar_solo_stem_stems,
        )
        self.tela_biblioteca = LibraryView(
            ao_tocar=self._ao_tocar_musica,
            ao_separar=self._ao_separar_musica,
            ao_adicionar_arquivo=self._ao_adicionar_arquivo,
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
        # (a tela Player foi removida como página independente; Separar Stems
        # é agora a única interface que reúne playlist, reprodução e Mixer)
        self.stack.add_titled(self.tela_stems, TELA_STEMS, TITULOS_TELAS[TELA_STEMS])
        self.stack.add_titled(self.tela_conversor, TELA_CONVERSOR, TITULOS_TELAS[TELA_CONVERSOR])
        self.stack.add_titled(self.tela_biblioteca, TELA_BIBLIOTECA, TITULOS_TELAS[TELA_BIBLIOTECA])
        self.stack.add_titled(
            self.tela_configuracoes, TELA_CONFIGURACOES, TITULOS_TELAS[TELA_CONFIGURACOES]
        )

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
        # Footer fixo na base (fora da área rolável, sempre visível)
        self.barra_player.set_vexpand(False)
        raiz.pack_end(self.barra_player, False, False, 0)

        # --- Navegação inicial ---
        self.stack.set_visible_child_name(ultima_tela)
        self._atualizar_titulo_janela(ultima_tela)

        # Conecta mudança de tela
        self.stack.connect("notify::visible-child", self._ao_mudou_tela)

        self.show_all()
        # show_all() mostra tambem o InfoBar escondido na construcao da view.
        self._atualizar_disponibilidade_stems()

        # Conecta EventBus do backend para atualizar a UI em tempo real
        if self.backend:
            self.backend._bus.subscribe("task.progress", self._ao_task_progress)
            self.backend._bus.subscribe("task.finished", self._ao_task_finished)
            self.backend._bus.subscribe("task.finished", self._ao_notificar_tarefa)
            self.backend._bus.subscribe("library.changed", self._ao_library_changed)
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
        # 3.1 - Detectar dependências de forma assíncrona no startup
        # (roda em background, não trava a janela)
        # ------------------------------------------------------------------
        if self.backend:
            GLib.idle_add(self._detectar_dependencias_startup)

        # ------------------------------------------------------------------
        # 3.1 - Cleanup no fechamento da janela
        # ------------------------------------------------------------------
        self.connect("delete-event", self._ao_fechar_janela)

    # ------------------------------------------------------------------
    # 3.1 - Detecção assíncrona de dependências no startup
    # ------------------------------------------------------------------
    def _detectar_dependencias_startup(self) -> bool:
        """Detecta componentes instalados em background após a janela abrir."""
        try:
            deps = self.backend.component_status()
            disponiveis = [d.name for d in deps if d.installed]
            if disponiveis:
                _logger.info("Dependências já instaladas: %s", ", ".join(disponiveis))
            else:
                _logger.info(
                    "Nenhuma dependência pesada instalada. Primeira execução irá instalar automaticamente."
                )
        except Exception:  # pragma: no cover
            _logger.debug("Falha ao detectar dependências no startup", exc_info=True)
        return False  # Não repetir no GLib

    # ------------------------------------------------------------------
    # 3.1 - Cleanup no fechamento da janela
    # ------------------------------------------------------------------
    def _ao_fechar_janela(self, _widget, _evento) -> bool:
        """Cancela tarefas em execução e libera recursos antes de fechar."""
        _logger.info("Fechando janela - fazendo cleanup...")
        if self.backend:
            # Cancela tarefas em execução
            try:
                tarefas = self.backend.list_tasks()
                for t in tarefas:
                    if t.get("state") in ("queued", "running"):
                        self.backend.cancel(t["id"])
            except Exception:  # pragma: no cover
                _logger.debug("Falha ao cancelar tarefas no fechamento", exc_info=True)

            # Libera o player
            try:
                self.backend.player.liberar()
            except Exception:  # pragma: no cover
                _logger.debug("Falha ao liberar player no fechamento", exc_info=True)

            # Fecha o banco de dados
            try:
                self.backend._db.close()
            except Exception:  # pragma: no cover
                _logger.debug("Falha ao fechar banco no fechamento", exc_info=True)

        # Permite que a janela feche (retorna False = não bloqueia)
        return False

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
            if nome == TELA_STEMS:
                self._atualizar_disponibilidade_stems()

    def _atualizar_titulo_janela(self, tela: str) -> None:
        # XApp.GtkWindow não tem set_subtitle(); o subtitle fica no HeaderBar.
        if hasattr(self, "header") and self.header is not None:
            self.header.set_subtitle(TITULOS_TELAS.get(tela, NOME_APLICACAO))
        else:
            self.set_title(TITULOS_TELAS.get(tela, NOME_APLICACAO))

    def navegar_para(self, destino: str) -> None:
        """Troca a tela visível."""
        if destino in TITULOS_TELAS:
            self.stack.set_visible_child_name(destino)
            print(f"[DEBUG] navegar_para: destino={destino}, caminho_faixa_atual={self._caminho_faixa_atual}")
            _logger.info(
                "navegar_para: %s, caminho_faixa_atual=%s", destino, self._caminho_faixa_atual
            )

    # ------------------------------------------------------------------
    # Callbacks de navegação e ações (placeholders Fase 2)
    # ------------------------------------------------------------------
    def _ao_tocar_musica(self, caminho: str) -> None:
        _logger.info("Tocar: %s", caminho)
        if self.backend and hasattr(self.backend, "player"):
            try:
                # Salva o caminho da faixa atual para mostrar o mixer ao navegar para o Player
                self._caminho_faixa_atual = caminho

                # Se a faixa ja tem stems separados, carrega os stems no player
                # em vez do arquivo original, para que o mixer funcione
                track_id = None
                caminho_nome = Path(caminho).name
                for t in self.backend.list_tracks():
                    caminho_db = t.get("path", "")
                    # Tentativa 1: comparacao exata
                    if caminho_db == caminho:
                        track_id = t["id"]
                        break
                    # Tentativa 2: comparacao por nome do arquivo (fallback para caminhos
                    # diferentes devido a caracteres especiais, acentos ou espacos)
                    if Path(caminho_db).name == caminho_nome:
                        track_id = t["id"]
                        break

                _logger.info(
                    "Tocar: caminho=%s, nome=%s, track_id=%s",
                    caminho,
                    caminho_nome,
                    track_id,
                )

                stems_carregados = False
                stems = []
                origem_stems = "banco"  # banco | disco | none

                if track_id is not None:
                    stems = self.backend.get_stems(track_id)
                    print(f"[DEBUG] _ao_tocar_musica: track_id={track_id}, stems={stems}")
                    _logger.info("Stems encontrados para track_id %s: %s", track_id, stems)
                else:
                    # Tenta buscar por caminho direto no banco de stems
                    stems = self.backend.get_stems_por_caminho(caminho)
                    print(f"[DEBUG] _ao_tocar_musica: get_stems_por_caminho={caminho}, stems={stems}")
                    _logger.info("Stems encontrados via get_stems_por_caminho: %s", stems)

                # Se nao encontrou stems no banco, tenta detectar arquivos de stem em disco
                if not stems:
                    stems_disco = self.backend.detectar_stems_em_disco(caminho)
                    print(
                        f"[DEBUG] _ao_tocar_musica: detectar_stems_em_disco={caminho}, stems={stems_disco}"
                    )
                    if stems_disco:
                        stems = stems_disco
                        origem_stems = "disco"
                        _logger.info(
                            "Stems detectados em disco para %s: %s", caminho, stems
                        )

                if stems:
                    if origem_stems == "disco":
                        # Stems apenas em disco (sem registro no banco): carrega diretamente
                        caminhos_stems = {
                            s.get("kind"): s.get("path")
                            for s in stems
                            if s.get("kind") and s.get("path")
                        }
                        if caminhos_stems:
                            self.backend.player.load_stems(caminhos_stems)
                            stems_carregados = True
                    elif track_id is not None:
                        # Stems no banco: carrega via load_stems_for_track
                        self.backend.load_stems_for_track(track_id)
                        stems_carregados = True
                    else:
                        # Stems no banco via caminho: carrega via load_stems_for_track_by_path
                        self.backend.load_stems_for_track_by_path(caminho)
                        stems_carregados = True

                    print(
                        f"[DEBUG] _ao_tocar_musica: Mixer HABILITADO com stems={[s.get('kind') for s in stems]}"
                    )
                    _logger.info(
                        "Mixer habilitado na tela Separar Stems para faixa com stems: %s",
                        [s.get("kind") for s in stems],
                    )
                    self.tela_stems.definir_mixer(stems)
                    volumes_iniciais = {
                        s.get("kind"): 1.0
                        for s in stems
                        if s.get("kind") in ("vocals", "drums", "bass", "other")
                    }
                    self.tela_stems.definir_volumes_stems(volumes_iniciais)
                else:
                    print("[DEBUG] _ao_tocar_musica: Nenhum stem encontrado, mixer DESABILITADO")
                    _logger.info("Nenhum stem encontrado para esta faixa, mixer desabilitado")
                    self.tela_stems.definir_mixer(None)

                # Toca a música (stems ou arquivo original)
                if stems_carregados:
                    # Os stems ja foram carregados pelo load_stems_for_track
                    self.backend.player.play()
                else:
                    # Carrega o arquivo original se nao houver stems
                    self.backend.player.load(caminho)
                    self.backend.player.play()

                nome = Path(caminho).name
                self.barra_player.definir_faixa(nome)
                self.barra_player.definir_estado("playing")
                self.barra_player.definir_carregado(True)

                # Mostra a analise (BPM / tom) na barra do player, se houver
                analise_atual = None
                if track_id is not None and self.backend:
                    try:
                        row = self.backend.get_track(track_id)
                        if row and (row.get("bpm") or row.get("key")):

                            class _Analise:
                                def __init__(self, bpm, key):
                                    self.bpm = bpm
                                    self.key = key

                            analise_atual = _Analise(
                                row.get("bpm"),
                                row.get("key"),
                            )
                    except Exception:  # pragma: no cover
                        _logger.debug("Nao foi possível ler analise da faixa", exc_info=True)
                self.barra_player.definir_analise(analise_atual)
            except PlaybackError as e:
                from .ui.widgets.dialogs import error

                error(self, "Erro ao tocar", e.user_message or str(e), e.detail)
            except Exception:  # pragma: no cover
                _logger.exception("Erro ao tocar música")

    def _ao_separar_musica(self, caminho: str) -> None:
        """Inicia a separação de stems da faixa informada, utilizando o
        modelo e o dispositivo definidos em Configurações → Separação.

        Não navega para uma tela separada: a separação ocorre na tela
        unificada Separar Stems, exibindo o status na própria interface.
        """
        _logger.info("Separar: %s", caminho)
        if not self.backend:
            return

        # Encontra o track_id pelo caminho
        track_id = None
        for t in self.backend.list_tracks():
            if t.get("path") == caminho:
                track_id = t["id"]
                break

        if track_id is None:
            # Faixa não está na biblioteca: importa automaticamente antes
            # de separar, para que o usuário não precise adicionar manualmente.
            try:
                importados = self.backend.import_local_files([caminho])
            except Exception as e:  # pragma: no cover
                from .ui.widgets.dialogs import error

                error(self, "Erro ao importar faixa", str(e))
                return
            if not importados:
                self.tela_stems.definir_estado("Não foi possível importar a faixa.")
                return
            track_id = importados[0]

        # Obtém modelo e dispositivo das configurações (Configurações → Separação)
        modelo = self.backend.settings.get("separation-model") or "htdemucs"
        dispositivo = self.backend.settings.get("separation-device") or "auto"

        tarefa = self.backend.separate(track_id, modelo, dispositivo)
        self._task_separacao_atual = tarefa.id
        self._track_separando = track_id

        # Atualiza status na tela Player (tela unificada)
        self.tela_stems.definir_estado(
            f"Separando com {modelo} em {dispositivo}…", 0
        )
        # Não navega para a tela Separar Stems — a separação ocorre na tela unificada

    def _ao_excluir_musica(self, caminho: str) -> None:
        _logger.info("Excluir: %s", caminho)

    def _ao_remover_musica_por_caminho(self, caminho: str) -> None:
        """Remove uma faixa da biblioteca pelo caminho."""
        if not self.backend:
            return
        track_id = None
        for t in self.backend.list_tracks():
            if t.get("path") == caminho:
                track_id = t["id"]
                break
        if track_id is None:
            return
        self.backend.remove_track(track_id, delete_files=False)

    def _ao_salvar_copia(self, caminho: str | None = None) -> None:
        _logger.info("Salvar cópia: %s", caminho)

    def _ao_abrir_arquivo(self) -> None:
        _logger.info("Abrir arquivo")

    def _ao_analisar_atual(self) -> None:
        _logger.info("Analisar atual")

    def _ao_analisar(self, caminho: str) -> None:
        _logger.info("Analisar: %s", caminho)

    def _ao_mudar_volume_stem_stems(self, stem: str, volume: float) -> None:
        """Atualiza o volume de um stem no mixer de servico."""
        _logger.info("Volume stem %s: %s", stem, volume)
        if self.backend:
            try:
                self.backend.player.set_stem_volume(stem, volume)
            except Exception:  # pragma: no cover
                _logger.exception("Erro ao definir volume do stem %s", stem)

    def _ao_mudar_mudo_stem_stems(self, stem: str, mudo: bool) -> None:
        """Atualiza o mudo de um stem no mixer de servico."""
        _logger.info("Mudo stem %s: %s", stem, mudo)
        if self.backend:
            try:
                self.backend.player.set_stem_mute(stem, mudo)
            except Exception:  # pragma: no cover
                _logger.exception("Erro ao definir mudo do stem %s", stem)

    def _ao_mudar_solo_stem_stems(self, stem: str, solo: bool) -> None:
        """Atualiza o solo de um stem no mixer de servico."""
        _logger.info("Solo stem %s: %s", stem, solo)
        if self.backend:
            try:
                self.backend.player.set_stem_solo(stem, solo)
            except Exception:  # pragma: no cover
                _logger.exception("Erro ao definir solo do stem %s", stem)

    def _ao_mudar_volume_stem(self, stem: str, volume: float) -> None:
        """Atualiza o volume de um stem no mixer da tela Player."""
        _logger.info("Volume stem %s: %s", stem, volume)
        if self.backend:
            try:
                self.backend.player.set_stem_volume(stem, volume)
            except Exception:  # pragma: no cover
                _logger.exception("Erro ao definir volume do stem %s", stem)

    def _ao_converter(self, url: str, fmt: str) -> None:
        _logger.info("Converter: %s -> %s", url, fmt)
        if not self.backend:
            return
        try:
            tarefa = self.backend.start_download_and_convert(url, {"format": fmt})
        except Exception as e:  # pragma: no cover
            from .ui.widgets.dialogs import error

            error(self, "Erro ao iniciar conversão", str(e))
            return
        self.tela_conversor.adicionar_tarefa(tarefa.id, url)
        self.tela_conversor.definir_estado(f"Tarefa #{tarefa.id} iniciada: {url}")

    def _ao_converter_arquivos(self, caminhos: list[str], fmt: str) -> None:
        """Converte cada arquivo local escolhido na aba 'Por arquivo'."""
        if not self.backend:
            return
        if not caminhos:
            return
        for caminho in caminhos:
            try:
                tarefa = self.backend.convert_file(caminho, {"format": fmt})
            except Exception as e:  # pragma: no cover
                from .ui.widgets.dialogs import error

                error(self, "Erro ao iniciar conversão", f"{caminho}: {e}")
                continue
            titulo = Path(caminho).name
            self.tela_conversor.adicionar_tarefa(tarefa.id, titulo)
            self.tela_conversor.definir_estado(f"Tarefa #{tarefa.id} iniciada: {titulo}")

    def _ao_cancelar_conversao(self) -> None:
        _logger.info("Cancelar conversão")

    def _ao_escolher_pasta_destino(self) -> None:
        from .ui.widgets.dialogs import escolher_pasta

        pasta = escolher_pasta(self, "Escolher pasta de destino")
        if pasta:
            self.tela_conversor.definir_destino(pasta)

    def _ao_separar(self, modelo: str | None = None, dispositivo: str | None = None) -> None:
        """Callback legado da tela Separar Stems.

        Após a unificação, a separação é iniciada pela tela Player via
        _ao_separar_musica(), que utiliza o modelo e dispositivo das
        Configurações → Separação. A tela Separar Stems não possui mais
        seletor de faixa, modelo ou dispositivo.
        """
        _logger.info(
            "Separar stems (legado): modelo=%s dispositivo=%s", modelo, dispositivo
        )
        if self.backend:
            self.tela_stems.definir_estado(
                "A separação é iniciada pela tela Player (playlist)."
            )

    def _ao_cancelar_separacao(self) -> None:
        _logger.info("Cancelar separação")

    def _ao_tocar_stem(self, caminho: str) -> None:
        """Toca um stem selecionado na tela Separar Stems e habilita o mixer.

        Carrega todos os stems da faixa (cada um em seu próprio pipeline
        GStreamer) para reprodução sincronizada, e habilita o mixer na
        tela Player.
        """
        _logger.info("Tocar stem: %s", caminho)
        if self.backend and hasattr(self.backend, "player"):
            try:
                # Salva o caminho da faixa atual para persistir o mixer
                self._caminho_faixa_atual = caminho

                # Encontra o track ao qual este stem pertence (busca por caminho
                # de stem em todas as faixas da biblioteca).
                track_id = None
                for t in self.backend.list_tracks():
                    for s in self.backend.get_stems(t["id"]):
                        if s.get("path") == caminho:
                            track_id = t["id"]
                            break
                    if track_id is not None:
                        break

                stems_carregados = False
                if track_id is not None:
                    # Carrega todos os stems da faixa (reprodução sincronizada)
                    stems_carregados = self.backend.load_stems_for_track(track_id)
                else:
                    # Fallback: toca apenas o stem selecionado (arquivo único)
                    self.backend.player.load(caminho)
                    self.backend.player.play()
                    stems_carregados = True

                if stems_carregados and track_id is not None:
                    self.backend.player.play()

                nome = Path(caminho).name
                self.barra_player.definir_faixa(nome)
                self.barra_player.definir_estado("playing")
                self.barra_player.definir_carregado(True)

                # Habilita o mixer se houver stems para esta faixa (na tela Separar Stems)
                if track_id is not None:
                    stems = self.backend.get_stems(track_id)
                    if stems:
                        self.tela_stems.definir_mixer(stems)
                        volumes_iniciais = {
                            s.get("kind"): 1.0
                            for s in stems
                            if s.get("kind") in ("vocals", "drums", "bass", "other")
                        }
                        self.tela_stems.definir_volumes_stems(volumes_iniciais)
                        _logger.info("Mixer habilitado para stem: %s", caminho)
            except PlaybackError as e:
                from .ui.widgets.dialogs import error

                error(self, "Erro ao tocar stem", e.user_message or str(e), e.detail)
            except Exception:  # pragma: no cover
                _logger.exception("Erro ao tocar stem")

    # --- Player (callbacks da PlayerBar -> backend.player) ---
    def _ao_play_pause(self) -> None:
        if self.backend and hasattr(self.backend, "player"):
            try:
                self.backend.player.toggle()
            except PlaybackError as e:
                from .ui.widgets.dialogs import error

                error(self, "Erro do player", e.user_message or str(e), e.detail)

    def _ao_faixa_anterior(self) -> None:
        if self.backend and hasattr(self.backend, "player"):
            try:
                self.backend.player.previous()
            except Exception:
                _logger.exception("Erro na faixa anterior")

    def _ao_faixa_proxima(self) -> None:
        if self.backend and hasattr(self.backend, "player"):
            try:
                self.backend.player.next()
            except Exception:
                _logger.exception("Erro na próxima faixa")

    def _ao_buscar(self, segundos: float) -> None:
        if self.backend and hasattr(self.backend, "player"):
            try:
                self.backend.player.seek(segundos)
            except Exception:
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
    def _ao_adicionar_arquivo(self) -> None:
        """Importa arquivos de áudio locais para a biblioteca."""
        if not self.backend:
            return
        from .ui.widgets.dialogs import escolher_arquivo

        caminhos = escolher_arquivo(self, "Adicionar arquivos de áudio", mult=True)
        if isinstance(caminhos, str):
            caminhos = [caminhos]
        if not caminhos:
            return
        try:
            importados = self.backend.import_local_files(caminhos)
        except Exception as e:  # pragma: no cover
            from .ui.widgets.dialogs import error

            error(self, "Erro ao adicionar arquivos", str(e))
            return
        from .ui.widgets.dialogs import info

        info(self, "Arquivos adicionados", f"{len(importados)} arquivo(s) importado(s).")

    def _ao_remover_registro(self, track_id: int) -> None:
        if self.backend:
            self.backend.remove_track(track_id, delete_files=False)

    def _ao_excluir_arquivos(self, track_id: int) -> None:
        if self.backend:
            self.backend.remove_track(track_id, delete_files=True)

    def _ao_abrir_pasta(self, caminho: str) -> None:
        """Abre a pasta do arquivo com o gerenciador padrão do desktop."""
        _logger.info("Abrir pasta: %s", caminho)
        pasta = Path(caminho)
        if not pasta.is_dir():
            pasta = pasta.parent
        if not pasta.is_dir():
            from .ui.widgets.dialogs import error

            error(self, "Pasta indisponível", f"Não foi possível localizar: {caminho}")
            return

        uri = GLib.filename_to_uri(str(pasta), None) if GLib else pasta.as_uri()
        try:
            Gtk.show_uri_on_window(self, uri, Gdk.CURRENT_TIME)
            return
        except Exception:  # pragma: no cover - fallback para ambientes sem GTK URI
            _logger.debug("Gtk.show_uri_on_window falhou; tentando Gio", exc_info=True)
        try:
            from gi.repository import Gio

            Gio.AppInfo.launch_default_for_uri(uri, None)
        except Exception as e:  # pragma: no cover
            _logger.exception("Não foi possível abrir a pasta")
            from .ui.widgets.dialogs import error

            error(self, "Erro ao abrir pasta", str(e))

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
        from .ui.widgets.dialogs import error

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

    def _atualizar_disponibilidade_stems(self) -> None:
        """Sincroniza o aviso da tela Separar Stems com o venv do usuario."""
        disponivel = False
        if self.backend:
            try:
                disponivel = self.backend.separation.is_available()
            except Exception:  # pragma: no cover
                disponivel = False
        self.tela_stems.set_componentes_disponiveis(disponivel)

    def _ao_instalar_componente_stems(self, nome: str) -> None:
        """Instala o Demucs a partir da propria tela de separacao."""
        if not self.backend:
            return
        self.tela_stems.mostrar_instalacao("Instalando componente de separação…")
        try:
            tarefa = self.backend.install_component(nome)
            if tarefa is not None:
                self._task_instalacao_stems = tarefa.id
        except Exception as e:  # pragma: no cover
            _logger.exception("Erro ao instalar componente %s", nome)
            from .ui.widgets.dialogs import error

            error(self, "Erro ao instalar", str(e))
            self._atualizar_disponibilidade_stems()

    def _ao_instalar_componente(self, nome: str) -> None:
        """Instala um componente opcional via backend."""
        if not self.backend:
            return
        self.tela_configuracoes.atualizar_progresso_instalacao(0, f"Instalando {nome}…")
        try:
            self.backend.install_component(nome)
        except Exception as e:  # pragma: no cover
            _logger.exception("Erro ao instalar componente %s", nome)
            from .ui.widgets.dialogs import error

            error(self, "Erro ao instalar", str(e))

    def _ao_remover_componente(self, nome: str) -> None:
        """Remove um componente opcional via backend."""
        if not self.backend:
            return
        try:
            self.backend.remove_component(nome)
            # Atualiza a tabela de componentes
            deps = self.backend.component_status()
            self.tela_configuracoes.mostrar_dependencias(deps)
        except Exception as e:  # pragma: no cover
            _logger.exception("Erro ao remover componente %s", nome)
            from .ui.widgets.dialogs import error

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
        if task_id == self._task_instalacao_stems:
            self.tela_stems.definir_estado(message, int(progress))
        if task_id == self._task_separacao_atual:
            self.tela_stems.definir_estado(message, int(progress))
            self.tela_stems.definir_estado(message, int(progress))

    def _ao_task_finished(self, task_id: int, state: str) -> None:
        self.tela_conversor.finalizar_tarefa(task_id, state)
        _logger.info(
            "task.finished: task_id=%s, state=%s, _task_separacao_atual=%s, _track_separando=%s",
            task_id,
            state,
            self._task_separacao_atual,
            self._track_separando,
        )
        if task_id == self._task_instalacao_stems:
            self._task_instalacao_stems = None
            self._atualizar_disponibilidade_stems()
            self.tela_stems.definir_estado(
                "Componente de separação pronto para uso."
                if state == "succeeded"
                else "Falha ao instalar o componente de separação."
            )
        if task_id == self._task_separacao_atual:
            self.tela_stems.definir_estado("")
            if state == "succeeded" and self.backend and self._track_separando is not None:
                try:
                    stems = self.backend.get_stems(self._track_separando)
                    _logger.info("Stems encontrados: %s", stems)
                    # Mostra os arquivos gerados na tela Separar Stems
                    self.tela_stems.mostrar_stems(stems)
                    # Carrega o mixer na tela Separar Stems
                    self.tela_stems.definir_mixer(stems)
                    volumes_iniciais = {
                        s.get("kind"): 1.0
                        for s in stems
                        if s.get("kind") in ("vocals", "drums", "bass", "other")
                    }
                    self.tela_stems.definir_volumes_stems(volumes_iniciais)
                    self.tela_stems.definir_estado(
                        f"Separacao concluída: {len(stems)} stems prontos."
                    )
                except Exception:  # pragma: no cover
                    _logger.exception("Erro ao carregar stems após separação")
                    self.tela_stems.definir_estado("Erro ao carregar stems.")
            else:
                self.tela_stems.definir_estado("Separacao falhou.")
            self._task_separacao_atual = None
            self._track_separando = None

        # Atualiza biblioteca após tarefa de download/conversão
        if state == "succeeded" and self.backend:
            try:
                tracks = self.backend.list_tracks()
                self.tela_biblioteca.mostrar_musicas(tracks)
                self.tela_stems.mostrar_musicas(
                    [(t.get("title", ""), t.get("path", "")) for t in tracks]
                )
            except Exception:
                pass

    def _ao_library_changed(self) -> None:
        if self.backend:
            try:
                tracks = self.backend.list_tracks()
                self.tela_biblioteca.mostrar_musicas(tracks)
                self.tela_stems.mostrar_musicas(
                    [(t.get("title", ""), t.get("path", "")) for t in tracks]
                )
                # Atualiza a analise na barra do player se a faixa atual mudou no banco
                self._atualizar_analise_barra_player()
            except Exception:
                pass

    def _atualizar_analise_barra_player(self) -> None:
        """Atualiza o BPM/tom na barra do player para a faixa atualmente tocando."""
        if not self.backend or not self._caminho_faixa_atual:
            return
        try:
            for t in self.backend.list_tracks():
                caminho_db = t.get("path", "")
                caminho_nome = Path(self._caminho_faixa_atual).name
                if caminho_db == self._caminho_faixa_atual or Path(caminho_db).name == caminho_nome:
                    if t.get("bpm") or t.get("key"):

                        class _Analise:
                            def __init__(self, bpm, key):
                                self.bpm = bpm
                                self.key = key

                        self.barra_player.definir_analise(
                            _Analise(t.get("bpm"), t.get("key"))
                        )
                    break
        except Exception:  # pragma: no cover
            _logger.debug("Nao foi possível atualizar analise na barra do player", exc_info=True)

    def _ao_dependency_changed(self, component: str = "") -> None:
        """Atualiza a tabela de componentes após instalação/remoção."""
        if not self.backend:
            return
        try:
            deps = self.backend.component_status()
            self.tela_configuracoes.mostrar_dependencias(deps)
            self._atualizar_disponibilidade_stems()
        except Exception:  # pragma: no cover
            _logger.exception("Erro ao atualizar dependências")

    def _ao_notificar_tarefa(self, task_id: int, estado: str) -> None:
        """Envia notificacao do sistema quando uma tarefa conclui ou falha."""
        if self.application:
            self.application.notificar_tarefa(task_id, estado, "")
