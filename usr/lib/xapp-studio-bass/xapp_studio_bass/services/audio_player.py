"""Serviço de player de áudio (doc 08 - Player e mixer).

Baseado em GStreamer playbin. Suporta transporte completo, volume,
mudo, busca, metadados e eventos publicados na main loop do GTK.

Quando stems estão disponíveis, cada stem é reproduzido em um pipeline
GStreamer separado, permitindo controle independente de volume, mudo
e solo por canal (vocais, bateria, baixo, outros).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

import gi

gi.require_version("Gst", "1.0")
gi.require_version("GLib", "2.0")

from gi.repository import GLib, Gst  # noqa: E402

from ..domain.errors import PlaybackError  # noqa: E402

_logger = logging.getLogger(__name__)

#: Estados do player
PLAYER_STOPPED = "stopped"
PLAYER_LOADING = "loading"
PLAYER_PAUSED = "paused"
PLAYER_PLAYING = "playing"
PLAYER_BUFFERING = "buffering"
PLAYER_ERROR = "error"

#: Ordem de preferência para reportar posição/duração quando há stems
STEM_PRIORITY = ["vocals", "drums", "bass", "other"]


class AudioPlayer:
    """Reprodutor de áudio baseado no GStreamer playbin.

    Suporta reprodução de um único arquivo ou de múltiplos stems
    (cada stem em seu próprio pipeline GStreamer com controle
    independente de volume, mudo e solo).
    """

    def __init__(
        self,
        ao_mudar_estado: Callable[[str], None] | None = None,
        ao_terminar: Callable[[], None] | None = None,
        ao_erro: Callable[[str], None] | None = None,
        ao_metadados: Callable[[dict[str, str]], None] | None = None,
        ao_posicao: Callable[[float, float], None] | None = None,
    ) -> None:
        if not Gst.is_initialized():
            Gst.init(None)

        self._ao_mudar_estado = ao_mudar_estado
        self._ao_terminar = ao_terminar
        self._ao_erro = ao_erro
        self._ao_metadados = ao_metadados
        self._ao_posicao = ao_posicao

        # Pipeline único (arquivo simples) ou múltiplos (stems)
        self._pipeline = None
        self._bus = None
        self._bus_ids: list[int] = []
        self._stems_pipelines: dict[str, object] = {}
        self._stems_bus_ids: dict[str, list[int]] = {}

        self._estado = PLAYER_STOPPED
        self._caminho: Path | None = None
        self._caminhos_stems: dict[str, str] = {}
        self._volume = 0.8
        self._mudo = False
        self._stems_volume: dict[str, float] = {
            "vocals": 1.0,
            "drums": 1.0,
            "bass": 1.0,
            "other": 1.0,
        }
        self._stems_mute: dict[str, bool] = {
            "vocals": False,
            "drums": False,
            "bass": False,
            "other": False,
        }
        self._stems_solo: dict[str, bool] = {
            "vocals": False,
            "drums": False,
            "bass": False,
            "other": False,
        }
        self._metadados: dict[str, str] = {}
        self._liberado = False
        self._id_timer: int | None = None
        self._duracao = 0.0

    # ------------------------------------------------------------------
    # Propriedades
    # ------------------------------------------------------------------
    @property
    def estado(self) -> str:
        return self._estado

    @property
    def carregado(self) -> bool:
        return self._pipeline is not None or bool(self._stems_pipelines)

    @property
    def tocando(self) -> bool:
        return self._estado == PLAYER_PLAYING

    @property
    def caminho_atual(self) -> Path | None:
        return self._caminho

    @property
    def metadados(self) -> dict[str, str]:
        return dict(self._metadados)

    @property
    def volume(self) -> float:
        return self._volume

    @property
    def mudo(self) -> bool:
        return self._mudo

    @property
    def stems_volumes(self) -> dict[str, float]:
        return dict(self._stems_volume)

    @property
    def stems_mute(self) -> dict[str, bool]:
        return dict(self._stems_mute)

    @property
    def stems_solo(self) -> dict[str, bool]:
        return dict(self._stems_solo)

    # ------------------------------------------------------------------
    # Transporte
    # ------------------------------------------------------------------
    def load(self, caminho: str | Path) -> None:
        """Carrega um arquivo de áudio (pronto para tocar).

        Usa um único pipeline playbin. Para stems, use load_stems().
        """
        self._parar_todos_pipelines()
        self._descartar_pipelines()

        alvo = Path(caminho)
        if not alvo.is_file():
            raise PlaybackError(
                "O arquivo selecionado não existe.",
                user_message="O arquivo selecionado não existe.",
                detail=f"Caminho: {alvo}",
            )

        try:
            pipeline = Gst.ElementFactory.make("playbin", "studio-player")
        except Exception as erro:
            raise PlaybackError(
                "Não foi possível iniciar o player.",
                user_message="Não foi possível iniciar o player.",
                detail=str(erro),
            ) from erro

        if pipeline is None:
            raise PlaybackError(
                "O elemento playbin do GStreamer não está disponível.",
                user_message="O player não está disponível no sistema.",
            )

        pipeline.set_property("uri", Gst.filename_to_uri(str(alvo)))
        pipeline.set_property("volume", self._volume)
        pipeline.set_property("mute", self._mudo)

        self._caminho = alvo
        self._caminhos_stems = {}
        self._metadados = {}
        self._instalar_pipeline(pipeline)
        self._definir_estado(PLAYER_LOADING)

    def load_stems(self, caminhos: dict[str, str]) -> None:
        """Carrega múltiplos stems para reprodução sincronizada.

        caminhos: dict com 'kind' -> caminho do arquivo (ex: {'vocals': '/tmp/.../vocals.wav'})
        Cada stem é reproduzido em seu próprio pipeline GStreamer.
        """
        self._parar_todos_pipelines()
        self._descartar_pipelines()

        if not caminhos:
            raise PlaybackError(
                "Nenhum stem fornecido.",
                user_message="Nenhum stem fornecido.",
            )

        # Verifica se todos os arquivos existem
        for kind, caminho in caminhos.items():
            alvo = Path(caminho)
            if not alvo.is_file():
                raise PlaybackError(
                    f"Arquivo do stem não existe: {kind}",
                    user_message=f"Arquivo do stem não encontrado: {kind}",
                    detail=f"Caminho: {alvo}",
                )

        self._caminhos_stems = dict(caminhos)
        self._caminho = None  # Não há caminho único quando há stems
        self._metadados = {}

        # Cria um pipeline por stem
        primeiro = True
        for kind in STEM_PRIORITY:
            if kind not in caminhos:
                continue
            caminho = caminhos[kind]
            try:
                pipeline = Gst.ElementFactory.make("playbin", f"studio-stem-{kind}")
            except Exception as erro:
                raise PlaybackError(
                    "Não foi possível iniciar o player de stem.",
                    user_message="Não foi possível iniciar o player de stem.",
                    detail=str(erro),
                ) from erro

            if pipeline is None:
                raise PlaybackError(
                    f"O elemento playbin do GStreamer não está disponível para {kind}.",
                    user_message="O player de stem não está disponível.",
                )

            uri = Gst.filename_to_uri(caminho)
            pipeline.set_property("uri", uri)
            # Volume inicial: 0 se solo estiver ativo e este stem não for o solo
            if any(self._stems_solo.values()) and not self._stems_solo.get(kind, False):
                vol = 0.0
            else:
                vol = self._stems_volume.get(kind, 1.0)
            pipeline.set_property("volume", vol)
            pipeline.set_property("mute", self._stems_mute.get(kind, False))

            self._instalar_pipeline_stem(kind, pipeline)

            if primeiro:
                primeiro = False
                self._definir_estado(PLAYER_LOADING)

        # Sincroniza todos os stems na posição 0 (FLUSH) para que comecem
        # exatamente juntos, evitando desalinhamento entre canais.
        for pipeline in self._stems_pipelines.values():
            try:
                pipeline.seek_simple(
                    Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT, 0
                )
            except Exception:
                # Seek pode falhar antes do prerrolar; ignora e tenta no play()
                pass

        # Inicia o timer de atualização de posição (igual ao pipeline único)
        self._iniciar_timer()

    def _instalar_pipeline(self, pipeline) -> None:
        """Conecta o bus do GStreamer para pipeline único."""
        self._pipeline = pipeline
        bus = pipeline.get_bus()
        bus.add_signal_watch()
        self._bus = bus
        self._bus_ids = [
            bus.connect("message::eos", self._ao_eos),
            bus.connect("message::error", self._ao_mensagem_erro),
            bus.connect("message::state-changed", self._ao_estado_mudou),
            bus.connect("message::duration-changed", self._ao_duracao_mudou),
            bus.connect("message::tag", self._ao_tag),
        ]
        pipeline.set_state(Gst.State.PAUSED)
        self._iniciar_timer()

    def _instalar_pipeline_stem(self, kind: str, pipeline) -> None:
        """Conecta o bus do GStreamer para pipeline de um stem."""
        self._stems_pipelines[kind] = pipeline
        bus = pipeline.get_bus()
        bus.add_signal_watch()
        self._stems_bus_ids[kind] = [
            bus.connect("message::eos", lambda *args, k=kind: self._ao_eos_stem(k, *args)),
            bus.connect(
                "message::error", lambda *args, k=kind: self._ao_mensagem_erro_stem(k, *args)
            ),
            bus.connect(
                "message::state-changed",
                lambda *args, k=kind: self._ao_estado_mudou_stem(k, *args),
            ),
            bus.connect(
                "message::duration-changed",
                lambda *args, k=kind: self._ao_duracao_mudou_stem(k, *args),
            ),
            bus.connect("message::tag", self._ao_tag),
        ]
        pipeline.set_state(Gst.State.PAUSED)

    def _parar_todos_pipelines(self) -> None:
        """Para todos os pipelines (único e stems)."""
        if self._pipeline is not None:
            try:
                self._pipeline.set_state(Gst.State.NULL)
            except Exception:
                pass
        for _kind, pipeline in self._stems_pipelines.items():
            try:
                pipeline.set_state(Gst.State.NULL)
            except Exception:
                pass

    def _descartar_pipelines(self) -> None:
        """Descarta todos os pipelines."""
        self._descartar_pipeline()
        for kind in list(self._stems_pipelines.keys()):
            self._descartar_pipeline_stem(kind)

    def _descartar_pipeline(self) -> None:
        """Leva o pipeline único para NULL e solta referências."""
        self._parar_timer()
        if self._pipeline is None:
            self._bus_ids = []
            self._bus = None
            return
        pipeline = self._pipeline
        try:
            pipeline.set_state(Gst.State.NULL)
            pipeline.get_state(3 * Gst.SECOND)
        except Exception:
            _logger.debug("Não foi possível esperar o estado NULL", exc_info=True)
        if self._bus is not None:
            for identificador in self._bus_ids:
                try:
                    self._bus.disconnect(identificador)
                except Exception:
                    pass
            self._bus.remove_signal_watch()
            self._bus = None
        self._bus_ids = []
        self._pipeline = None

    def _descartar_pipeline_stem(self, kind: str) -> None:
        """Leva o pipeline de um stem para NULL."""
        pipeline = self._stems_pipelines.get(kind)
        if pipeline is None:
            return
        try:
            pipeline.set_state(Gst.State.NULL)
            pipeline.get_state(3 * Gst.SECOND)
        except Exception:
            _logger.debug("Não foi possível esperar estado NULL do stem %s", kind, exc_info=True)
        bus_ids = self._stems_bus_ids.pop(kind, [])
        if bus_ids:
            bus = pipeline.get_bus()
            for identificador in bus_ids:
                try:
                    bus.disconnect(identificador)
                except Exception:
                    pass
            try:
                bus.remove_signal_watch()
            except Exception:
                pass
        self._stems_pipelines.pop(kind, None)

    # ------------------------------------------------------------------
    # Controle de stems (mixer)
    # ------------------------------------------------------------------
    def set_stem_volume(self, kind: str, volume: float) -> None:
        """Define o volume de um stem específico (0.0 a 1.5)."""
        if kind not in self._stems_pipelines and kind not in self._caminhos_stems:
            return
        vol = max(0.0, min(1.5, float(volume)))
        self._stems_volume[kind] = vol
        # Se solo está ativo e este stem não é o solo, volume é 0
        if any(self._stems_solo.values()) and not self._stems_solo.get(kind, False):
            vol = 0.0
        pipeline = self._stems_pipelines.get(kind)
        if pipeline is not None:
            pipeline.set_property("volume", vol)

    def set_stem_mute(self, kind: str, mudo: bool) -> None:
        """Liga ou desliga o silêncio de um stem específico."""
        if kind not in self._stems_pipelines and kind not in self._caminhos_stems:
            return
        self._stems_mute[kind] = bool(mudo)
        pipeline = self._stems_pipelines.get(kind)
        if pipeline is not None:
            pipeline.set_property("mute", self._stems_mute[kind])

    def set_stem_solo(self, kind: str, solo: bool) -> None:
        """Liga ou desliga o solo de um stem específico."""
        if kind not in self._stems_pipelines and kind not in self._caminhos_stems:
            return
        self._stems_solo[kind] = bool(solo)
        # Recalcula volumes de todos os stems baseado no solo
        qualquer_solo = any(self._stems_solo.values())
        for k in self._stems_pipelines:
            pipeline = self._stems_pipelines[k]
            if qualquer_solo and not self._stems_solo.get(k, False):
                pipeline.set_property("volume", 0.0)
                pipeline.set_property("mute", True)
            else:
                pipeline.set_property("volume", self._stems_volume.get(k, 1.0))
                pipeline.set_property("mute", self._stems_mute.get(k, False))

    # ------------------------------------------------------------------
    # Transporte (afeta todos os pipelines)
    # ------------------------------------------------------------------
    def play(self) -> None:
        """Inicia (ou retoma) a reprodução de todos os pipelines."""
        tem_pipeline = self._pipeline is not None or bool(self._stems_pipelines)
        if not tem_pipeline:
            raise PlaybackError(
                "Nenhuma música carregada.",
                user_message="Nenhuma música carregada.",
            )
        if self._pipeline is not None:
            self._pipeline.set_state(Gst.State.PLAYING)
        for pipeline in self._stems_pipelines.values():
            pipeline.set_state(Gst.State.PLAYING)
        self._definir_estado(PLAYER_PLAYING)

    def pause(self) -> None:
        """Pausa a reprodução (mantém as faixas carregadas)."""
        if self._pipeline is not None:
            self._pipeline.set_state(Gst.State.PAUSED)
        for pipeline in self._stems_pipelines.values():
            pipeline.set_state(Gst.State.PAUSED)
        self._definir_estado(PLAYER_PAUSED)

    def toggle(self) -> None:
        """Alterna entre tocar e pausar."""
        if self._estado == PLAYER_PLAYING:
            self.pause()
        else:
            self.play()

    def stop(self) -> None:
        """Para a reprodução e descarta as faixas carregadas."""
        self._parar_todos_pipelines()
        self._caminho = None
        self._caminhos_stems = {}
        self._metadados = {}
        self._definir_estado(PLAYER_STOPPED)

    def next(self) -> None:
        """Avança para a próxima faixa (chamado pela fila externa)."""
        self.stop()

    def previous(self) -> None:
        """Volta ao início da faixa atual (se position > 3s)."""
        if self._pipeline is None and not self._stems_pipelines:
            return
        posicao = self.get_position()
        if posicao > 3.0:
            self.seek(0.0)
        else:
            self.stop()

    def seek(self, segundos: float) -> None:
        """Move a reprodução para outro ponto da faixa."""
        alvo = max(0.0, float(segundos))
        duracao = self.get_duration()
        if duracao > 0:
            alvo = min(alvo, duracao)
        nanossegundos = int(alvo * Gst.SECOND)
        flags = Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT

        pipelines = []
        if self._pipeline is not None:
            pipelines.append(self._pipeline)
        pipelines.extend(self._stems_pipelines.values())

        for pipeline in pipelines:
            try:
                pipeline.seek_simple(Gst.Format.TIME, flags, nanossegundos)
            except Exception as erro:
                raise PlaybackError(
                    "Não foi possível mudar a posição da reprodução.",
                    user_message="Não foi possível buscar a posição.",
                    detail=str(erro),
                ) from erro

    # ------------------------------------------------------------------
    # Volume e mudo (apenas para pipeline único; stems usam set_stem_*)
    # ------------------------------------------------------------------
    def set_volume(self, volume: float) -> None:
        """Define o volume geral (0.0 a 1.0)."""
        self._volume = max(0.0, min(1.0, float(volume)))
        if self._pipeline is not None:
            self._pipeline.set_property("volume", self._volume)

    def get_volume(self) -> float:
        return self._volume

    def set_mute(self, mudo: bool) -> None:
        """Liga ou desliga o silêncio do pipeline único."""
        self._mudo = bool(mudo)
        if self._pipeline is not None:
            self._pipeline.set_property("mute", self._mudo)

    def get_mute(self) -> bool:
        return self._mudo

    # ------------------------------------------------------------------
    # Posição e duração
    # ------------------------------------------------------------------
    def _obter_pipeline_principal(self):
        """Retorna o pipeline principal para posição/duração.
        Prioriza o stem 'vocals' quando há stems, senão o pipeline único."""
        for kind in STEM_PRIORITY:
            if kind in self._stems_pipelines:
                return self._stems_pipelines[kind]
        return self._pipeline

    def get_position(self) -> float:
        """Posição atual da reprodução em segundos."""
        pipeline = self._obter_pipeline_principal()
        if pipeline is None:
            return 0.0
        ok, posicao = pipeline.query_position(Gst.Format.TIME)
        if not ok or posicao < 0:
            return 0.0
        return posicao / Gst.SECOND

    def get_duration(self) -> float:
        """Duração da faixa carregada em segundos."""
        pipeline = self._obter_pipeline_principal()
        if pipeline is None:
            return 0.0
        ok, duracao = pipeline.query_duration(Gst.Format.TIME)
        if not ok or duracao < 0:
            return 0.0
        return duracao / Gst.SECOND

    # ------------------------------------------------------------------
    # Recursos
    # ------------------------------------------------------------------
    def liberar(self) -> None:
        """Libera todos os recursos do player (idempotente)."""
        self._liberado = True
        self._parar_timer()
        self._descartar_pipelines()
        self._caminho = None
        self._caminhos_stems = {}
        self._metadados = {}
        self._estado = PLAYER_STOPPED

    # ------------------------------------------------------------------
    # Timer
    # ------------------------------------------------------------------
    def _iniciar_timer(self) -> None:
        """Inicia o timer de atualização de posição (250 ms)."""
        self._parar_timer()
        if GLib is not None:
            self._id_timer = GLib.timeout_add(250, self._atualizar_posicao)

    def _parar_timer(self) -> None:
        if self._id_timer is not None and GLib is not None:
            GLib.source_remove(self._id_timer)
            self._id_timer = None

    def _atualizar_posicao(self) -> bool:
        """Chamado pelo timer para atualizar posição (só enquanto tocando)."""
        if self._estado == PLAYER_PLAYING:
            pipeline = self._obter_pipeline_principal()
            if pipeline is not None:
                posicao = self.get_position()
                duracao = self.get_duration()
                if self._ao_posicao is not None:
                    self._ao_posicao(posicao, duracao)
        return GLib.SOURCE_CONTINUE if GLib is not None else False

    def _definir_estado(self, estado: str) -> None:
        if estado == self._estado:
            return
        self._estado = estado
        if self._ao_mudar_estado is not None and not self._liberado:
            GLib.idle_add(self._ao_mudar_estado, estado)

    def _notificar_erro(self, mensagem: str, detalhes: str = "") -> None:
        _logger.warning("Erro no player: %s (%s)", mensagem, detalhes)
        self._definir_estado(PLAYER_ERROR)
        if self._ao_erro is not None and not self._liberado:
            GLib.idle_add(self._ao_erro, mensagem)

    # --- callbacks do bus (pipeline único) -----------------------------
    def _ao_eos(self, _bus, _mensagem) -> None:
        """Fim da faixa."""
        self._definir_estado(PLAYER_STOPPED)
        if self._ao_terminar is not None and not self._liberado:
            GLib.idle_add(self._ao_terminar)

    def _ao_mensagem_erro(self, _bus, mensagem) -> None:
        erro, detalhes = mensagem.parse_error()
        self._descartar_pipeline()
        self._notificar_erro(
            erro.message or "Não foi possível tocar o áudio.",
            detalhes or "",
        )

    def _ao_estado_mudou(self, _bus, mensagem) -> None:
        if mensagem.src is not self._pipeline:
            return
        _antigo, novo, _pendente = mensagem.parse_state_changed()
        if novo == Gst.State.PLAYING:
            self._definir_estado(PLAYER_PLAYING)
        elif novo == Gst.State.PAUSED:
            if self._estado != PLAYER_LOADING:
                self._definir_estado(PLAYER_PAUSED)
        elif novo == Gst.State.NULL:
            self._definir_estado(PLAYER_STOPPED)

    def _ao_duracao_mudou(self, _bus, _mensagem) -> None:
        if self._estado == PLAYER_LOADING:
            self._definir_estado(PLAYER_PAUSED)

    def _ao_tag(self, _bus, mensagem) -> None:
        """Metadados da faixa (título, artista, álbum)."""
        try:
            lista = mensagem.parse_tag()
        except Exception:
            return
        if lista is None:
            return

        dados: dict[str, str] = {}
        for chave in ("title", "artist", "album", "album-artist"):
            encontrado, valor = lista.get_string_index(chave, 0)
            if encontrado and valor:
                dados[chave] = valor

        encontrado, data = lista.get_date_time_index("datetime", 0)
        if encontrado and data is not None and data.has_year():
            dados["date"] = str(data.get_year())

        if not dados:
            return

        self._metadados.update(dados)
        if self._ao_metadados is not None and not self._liberado:
            GLib.idle_add(self._ao_metadados, dict(self._metadados))

    # --- callbacks do bus (stems) --------------------------------------
    def _ao_eos_stem(self, kind: str, _bus, _mensagem) -> None:
        """Fim de um stem."""
        _logger.debug("Stem %s terminou", kind)

    def _ao_mensagem_erro_stem(self, kind: str, _bus, mensagem) -> None:
        erro, detalhes = mensagem.parse_error()
        _logger.warning("Erro no stem %s: %s (%s)", kind, erro.message, detalhes)

    def _ao_estado_mudou_stem(self, kind: str, _bus, mensagem) -> None:
        pipeline = self._stems_pipelines.get(kind)
        if mensagem.src is not pipeline:
            return
        _antigo, novo, _pendente = mensagem.parse_state_changed()
        if novo == Gst.State.PLAYING:
            pass  # Stem começou a tocar
        elif novo == Gst.State.PAUSED:
            pass  # Stem pausado
        elif novo == Gst.State.NULL:
            pass  # Stem parado

    def _ao_duracao_mudou_stem(self, kind: str, _bus, _mensagem) -> None:
        pass