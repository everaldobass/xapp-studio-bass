"""Serviço de conversão (doc 07 - Download e conversao).

Usa FFmpeg com verificação de integridade obrigatória, presets de
formats.json, escrita atômica e tags via mutagen.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from ..domain.errors import ConversionError, DependencyMissingError, IntegrityError
from ..infrastructure.files import ensure_free_space, unique_path
from ..infrastructure.process import run_streaming
from ..paths import build as build_paths

# Carrega presets de formatos

_FORMATS_PATH = None


def _carregar_formats() -> dict:
    global _FORMATS_PATH
    if _FORMATS_PATH is None:
        caminhos = build_paths()
        _FORMATS_PATH = caminhos.DATA_DIR / "formats.json"
    try:
        with open(_FORMATS_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


FORMATS = _carregar_formats()


class ConverterService:
    """Converte áudio com FFmpeg, verifica integridade e grava tags."""

    def __init__(self, paths=None) -> None:
        self.paths = paths or build_paths()

    # ------------------------------------------------------------------
    # Disponibilidade
    # ------------------------------------------------------------------
    def is_available(self) -> bool:
        return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

    # ------------------------------------------------------------------
    # Duração do arquivo de entrada
    # ------------------------------------------------------------------
    def _duracao(self, caminho: str) -> float:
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

    # ------------------------------------------------------------------
    # Conversão
    # ------------------------------------------------------------------
    def converter(
        self,
        origem: str,
        destino: str,
        fmt: str,
        preset: str | None = None,
        token=None,
        on_progress: Callable[[float, str], None] | None = None,
    ) -> str:
        """Converte origem para destino no formato fmt.

        Retorna o caminho final do arquivo convertido.
        """
        if not self.is_available():
            raise DependencyMissingError(
                component="ffmpeg",
                message="O FFmpeg não está instalado.",
            )

        fmt = fmt.lower()
        if fmt not in FORMATS:
            raise ConversionError(
                f"Formato não suportado: {fmt}",
                user_message=f"Formato '{fmt}' não é suportado.",
            )

        info = FORMATS[fmt]
        codec = info["codec"]
        presets = info["presets"]
        preset_key = preset or info["default"]
        preset_args = presets.get(preset_key, [])
        ext = info["ext"]

        # Determina destino final (com unique_path para evitar sobrescrever)
        destino_path = Path(os.path.expanduser(destino))
        destino_path.parent.mkdir(parents=True, exist_ok=True)
        destino_final = unique_path(destino_path)

        # Arquivo temporário com extensão correta (ffmpeg detecta formato por extensão)
        tmp_saida = str(destino_final) + f".part.{ext}"

        # Verifica espaço (3x tamanho estimado)
        tamanho_origem = os.path.getsize(origem) if os.path.exists(origem) else 0
        ensure_free_space(destino_path.parent, tamanho_origem * 3)

        duracao_entrada = self._duracao(origem)

        cmd = [
            "ffmpeg",
            "-hide_banner",
            "-nostdin",
            "-y",
            "-i",
            origem,
            "-vn",
            "-map_metadata",
            "0",
            "-c:a",
            codec,
            *preset_args,
            "-progress",
            "pipe:1",
            "-loglevel",
            "error",
            tmp_saida,
        ]

        ultimo_tempo_us = [0]
        ffmpeg_erro = []

        def on_line(linha: str) -> None:
            if token and getattr(token, "cancelled", False):
                return
            if linha.startswith("out_time_us="):
                try:
                    tempo_us = int(linha.split("=", 1)[1])
                    ultimo_tempo_us[0] = tempo_us
                    if on_progress and duracao_entrada > 0:
                        pct = min(100.0, (tempo_us / 1e6) / duracao_entrada * 100.0)
                        on_progress(pct, "Convertendo…")
                except (ValueError, IndexError):
                    pass
            elif linha == "progress=end":
                if on_progress:
                    on_progress(100.0, "Finalizando…")

        rc = run_streaming(cmd, on_line=on_line, token=token)

        if token and getattr(token, "cancelled", False):
            from ..domain.errors import CancelledError

            try:
                os.unlink(tmp_saida)
            except OSError:
                pass
            raise CancelledError("Conversão cancelada pelo usuário")

        if rc != 0:
            try:
                os.unlink(tmp_saida)
            except OSError:
                pass
            raise ConversionError(
                f"FFmpeg falhou (código {rc})",
                user_message="Não foi possível converter o arquivo.",
                detail="\n".join(ffmpeg_erro) if ffmpeg_erro else "",
            )

        # --- Verificação de integridade (obrigatória, doc 07) ---
        self._verificar_integridade(origem, tmp_saida)

        # Grava atômico no destino final
        os.replace(tmp_saida, str(destino_final))

        # --- Tags com mutagen (não invalida a conversão se falhar) ---
        try:
            from mutagen.easyid3 import EasyID3

            audio = EasyID3(str(destino_final))
            audio["title"] = [destino_final.stem]
            audio.save()
        except Exception:
            pass  # Aviso apenas, não invalida

        return str(destino_final)

    # ------------------------------------------------------------------
    # Verificação de integridade
    # ------------------------------------------------------------------
    def _verificar_integridade(self, origem: str, saida: str) -> None:
        """Verifica duração e decodificação do arquivo convertido."""
        duracao_entrada = self._duracao(origem)
        duracao_saida = self._duracao(saida)

        if duracao_entrada > 0:
            diferenca = abs(duracao_saida - duracao_entrada)
            tolerancia = max(1.0, duracao_entrada * 0.005)  # ±1s ou ±0.5%
            if diferenca > tolerancia:
                try:
                    os.unlink(saida)
                except OSError:
                    pass
                raise IntegrityError(
                    f"Duração divergente: entrada {duracao_entrada:.1f}s, saída {duracao_saida:.1f}s",
                    user_message="O arquivo convertido está corrompido (duração divergente).",
                    detail=f"Entrada: {duracao_entrada:.1f}s, Saída: {duracao_saida:.1f}s",
                )

        # Decodificação de teste
        try:
            resultado = subprocess.run(
                ["ffmpeg", "-v", "error", "-i", saida, "-f", "null", "-"],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if resultado.returncode != 0 or resultado.stderr.strip():
                try:
                    os.unlink(saida)
                except OSError:
                    pass
                raise IntegrityError(
                    "Falha na decodificação de teste",
                    user_message="O arquivo convertido não pôde ser decodificado.",
                    detail=resultado.stderr or "",
                )
        except IntegrityError:
            raise
        except Exception as e:
            try:
                os.unlink(saida)
            except OSError:
                pass
            raise IntegrityError(
                f"Erro ao verificar integridade: {e}",
                user_message="Não foi possível verificar a integridade do arquivo convertido.",
                detail=str(e),
            ) from e
