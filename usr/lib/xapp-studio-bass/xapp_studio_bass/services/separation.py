"""Servico de separacao de stems (doc 10).

Cliente que roda Demucs em subprocesso (venv do usuario) e nao importa
demucs/torch no processo da interface. Suporta --probe de hardware.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable
from pathlib import Path

from ..domain.errors import (
    CancelledError,
    DependencyMissingError,
    DeviceError,
    SeparationError,
)
from ..domain.models import Stem, Track
from ..infrastructure.database import Database
from ..infrastructure.files import ensure_free_space, safe_filename
from ..infrastructure.process import run_streaming
from ..paths import build as build_paths

STEMS = ["vocals", "drums", "bass", "other"]
DEFAULT_MODEL = "htdemucs"


class SeparationService:
    """Cliente de separacao de stems via worker em subprocesso."""

    def __init__(self, paths=None, database: Database | None = None) -> None:
        self.paths = paths or build_paths()
        self.paths.ensure_directories()
        self._db = database

    # ------------------------------------------------------------------
    # Disponibilidade
    # ------------------------------------------------------------------
    def is_available(self) -> bool:
        """Verifica se demucs esta instalado no venv."""
        venv_python = self.paths.venv_python()
        if not venv_python.exists():
            return False
        try:
            resultado = subprocess.run(
                [str(venv_python), "-c", "import demucs; print(demucs.__version__)"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return resultado.returncode == 0
        except Exception:
            return False

    def _ambiente_worker(self) -> dict:
        """Ambiente do subprocesso com PYTHONPATH correto (repo ou /usr/lib)."""
        env = os.environ.copy()
        env["PYTHONPATH"] = self.paths.pythonpath() + os.pathsep + env.get("PYTHONPATH", "")
        return env

    def detect_devices(self) -> list[dict]:
        """Retorna dispositivos disponiveis via worker --probe."""
        venv_python = self.paths.venv_python()
        if not venv_python.exists():
            return [{"id": "cpu", "nome": "CPU", "disponivel": True}]

        cmd = [str(venv_python), "-m", "xapp_studio_bass.workers.separation_worker", "--probe"]
        resultado = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30, env=self._ambiente_worker()
        )
        if resultado.returncode != 0:
            return [{"id": "cpu", "nome": "CPU", "disponivel": True}]

        try:
            dado = json.loads(resultado.stdout.strip().splitlines()[-1])
        except Exception:
            return [{"id": "cpu", "nome": "CPU", "disponivel": True}]

        dispositivos = [{"id": "cpu", "nome": "CPU", "disponivel": True}]
        if dado.get("cuda"):
            dispositivos.append(
                {
                    "id": "cuda",
                    "nome": dado.get("device_name", "GPU"),
                    "disponivel": True,
                    "vram_gb": dado.get("vram_gb", 0),
                }
            )
        return dispositivos

    # ------------------------------------------------------------------
    # Separacao
    # ------------------------------------------------------------------
    def separate(
        self,
        track: Track,
        model: str,
        device: str,
        token,
        progress: Callable[[float, str], None],
    ) -> list[Stem]:
        """Separa uma faixa em 4 stems via worker Demucs.

        Valida disponibilidade, espaco em disco, dispositivo e roda o worker.
        """
        if not self.is_available():
            raise DependencyMissingError(
                component="demucs",
                message="O Demucs nao esta instalado.",
            )

        # A UI usa auto/cpu/gpu; o Demucs espera cpu/cuda. Normaliza aqui.
        if device in ("auto", "gpu"):
            dispositivos = self.detect_devices()
            gpu_disponivel = any(d["id"] == "cuda" and d["disponivel"] for d in dispositivos)
            if gpu_disponivel:
                device = "cuda"
            elif device == "gpu":
                raise DeviceError(
                    "GPU nao disponivel para separacao.",
                    user_message="GPU nao encontrada ou nao disponível para separacao.",
                    detail="Use CPU ou instale drivers CUDA.",
                )
            else:
                device = "cpu"
        elif device not in ("cpu", "cuda"):
            device = "cpu"

        # Espaco em disco (8x tamanho estimado do WAV)
        tamanho_estimado = os.path.getsize(track.path) if os.path.exists(track.path) else 0
        stems_dir = self.paths.MUSIC_DIR / "stems"
        ensure_free_space(stems_dir, tamanho_estimado * 8)

        # Diretorio de saida
        faixa_nome = safe_filename(Path(track.path).stem)
        out_dir = stems_dir / faixa_nome / model
        out_dir.mkdir(parents=True, exist_ok=True)

        venv_python = self.paths.venv_python()
        worker_mod = "xapp_studio_bass.workers.separation_worker"

        env = self._ambiente_worker()

        cmd = [
            str(venv_python),
            "-m",
            worker_mod,
            "--input",
            track.path,
            "--model",
            model,
            "--device",
            device,
            "--out",
            str(out_dir),
        ]

        stems_result: list[dict] | None = None

        def on_line(linha: str) -> None:
            nonlocal stems_result
            if token.cancelled:
                return
            try:
                dado = json.loads(linha)
            except Exception:
                return
            if dado.get("type") == "progress":
                progress(dado.get("value", 0), dado.get("message", ""))
            elif dado.get("type") == "result":
                stems_result = dado.get("stems", [])
            elif dado.get("type") == "error":
                raise SeparationError(
                    dado.get("message", "Erro desconhecido no worker"),
                    user_message="Falha na separacao de stems.",
                    detail=dado.get("message", ""),
                )

        rc = run_streaming(cmd, on_line=on_line, token=token, env=env)

        if token.cancelled:
            raise CancelledError("Separacao cancelada pelo usuario")

        if rc != 0 or stems_result is None:
            raise SeparationError(
                "O worker de separacao falhou.",
                user_message="Nao foi possível separar os stems.",
                detail=f"Codigo de saida: {rc}",
            )

        # Valida os 4 stems
        if len(stems_result) < 4:
            raise SeparationError(
                f"Nem todos os stems foram gerados ({len(stems_result)}/4).",
                user_message="Separacao incompleta: nem todos os stems foram gerados.",
                detail=f"Stems gerados: {[s.get('kind') for s in stems_result]}",
            )

        kinds_gerados = {s.get("kind") for s in stems_result}
        faltando = set(STEMS) - kinds_gerados
        if faltando:
            raise SeparationError(
                f"Stems faltando: {', '.join(sorted(faltando))}.",
                user_message=f"Separacao incompleta: faltam {', '.join(sorted(faltando))}.",
            )

        # Valida duracoes similares (doc 10)
        duracoes = []
        for s in stems_result:
            caminho = s.get("path", "")
            if os.path.exists(caminho):
                duracao = self._duracao(caminho)
                duracoes.append(duracao)

        if len(duracoes) >= 2:
            duracao_media = sum(duracoes) / len(duracoes)
            for d in duracoes:
                if abs(d - duracao_media) > 0.02:  # ±20 ms
                    raise SeparationError(
                        "Stems com duracoes divergentes.",
                        user_message="Stems com duracoes inconsistentes.",
                        detail=f"Duracoes: {duracoes}",
                    )

        # Grava no banco
        stems_salvos: list[Stem] = []
        if self._db is not None and track.id:
            stems_para_banco = []
            for s in stems_result:
                stem = Stem(
                    track_id=track.id,
                    kind=s.get("kind", ""),
                    path=s.get("path", ""),
                    model=model,
                )
                stems_para_banco.append(stem)
            self._db.add_stems(
                track.id,
                [
                    {"kind": s.kind, "model": s.model, "path": s.path, "created_at": s.created_at}
                    for s in stems_para_banco
                ],
            )
            stems_salvos = stems_para_banco

        progress(100.0, "Separacao concluída")
        return stems_salvos

    # ------------------------------------------------------------------
    # Utilitarios
    # ------------------------------------------------------------------
    def _duracao(self, caminho: str) -> float:
        """Retorna duracao do arquivo em segundos via ffprobe."""
        import shutil

        if not shutil.which("ffprobe"):
            return 0.0
        try:
            resultado = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=nw=1:nk=1",
                    caminho,
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if resultado.returncode == 0 and resultado.stdout.strip():
                return float(resultado.stdout.strip())
        except Exception:
            pass
        return 0.0
