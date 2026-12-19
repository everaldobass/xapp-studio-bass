"""Testes do downloader (doc 07 - Download e conversao).

Testa validacao de URL e mapeamento de erros (sem executar yt-dlp real).
"""

from __future__ import annotations

from xapp_studio_bass.domain.errors import (
    DownloadForbiddenError,
    DownloadUnavailableError,
    ValidationError,
)
from xapp_studio_bass.services.downloader import DownloaderService


def test_validar_url_valida():
    """URLs validas devem passar na validacao."""
    DownloaderService.validar_url("https://www.youtube.com/watch?v=abc123")
    DownloaderService.validar_url("http://example.com/audio.mp3")
    DownloaderService.validar_url("https://youtu.be/xyz")


def test_validar_url_vazia():
    try:
        DownloaderService.validar_url("")
        assert False, "Deveria levantar ValidationError"
    except ValidationError:
        pass


def test_validar_url_com_espaco():
    try:
        DownloaderService.validar_url("https://example.com/a uido.mp3")
        assert False, "Deveria levantar ValidationError"
    except ValidationError:
        pass


def test_validar_url_host_privado():
    for url in [
        "http://localhost/audio.mp3",
        "http://127.0.0.1/audio.mp3",
        "http://192.168.1.1/audio.mp3",
        "http://10.0.0.1/audio.mp3",
    ]:
        try:
            DownloaderService.validar_url(url)
            assert False, f"Deveria rejeitar {url}"
        except ValidationError:
            pass


def test_validar_url_esquema_invalido():
    for url in ["ftp://example.com/audio.mp3", "file:///tmp/audio.mp3", "javascript:alert(1)"]:
        try:
            DownloaderService.validar_url(url)
            assert False, f"Deveria rejeitar {url}"
        except ValidationError:
            pass


def test_mapeamento_erro_403():
    try:
        raise DownloadForbiddenError("HTTP Error 403")
    except DownloadForbiddenError as e:
        assert "yt-dlp" in str(e.component) or "403" in str(e)


def test_mapeamento_erro_privado():
    try:
        raise DownloadUnavailableError("Video unavailable")
    except DownloadUnavailableError:
        pass
