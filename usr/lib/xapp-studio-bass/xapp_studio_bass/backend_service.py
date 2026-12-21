"""Fachada unica para a UI (doc 05 - Arquitetura).

A UI so conhece esta classe. Liga aos servicos reais de download,
conversao, analise, separacao e player.
"""

from __future__ import annotations

import tempfile
from datetime import UTC, datetime
from pathlib import Path

from .application.events import EventBus
from .application.task_manager import TaskManager
from .config.settings import AppSettings
from .infrastructure.database import Database
from .infrastructure.dependencies import ComponentInstaller
from .infrastructure.files import safe_filename
from .paths import build as build_paths
from .services.analysis import AnalysisService
from .services.audio_player import AudioPlayer
from .services.converter import ConverterService
from .services.downloader import DownloaderService
from .services.library import LibraryService
from .services.mixer import MixerService
from .services.separation import DEFAULT_MODEL, SeparationService


class BackendService:
    def __init__(self) -> None:
        self.caminhos = build_paths()
        self.caminhos.ensure_directories()
        self._db = Database(self.caminhos.database_path)
        self._bus = EventBus()
        self._recover_interrupted()
        self._task_manager = TaskManager(self._db, self._bus)
        self.settings = AppSettings()
        self.library = LibraryService(self._db)
        self.downloader = DownloaderService()
        self.converter = ConverterService()
        self.analysis = AnalysisService(database=self._db)
        self.separation = SeparationService()
        self._player = AudioPlayer(
            ao_mudar_estado=self._ao_player_estado,
            ao_terminar=self._ao_player_terminou,
            ao_erro=self._ao_player_erro,
            ao_metadados=self._ao_player_metadados,
            ao_posicao=self._ao_player_posicao,
        )
        self.mixer = MixerService()
        self._auto_setup_submetido = False

        # Registra executores de tarefa no task_manager
        self._task_manager.registrar_executor("download", self._executar_download)
        self._task_manager.registrar_executor("convert", self._executar_conversao)
        self._task_manager.registrar_executor("analyze", self._executar_analise)
        self._task_manager.registrar_executor("separate", self._executar_separacao)
        self._task_manager.registrar_executor("install", self._executar_instalacao)

    # ------------------------------------------------------------------
    # Recuperacao de tarefas interrompidas (doc 05)
    # ------------------------------------------------------------------
    def _recover_interrupted(self) -> None:
        self._db.recover_interrupted_tasks()

    # ------------------------------------------------------------------
    # Executores de tarefa (rodam em thread do task_manager)
    # ------------------------------------------------------------------
    def _executar_download(self, task_id: int, params: dict, reporter, token) -> None:
        """Executa download + conversao de uma URL."""
        url = params.get("url", "")
        fmt = params.get("format", "mp3")
        preset = params.get("preset")

        tmp_base = self.caminhos.CACHE_DIR / "tmp"
        tmp_base.mkdir(parents=True, exist_ok=True)
        try:
            with tempfile.TemporaryDirectory(dir=str(tmp_base)) as tmpdir:
                # 1. Download
                resultado = self.downloader.download(
                    url,
                    tmpdir,
                    token,
                    on_progress=lambda pct, msg: reporter.update(pct * 0.6, f"Baixando: {msg}"),
                )

                if token.cancelled:
                    return

                caminho_origem = resultado["caminho"]
                titulo = resultado.get("titulo", "") or Path(caminho_origem).stem
                artista = resultado.get("artista", "") or None
                duracao = resultado.get("duracao_s")
                source_url = resultado.get("source_url", "")

                # 2. Define destino final na pasta de downloads
                download_dir_str = self.settings.get("download-dir") or ""
                if download_dir_str:
                    download_dir = Path(download_dir_str)
                else:
                    download_dir = self.caminhos.MUSIC_DIR / "downloads"
                download_dir.mkdir(parents=True, exist_ok=True)

                nome_base = safe_nome(titulo, artista)
                destino = download_dir / f"{nome_base}.{fmt}"

                # 3. Conversao
                caminho_final = self.converter.converter(
                    caminho_origem,
                    str(destino),
                    fmt,
                    preset,
                    token=token,
                    on_progress=lambda pct, msg: reporter.update(
                        60.0 + pct * 0.4, f"Convertendo: {msg}"
                    ),
                )

                if token.cancelled:
                    return

                # 4. Grava na biblioteca
                self.library.add_track(
                    {
                        "path": caminho_final,
                        "title": Path(caminho_final).stem,
                        "artist": artista,
                        "duration_s": duracao,
                        "format": fmt,
                        "source_url": source_url,
                        "created_at": datetime.now(UTC).isoformat(),
                    }
                )

                reporter.update(100.0, "Concluído")
                self._bus.publish("library.changed")

        except Exception:
            # Limpeza de temporarios já é feita pelo TemporaryDirectory
            raise

    def _executar_conversao(self, task_id: int, params: dict, reporter, token) -> None:
        """Executa conversão de arquivo local."""
        origem = params.get("path", "")
        fmt = params.get("format", "mp3")
        preset = params.get("preset")

        origem_path = Path(origem)
        if not origem_path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {origem}")

        download_dir_str = self.settings.get("download-dir") or ""
        if download_dir_str:
            download_dir = Path(download_dir_str)
        else:
            download_dir = self.caminhos.MUSIC_DIR / "convertidos"
        download_dir.mkdir(parents=True, exist_ok=True)

        nome_base = safe_nome(origem_path.stem, None)
        destino = download_dir / f"{nome_base}.{fmt}"

        caminho_final = self.converter.converter(
            origem,
            str(destino),
            fmt,
            preset,
            token=token,
            on_progress=lambda pct, msg: reporter.update(pct, msg),
        )

        # Grava na biblioteca
        self.library.add_track(
            {
                "path": caminho_final,
                "title": Path(caminho_final).stem,
                "artist": None,
                "format": fmt,
                "created_at": datetime.now(UTC).isoformat(),
            }
        )

        reporter.update(100.0, "Concluído")
        self._bus.publish("library.changed")

    def _executar_analise(self, task_id: int, params: dict, reporter, token) -> None:
        """Executa analise de BPM e tom de uma faixa da biblioteca."""
        track_id = params.get("track_id")
        if track_id is None:
            raise ValueError("track_id nao informado para analise")

        # Busca a faixa no banco
        row = self._db.get_track(track_id)
        if row is None:
            raise FileNotFoundError(f"Faixa nao encontrada: id={track_id}")

        from .domain.models import Track

        track = Track(
            id=row["id"],
            path=row["path"],
            title=row["title"],
            artist=row["artist"],
            duration_s=row["duration_s"],
            format=row["format"],
            bitrate_kbps=row["bitrate_kbps"],
            source_url=row["source_url"],
            bpm=row["bpm"],
            key=row["key"],
            created_at=row["created_at"],
            last_played_at=row["last_played_at"],
        )

        resultado = self.analysis.analyze(track, token, lambda pct, msg: reporter.update(pct, msg))

        reporter.update(100.0, f"Analise concluida: BPM {resultado.bpm}, Tom {resultado.key}")
        self._bus.publish("library.changed")

    def _executar_separacao(self, task_id: int, params: dict, reporter, token) -> None:
        """Executa separacao de stems de uma faixa da biblioteca."""
        track_id = params.get("track_id")
        model = params.get("model", DEFAULT_MODEL)
        device = params.get("device", "auto")

        if track_id is None:
            raise ValueError("track_id nao informado para separacao")

        row = self._db.get_track(track_id)
        if row is None:
            raise FileNotFoundError(f"Faixa nao encontrada: id={track_id}")

        from .domain.models import Track

        track = Track(
            id=row["id"],
            path=row["path"],
            title=row["title"],
            artist=row["artist"],
            duration_s=row["duration_s"],
            format=row["format"],
            bitrate_kbps=row["bitrate_kbps"],
            source_url=row["source_url"],
            bpm=row["bpm"],
            key=row["key"],
            created_at=row["created_at"],
            last_played_at=row["last_played_at"],
        )

        stems = self.separation.separate(
            track,
            model,
            device,
            token,
            lambda pct, msg: reporter.update(pct, msg),
        )

        reporter.update(100.0, f"Separacao concluida: {len(stems)} stems")
        self._bus.publish("library.changed")

    def _executar_instalacao(self, task_id: int, params: dict, reporter, token) -> None:
        """Executa instalação de componente opcional."""
        from .infrastructure.dependencies import ComponentInstaller

        nome = params.get("component", "")
        if nome == "auto":
            # Reusa o tipo 'install' (o CHECK do banco nao aceita 'auto-setup').
            self._executar_auto_setup(task_id, params, reporter, token)
            return
        instalador = ComponentInstaller(self.caminhos)

        def on_line(linha: str) -> None:
            reporter.update(50.0, linha)

        instalador.install_component(nome, on_line=on_line, token=token)
        reporter.update(100.0, "Componente instalado")
        self._bus.publish("dependency.changed", component=nome)

    def _executar_auto_setup(self, task_id: int, params: dict, reporter, token) -> None:
        """Instala na primeira execucao os componentes que estiverem faltando."""
        instalador = ComponentInstaller(self.caminhos)
        if not instalador.setup_pendente():
            reporter.update(100.0, "Componentes ja configurados")
            return

        def on_line(linha: str) -> None:
            reporter.update(50.0, linha)

        instalados = instalador.ensure_components(on_line=on_line, token=token)
        instalador.marcar_setup_concluido()
        for nome in instalados:
            self._bus.publish("dependency.changed", component=nome)
        reporter.update(100.0, "Componentes prontos para uso")

    # ------------------------------------------------------------------
    # Tarefas (API para a UI)
    # ------------------------------------------------------------------
    def start_download_and_convert(self, url: str, options: dict):
        return self._task_manager.submit("download", {"url": url, **options})

    def convert_file(self, path: str, options: dict):
        return self._task_manager.submit("convert", {"path": path, **options})

    def analyze(self, track_id: int):
        return self._task_manager.submit("analyze", {"track_id": track_id})

    def separate(self, track_id: int, model: str, device: str):
        return self._task_manager.submit(
            "separate", {"track_id": track_id, "model": model, "device": device}
        )

    def cancel(self, task_id: int) -> None:
        self._task_manager.cancel(task_id)

    def retry(self, task_id: int):
        return self._task_manager.retry(task_id)

    def list_tasks(self, limit: int = 200):
        return self._task_manager.list_tasks(limit=limit)

    # ------------------------------------------------------------------
    # Biblioteca
    # ------------------------------------------------------------------
    def list_tracks(self, query=None, order=None):
        return self.library.list_tracks(query=query, order=order)

    def import_local_files(self, paths: list[str]) -> list[int]:
        """Importa arquivos locais existentes para a biblioteca."""
        importados: list[int] = []
        for caminho in paths:
            caminho_path = Path(caminho).expanduser()
            if not caminho_path.is_file():
                continue
            importados.append(self.library.import_file(str(caminho_path)))
        if importados:
            self._bus.publish("library.changed")
        return importados

    def get_track(self, track_id: int):
        return self._db.get_track(track_id)

    def get_stems(self, track_id: int) -> list[dict]:
        """Retorna os stems de uma faixa (kind, path, model, created_at)."""
        return self._db.list_stems(track_id)

    @staticmethod
    def _normalizar_caminho(caminho: str) -> str:
        """Normaliza um caminho para comparacao robusta.

        Expande ~, resolve caminhos relativos, normaliza separadores
        e retorna o caminho absoluto em lowercase para comparacao.
        """
        try:
            p = Path(caminho).expanduser()
            if not p.is_absolute():
                p = Path.cwd() / p
            return str(p.resolve()).lower()
        except Exception:
            # Fallback: apenas normaliza separadores e lowercase
            return str(Path(caminho)).lower()

    def get_stems_por_caminho(self, caminho: str) -> list[dict]:
        """Busca stems de uma faixa pelo caminho do arquivo.

        Tenta comparacao exata, por caminho normalizado e por nome do arquivo.
        """
        caminho_normalizado = self._normalizar_caminho(caminho)
        caminho_nome = Path(caminho).name.lower()

        for t in self.list_tracks():
            caminho_db = t.get("path", "")

            # Tentativa 1: comparacao exata
            if caminho_db == caminho:
                return self.get_stems(t["id"])

            # Tentativa 2: comparacao por caminho normalizado (resolvido)
            try:
                if self._normalizar_caminho(caminho_db) == caminho_normalizado:
                    return self.get_stems(t["id"])
            except Exception:
                pass

            # Tentativa 3: comparacao por nome do arquivo (case-insensitive)
            if Path(caminho_db).name.lower() == caminho_nome:
                return self.get_stems(t["id"])

        return []

    def detectar_stems_em_disco(self, caminho_origem: str) -> list[dict]:
        """Detecta arquivos de stem em disco para uma faixa original.

        Procura na pasta MUSIC_DIR/stems/<nome_faixa>/<modelo>/<stem>.wav.
        Retorna lista de dicts com kind e path para cada stem encontrado.
        """
        stems: list[dict] = []
        try:
            caminho_path = Path(caminho_origem)
            nome_faixa = caminho_path.stem
            stems_dir = self.caminhos.MUSIC_DIR / "stems"

            if not stems_dir.is_dir():
                return stems

            # Modelos conhecidos (mesmos usados na tela de separacao)
            modelos = ("htdemucs", "htdemucs_ft", "mdx_extra")
            kinds = ("vocals", "drums", "bass", "other")

            for modelo in modelos:
                pasta_modelo = stems_dir / nome_faixa / modelo
                if not pasta_modelo.is_dir():
                    continue

                stems_encontrados = 0
                for kind in kinds:
                    arquivo_stem = pasta_modelo / f"{kind}.wav"
                    if arquivo_stem.is_file():
                        stems.append(
                            {
                                "kind": kind,
                                "path": str(arquivo_stem),
                                "model": modelo,
                                "created_at": "",
                            }
                        )
                        stems_encontrados += 1

                # Se encontrou os 4 stems neste modelo, para de procurar
                if stems_encontrados >= 4:
                    break

        except Exception:  # pragma: no cover
            _logger.exception("Falha ao detectar stems em disco para %s", caminho_origem)

        return stems

    def remove_track(self, track_id: int, delete_files: bool = False) -> None:
        self._db.remove_track(track_id, delete_files=delete_files)
        self._bus.publish("library.changed")

    # ------------------------------------------------------------------
    # Player
    # ------------------------------------------------------------------
    @property
    def player(self) -> AudioPlayer:
        return self._player

    def load_stems_for_track(self, track_id: int) -> bool:
        """Carrega os stems de uma faixa no player de áudio.

        Retorna True se os stems foram carregados, False caso contrário.
        Quando stems são carregados, o player toca cada stem em um
        pipeline GStreamer separado com controle independente de volume.
        """
        stems = self.get_stems(track_id)
        if not stems:
            return False
        caminhos = {}
        for s in stems:
            kind = s.get("kind", "")
            path = s.get("path", "")
            if kind and path:
                caminhos[kind] = path
        if not caminhos:
            return False
        self._player.load_stems(caminhos)
        return True

    def load_stems_for_track_by_path(self, caminho: str) -> bool:
        """Carrega os stems de uma faixa pelo caminho do arquivo.

        Retorna True se os stems foram carregados, False caso contrário.
        """
        stems = self.get_stems_por_caminho(caminho)
        if not stems:
            return False
        caminhos = {}
        for s in stems:
            kind = s.get("kind", "")
            path = s.get("path", "")
            if kind and path:
                caminhos[kind] = path
        if not caminhos:
            return False
        self._player.load_stems(caminhos)
        return True

    def _ao_player_estado(self, estado: str) -> None:
        """Recebe mudança de estado do player e publica no bus."""
        self._bus.publish("player.state", estado=estado)

    def _ao_player_terminou(self) -> None:
        """Recebe fim de faixa e avança a fila."""
        self._bus.publish("player.eos")

    def _ao_player_erro(self, mensagem: str) -> None:
        """Recebe erro do player e publica no bus."""
        self._bus.publish("player.error", mensagem=mensagem)

    def _ao_player_metadados(self, metadados: dict[str, str]) -> None:
        """Recebe metadados da faixa e publica no bus."""
        self._bus.publish("player.metadata", metadados=metadados)

    def _ao_player_posicao(self, posicao: float, duracao: float) -> None:
        """Recebe atualização de posição e publica no bus."""
        self._bus.publish("player.position", position=posicao, duration=duracao)

    # ------------------------------------------------------------------
    # Diagnostico
    # ------------------------------------------------------------------
    def diagnostics(self):
        return {
            "downloader": self.downloader.is_available(),
            "converter": self.converter.is_available(),
            "analysis": self.analysis.is_available(),
            "separation": self.separation.is_available(),
        }

    def install_component(self, name: str):
        return self._task_manager.submit("install", {"component": name})

    def auto_install_components(self):
        """Submete a instalacao automatica da primeira execucao (uma vez)."""
        if self._auto_setup_submetido:
            return None
        instalador = ComponentInstaller(self.caminhos)
        if not instalador.setup_pendente():
            return None
        self._auto_setup_submetido = True
        return self._task_manager.submit("install", {"component": "auto"})

    def component_status(self) -> list:
        """Retorna o status detalhado de todos os componentes opcionais."""
        instalador = ComponentInstaller(self.caminhos)
        return instalador.all_status()

    def remove_component(self, name: str) -> None:
        """Remove um componente opcional (encapsula o instalador de infrastructure)."""
        instalador = ComponentInstaller(self.caminhos)
        instalador.uninstall_component(name)
        self._bus.publish("dependency.changed", component=name)


def safe_nome(titulo: str, artista: str | None) -> str:
    """Monta um nome de arquivo seguro a partir de titulo e artista."""
    if artista:
        base = f"{artista} - {titulo}"
    else:
        base = titulo
    return safe_filename(base)
