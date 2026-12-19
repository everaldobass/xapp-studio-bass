"""Testes do player de áudio (doc 08 - Player e mixer).

Testa o AudioPlayer com GStreamer playbin. Pulado se ffmpeg/GStreamer
não estiver disponível ou sem display.
"""

from __future__ import annotations

import os
import shutil

import pytest

pytestmark = pytest.mark.skipif(
    not shutil.which("gst-inspect-1.0") or not shutil.which("ffmpeg"),
    reason="GStreamer ou ffmpeg não disponível",
)


def test_player_criacao():
    """AudioPlayer deve ser criado sem falhar."""
    from xapp_studio_bass.services.audio_player import AudioPlayer

    player = AudioPlayer()
    assert player is not None
    assert player.estado == "stopped"
    assert not player.carregado
    assert not player.tocando
    player.liberar()


def test_player_volume_mudo():
    """Volume e mudo devem funcionar."""
    from xapp_studio_bass.services.audio_player import AudioPlayer

    player = AudioPlayer()
    player.set_volume(0.5)
    assert player.get_volume() == 0.5
    player.set_mute(True)
    assert player.get_mute() is True
    player.set_mute(False)
    assert player.get_mute() is False
    player.liberar()


def test_player_volume_limites():
    """Volume deve ser limitado a 0.0-1.0."""
    from xapp_studio_bass.services.audio_player import AudioPlayer

    player = AudioPlayer()
    player.set_volume(-1.0)
    assert player.get_volume() == 0.0
    player.set_volume(2.0)
    assert player.get_volume() == 1.0
    player.liberar()


def test_player_sem_arquivo_levanta_erro():
    """Carregar arquivo inexistente deve levantar PlaybackError."""
    from xapp_studio_bass.domain.errors import PlaybackError
    from xapp_studio_bass.services.audio_player import AudioPlayer

    player = AudioPlayer()
    try:
        player.load("/tmp/arquivo_que_nao_existe.mp3")
        assert False, "Deveria levantar PlaybackError"
    except PlaybackError:
        pass
    player.liberar()


def test_player_posicao_duracao_sem_carregar():
    """Posição e duração devem ser 0 quando nada está carregado."""
    from xapp_studio_bass.services.audio_player import AudioPlayer

    player = AudioPlayer()
    assert player.get_position() == 0.0
    assert player.get_duration() == 0.0
    player.liberar()
