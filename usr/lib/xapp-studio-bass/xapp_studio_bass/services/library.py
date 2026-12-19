"""Servico de biblioteca (doc 11 - Biblioteca e historico)."""

from __future__ import annotations

import subprocess
from datetime import UTC, datetime
from pathlib import Path

from ..infrastructure.database import Database


class LibraryService:
    def __init__(self, database: Database) -> None:
        self._db = database

    def list_tracks(self, query=None, order=None):
        return self._db.list_tracks(query=query, order=order)

    def add_track(self, meta: dict):
        return self._db.add_track(meta)

    @staticmethod
    def _primeiro_tag(tags, *chaves: str) -> str | None:
        """Lê tags ID3/Vorbis sem depender do formato do arquivo."""
        if not tags:
            return None
        for chave in chaves:
            valor = tags.get(chave)
            if valor is None:
                continue
            texto = getattr(valor, "text", None)
            if isinstance(texto, (list, tuple)) and texto:
                return str(texto[0])
            if isinstance(valor, (list, tuple)) and valor:
                return str(valor[0])
            return str(valor)
        return None

    @staticmethod
    def _duracao_ffprobe(caminho: Path) -> float | None:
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
                    str(caminho),
                ],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if resultado.returncode == 0 and resultado.stdout.strip():
                return float(resultado.stdout.strip())
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        return None

    def import_file(self, caminho: str) -> int:
        """Adiciona um arquivo de áudio local à biblioteca (sem converter)."""
        caminho_path = Path(caminho).expanduser()
        if not caminho_path.is_file():
            raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")

        meta: dict = {
            "path": str(caminho_path),
            "title": caminho_path.stem,
            "artist": None,
            "format": caminho_path.suffix.lstrip(".").lower() or None,
            "created_at": datetime.now(UTC).isoformat(),
        }

        try:
            from mutagen import File as MutagenFile

            audio = MutagenFile(str(caminho_path))
            if audio is not None:
                if audio.info.length:
                    meta["duration_s"] = float(audio.info.length)
                meta["title"] = self._primeiro_tag(audio.tags, "title", "TIT2") or meta["title"]
                meta["artist"] = self._primeiro_tag(audio.tags, "artist", "TPE1")
        except Exception:
            pass

        if not meta.get("duration_s"):
            duracao = self._duracao_ffprobe(caminho_path)
            if duracao is not None:
                meta["duration_s"] = duracao

        return self._db.add_track(meta)
