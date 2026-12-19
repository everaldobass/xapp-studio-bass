"""Testes do servico de separacao (doc 10 - Separacao de stems)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from xapp_studio_bass.domain.errors import DependencyMissingError, DeviceError
from xapp_studio_bass.domain.models import Track
from xapp_studio_bass.services.separation import STEMS, SeparationService


def test_is_available_sem_venv(tmp_path):
    """Sem venv, nao esta disponível."""
    from xapp_studio_bass.paths import Paths

    caminhos = Paths(data_home=tmp_path / "data")
    servico = SeparationService(paths=caminhos)
    assert servico.is_available() is False


def test_detect_devices_sem_venv(tmp_path):
    """Sem venv, so CPU disponível."""
    from xapp_studio_bass.paths import Paths

    caminhos = Paths(data_home=tmp_path / "data")
    servico = SeparationService(paths=caminhos)
    dispositivos = servico.detect_devices()
    assert len(dispositivos) >= 1
    assert dispositivos[0]["id"] == "cpu"
    assert dispositivos[0]["disponivel"] is True


def test_stems_constantes():
    """STEMS tem os 4 tipos esperados."""
    assert STEMS == ["vocals", "drums", "bass", "other"]


def test_separacao_sem_demucs_levanta_erro(tmp_path):
    """Sem demucs no venv, levanta DependencyMissingError."""
    from xapp_studio_bass.paths import Paths

    caminhos = Paths(data_home=tmp_path / "data")
    servico = SeparationService(paths=caminhos)

    track = Track(id=1, path="/tmp/qualquer.wav", title="Musica")

    token = MagicMock()
    token.cancelled = False

    progress_chamadas = []
    def progress(pct, msg):
        progress_chamadas.append((pct, msg))

    try:
        servico.separate(track, "htdemucs", "cpu", token, progress)
        assert False, "Deveria levantar DependencyMissingError"
    except DependencyMissingError as e:
        assert e.component == "demucs"


def test_dispositivo_gpu_sem_cuda_levanta_erro(tmp_path, monkeypatch):
    """GPU solicitada mas nao disponível levanta DeviceError."""
    from xapp_studio_bass.paths import Paths

    caminhos = Paths(data_home=tmp_path / "data")
    servico = SeparationService(paths=caminhos)

    # Mock is_available para retornar True (demucs instalado)
    servico.is_available = lambda: True
    # Mock detect_devices para retornar sem CUDA
    servico.detect_devices = lambda: [{"id": "cpu", "nome": "CPU", "disponivel": True}]

    track = Track(id=1, path="/tmp/qualquer.wav", title="Musica")

    token = MagicMock()
    token.cancelled = False

    progress_chamadas = []
    def progress(pct, msg):
        progress_chamadas.append((pct, msg))

    try:
        servico.separate(track, "htdemucs", "gpu", token, progress)
        assert False, "Deveria levantar DeviceError"
    except DeviceError:
        pass


def test_duracao_arquivo_inexistente(tmp_path):
    """_duracao de arquivo inexistente retorna 0.0."""
    from xapp_studio_bass.paths import Paths

    caminhos = Paths(data_home=tmp_path / "data")
    servico = SeparationService(paths=caminhos)
    assert servico._duracao("/tmp/arquivo_inexistente.wav") == 0.0
