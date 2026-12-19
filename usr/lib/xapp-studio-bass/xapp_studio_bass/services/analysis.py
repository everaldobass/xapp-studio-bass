"""Servico de analise musical (doc 09).

Cliente que roda librosa em subprocesso (venv do usuario) e nao importa
librosa no processo da interface. Usa cache SHA1 do caminho + tamanho + mtime.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Callable

from ..domain.errors import AnalysisError, CancelledError, DependencyMissingError
from ..domain.models import AnalysisResult, Track
from ..infrastructure.database import Database
from ..infrastructure.files import atomic_write
from ..infrastructure.process import run_streaming
from ..paths import build as build_paths

CACHE_DIR_NAME = "analysis"
ANALYZER_VERSION = "1"


class AnalysisService:
    """Cliente de analise BPM/tonalidade via worker em subprocesso."""

    def __init__(self, paths=None, cache_path: Path | None = None,
                 database: Database | None = None) -> None:
        self.paths = paths or build_paths()
        self.paths.ensure_directories()
        self.cache_path = cache_path or (self.paths.CACHE_DIR / CACHE_DIR_NAME / "analises.json")
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self._db = database
        self._cache: dict[str, dict] = {}
        self._carregar_cache()

    # ------------------------------------------------------------------
    # Cache
    # ------------------------------------------------------------------
    def _carregar_cache(self) -> None:
        """Carrega o cache de analises do disco."""
        if self.cache_path.exists():
            try:
                with open(self.cache_path, encoding="utf-8") as f:
                    self._cache = json.load(f)
            except Exception:
                self._cache = {}

    def _salvar_cache(self) -> None:
        """Salva o cache de analises no disco (escrita atomica)."""
        try:
            atomic_write(self.cache_path, json.dumps(self._cache, ensure_ascii=False, indent=2))
        except Exception:
            pass  # Nao falha a aplicacao se nao puder salvar o cache

    def _chave_cache(self, caminho: str) -> str:
        """Gera a chave do cache: SHA1(caminho_absoluto + tamanho + mtime_ns)."""
        p = Path(caminho)
        try:
            stat = p.stat()
            dados = f"{p.resolve()}:{stat.st_size}:{stat.st_mtime_ns}"
        except OSError:
            dados = str(caminho)
        return hashlib.sha1(dados.encode("utf-8")).hexdigest()

    def _get_cache(self, chave: str) -> AnalysisResult | None:
        """Retorna o resultado do cache se existir e a versao bater."""
        entrada = self._cache.get(chave)
        if entrada is None:
            return None
        if entrada.get("analyzer_version") != ANALYZER_VERSION:
            return None
        return AnalysisResult(
            track_id=0,
            bpm=entrada.get("bpm"),
            bpm_confidence=entrada.get("bpm_confidence"),
            key=entrada.get("key"),
            mode=entrada.get("mode"),
            analyzer_version=entrada.get("analyzer_version", "1"),
        )

    def _set_cache(self, chave: str, resultado: AnalysisResult) -> None:
        """Guarda o resultado no cache."""
        self._cache[chave] = {
            "bpm": resultado.bpm,
            "bpm_confidence": resultado.bpm_confidence,
            "key": resultado.key,
            "mode": resultado.mode,
            "analyzer_version": resultado.analyzer_version,
        }
        self._salvar_cache()

    # ------------------------------------------------------------------
    # Disponibilidade
    # ------------------------------------------------------------------
    def is_available(self) -> bool:
        """Verifica se o worker de analise pode ser executado (venv + librosa)."""
        venv_python = self.paths.venv_python()
        if not venv_python.exists():
            return False
        # Verifica se librosa esta instalada no venv
        try:
            resultado = subprocess.run(
                [str(venv_python), "-c", "import librosa; print(librosa.__version__)"],
                capture_output=True, text=True, timeout=10,
            )
            return resultado.returncode == 0
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Analise
    # ------------------------------------------------------------------
    def analyze(self, track: Track, token, progress) -> AnalysisResult:
        """Executa a analise de BPM e tom de uma faixa.

        Se o resultado ja estiver em cache (e a versao do analisador bater),
        devolve diretamente. Caso contrario, roda o worker em subprocesso.
        """
        if not self.is_available():
            raise DependencyMissingError(
                component="librosa",
                message="O componente de analise musical (librosa) nao esta instalado.",
            )

        chave = self._chave_cache(track.path)

        # 1. Verifica cache
        cache = self._get_cache(chave)
        if cache is not None:
            progress(100.0, "Cache")
            # Atualiza o banco com o resultado em cache
            if self._db is not None:
                self._db.update_track(track.id, bpm=cache.bpm, key=cache.key)
            return cache

        # 2. Roda o worker em subprocesso
        venv_python = self.paths.venv_python()
        worker_mod = "xapp_studio_bass.workers.analysis_worker"

        # PYTHONPATH aponta para o diretorio do modulo (desenvolvimento ou instalado)
        pythonpath = str(self.paths.DATA_HOME.parent / "lib" / "xapp-studio-bass")
        if not Path(pythonpath).exists():
            # Desenvolvimento: usa o repositorio
            pythonpath = str(self.paths.DATA_HOME.parents[3] / "usr" / "lib" / "xapp-studio-bass")
        env = os.environ.copy()
        env["PYTHONPATH"] = pythonpath + os.pathsep + env.get("PYTHONPATH", "")

        cmd = [str(venv_python), "-m", worker_mod, track.path]

        resultado_final: dict | None = None

        def on_line(linha: str) -> None:
            nonlocal resultado_final
            if token.cancelled:
                return
            try:
                dado = json.loads(linha)
            except Exception:
                return
            if dado.get("type") == "progress":
                valor = dado.get("value", 0)
                msg = dado.get("message", "")
                progress(valor * 100.0, msg)
            elif dado.get("type") == "result":
                resultado_final = dado
            elif dado.get("type") == "error":
                raise AnalysisError(
                    dado.get("message", "Erro desconhecido no worker"),
                    user_message="Falha na analise musical.",
                    detail=dado.get("message", ""),
                )

        rc = run_streaming(cmd, on_line=on_line, token=token, env=env)

        if token.cancelled:
            from ..domain.errors import CancelledError
            raise CancelledError("Analise cancelada pelo usuario")

        if rc != 0 or resultado_final is None:
            raise AnalysisError(
                "O worker de analise falhou.",
                user_message="Nao foi possível analisar o arquivo.",
                detail=f"Codigo de saida: {rc}",
            )

        # 3. Monta o resultado
        resultado = AnalysisResult(
            track_id=track.id,
            bpm=resultado_final.get("bpm"),
            bpm_confidence=resultado_final.get("bpm_confidence"),
            key=resultado_final.get("key"),
            mode=resultado_final.get("mode"),
            analyzer_version=resultado_final.get("analyzer_version", "1"),
        )

        # 4. Salva no cache e no banco
        self._set_cache(chave, resultado)
        if self._db is not None:
            self._db.update_track(track.id, bpm=resultado.bpm, key=resultado.key)

        progress(100.0, "Concluído")
        return resultado
