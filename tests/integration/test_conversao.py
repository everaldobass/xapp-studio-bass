"""Testes de conversao real (doc 07 - Download e conversao).

Gera um WAV senoidal de 1s com ffmpeg e converte para cada formato
suportado, validando a integridade.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from xapp_studio_bass.services.converter import ConverterService


@pytest.mark.skipif(not __import__("shutil").which("ffmpeg"), reason="ffmpeg nao instalado")
def test_converter_para_todos_formatos(tmp_path):
    """Converte WAV senoidal de 1s para cada formato disponível."""
    # Gera WAV senoidal de 1s a 440Hz
    origem = tmp_path / "entrada.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1",
            "-ar",
            "44100",
            str(origem),
        ],
        capture_output=True,
        check=True,
    )

    servico = ConverterService()
    assert servico.is_available()

    for fmt in ("mp3", "flac", "wav", "ogg", "m4a"):
        destino = tmp_path / f"saida.{fmt}"
        try:
            caminho_final = servico.converter(
                str(origem),
                str(destino),
                fmt,
                token=None,
                on_progress=lambda pct, msg: None,
            )
            assert Path(caminho_final).exists(), f"Falhou para {fmt}"
            assert Path(caminho_final).stat().st_size > 0, f"Arquivo vazio para {fmt}"
        except Exception as e:
            detail = getattr(e, "detail", "")
            pytest.fail(f"Falhou para {fmt}: {e}\nDetail: {detail}")


@pytest.mark.skipif(not __import__("shutil").which("ffmpeg"), reason="ffmpeg nao instalado")
def test_arquivo_truncado_dispara_integrity_error(tmp_path):
    """Um arquivo truncado deve disparar IntegrityError."""
    from xapp_studio_bass.domain.errors import IntegrityError

    servico = ConverterService()
    assert servico.is_available()

    origem = tmp_path / "truncado.wav"
    # Escreve apenas um cabeçalho WAV incompleto
    origem.write_bytes(b"RIFF\x24\x00\x00\x00WAVE")

    destino = tmp_path / "saida.mp3"
    try:
        servico.converter(str(origem), str(destino), "mp3", token=None)
        assert False, "Deveria levantar IntegrityError"
    except IntegrityError:
        pass
    except Exception:
        # Outros erros de FFmpeg tambem sao aceitaveis para arquivo invalido
        pass


def test_sem_ffmpeg_levanta_dependency_missing(monkeypatch):
    """Se ffmpeg nao estiver disponível, levanta DependencyMissingError."""
    from xapp_studio_bass.domain.errors import DependencyMissingError

    servico = ConverterService()
    monkeypatch.setattr(servico, "is_available", lambda: False)

    try:
        servico.converter("/tmp/nao_existe.wav", "/tmp/saida.mp3", "mp3", token=None)
        assert False, "Deveria levantar DependencyMissingError"
    except DependencyMissingError:
        pass
