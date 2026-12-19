"""Testes de erros tipados (doc 05 - Dominio)."""

from __future__ import annotations

from xapp_studio_bass.domain.errors import (
    CancelledError,
    DependencyMissingError,
    DeviceError,
    DownloadForbiddenError,
    IntegrityError,
    StudioConvertError,
)


def test_error_user_message():
    e = StudioConvertError("erro interno", user_message="Erro amigavel", detail="detalhe")
    assert e.user_message == "Erro amigavel"
    assert e.detail == "detalhe"


def test_dependency_missing():
    e = DependencyMissingError(component="yt-dlp")
    assert e.component == "yt-dlp"
    assert "yt-dlp" in e.user_message


def test_download_forbidden():
    e = DownloadForbiddenError()
    assert isinstance(e, StudioConvertError)


def test_integrity_error():
    e = IntegrityError("arquivo corrompido")
    assert isinstance(e, StudioConvertError)


def test_device_error():
    e = DeviceError("GPU indisponivel")
    assert isinstance(e, StudioConvertError)


def test_cancelled_error():
    e = CancelledError()
    assert isinstance(e, StudioConvertError)
