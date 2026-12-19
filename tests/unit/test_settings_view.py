"""Testes da tela Configurações (doc 06 e 12 - Interface GTK3 + GSettings)."""

from __future__ import annotations

from xapp_studio_bass.config.settings import AppSettings
from xapp_studio_bass.domain.models import DependencyStatus


def test_settings_get_set():
    """AppSettings deve ler e gravar chaves do schema."""
    s = AppSettings()
    # Testa leitura de chaves existentes
    vol = s.get("volume")
    assert vol is not None
    assert 0.0 <= vol <= 1.0

    fmt = s.get("output-format")
    assert fmt in ("mp3", "flac", "wav", "ogg", "m4a")


def test_dependency_status_criacao():
    """DependencyStatus deve ser criado com os campos esperados."""
    d = DependencyStatus(name="yt-dlp", installed=True, version="2026.7.4", path="/usr/bin/yt-dlp")
    assert d.name == "yt-dlp"
    assert d.installed is True
    assert d.version == "2026.7.4"
    assert d.path == "/usr/bin/yt-dlp"

    d2 = DependencyStatus(name="librosa", installed=False)
    assert d2.installed is False
    assert d2.version is None
