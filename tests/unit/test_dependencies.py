"""Testes de regressao do instalador e dos caminhos dos workers."""

from __future__ import annotations

from pathlib import Path

from xapp_studio_bass.infrastructure.dependencies import COMPONENTS, ComponentInstaller
from xapp_studio_bass.paths import Paths
from xapp_studio_bass.workers.analysis_worker import _ajustar_oitava
from xapp_studio_bass.workers.separation_worker import _normalizar_device


def test_componentes_usam_nomes_reais_dos_pacotes():
    """O status deve consultar yt-dlp/librosa/torch/demucs, nao nomes da UI."""
    assert COMPONENTS["ytdlp"] == ("yt-dlp",)
    assert "librosa" in COMPONENTS["analysis"]
    assert "torch" in COMPONENTS["separation"]
    assert "demucs" in COMPONENTS["separation"]


def test_pythonpath_aponta_para_o_pacote(tmp_path: Path):
    """Workers do venv precisam importar xapp_studio_bass."""
    paths = Paths(data_home=tmp_path / "data", config_dir=tmp_path / "config")
    modulo = Path(paths.pythonpath())
    assert modulo.is_dir()
    assert (modulo / "xapp_studio_bass" / "paths.py").is_file()


def test_setup_marcador_evita_reinstalacao(tmp_path: Path):
    paths = Paths(data_home=tmp_path / "data", config_dir=tmp_path / "config")
    instalador = ComponentInstaller(paths)
    assert instalador.setup_pendente() is True
    instalador.marcar_setup_concluido()
    assert instalador.setup_pendente() is False


def test_dispositivo_auto_e_gpu_sao_normalizados():
    """A UI envia auto/gpu; o Demucs so aceita cpu/cuda."""
    assert _normalizar_device("cpu") == "cpu"
    assert _normalizar_device("auto") == "cpu"  # sem CUDA disponivel
    assert _normalizar_device("gpu") == "cpu"  # sem CUDA disponivel


def test_ajuste_oitava_nao_entra_em_loop_com_bpm_zero():
    """Audio sem batidas nao pode travar o worker para sempre."""
    assert _ajustar_oitava(0.0) == 0.0
    assert _ajustar_oitava(float("nan")) == 0.0
    assert _ajustar_oitava(45.0) == 90.0
