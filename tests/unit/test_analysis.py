"""Testes do servico de analise (doc 09 - Analise musical).

Testa o cliente com worker simulado (sem librosa) e o cache.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from xapp_studio_bass.domain.errors import DependencyMissingError
from xapp_studio_bass.domain.models import AnalysisResult, Track
from xapp_studio_bass.services.analysis import ANALYZER_VERSION, AnalysisService


def test_is_available_sem_venv(tmp_path):
    """Sem venv, nao esta disponível."""
    from xapp_studio_bass.paths import Paths

    caminhos = Paths(data_home=tmp_path / "data")
    servico = AnalysisService(paths=caminhos)
    assert servico.is_available() is False


def test_cache_acerto_e_invalidacao(tmp_path):
    """Cache: acerto, invalidação por versao."""
    from xapp_studio_bass.paths import Paths

    caminhos = Paths(data_home=tmp_path / "data")
    cache_path = caminhos.CACHE_DIR / "analysis" / "analises.json"
    servico = AnalysisService(paths=caminhos, cache_path=cache_path)

    # Guarda no cache manualmente
    servico._cache["chave1"] = {
        "bpm": 120.0,
        "bpm_confidence": 0.9,
        "key": "Am",
        "mode": "minor",
        "analyzer_version": ANALYZER_VERSION,
    }
    servico._salvar_cache()

    # Acerto no cache
    resultado = servico._get_cache("chave1")
    assert resultado is not None
    assert resultado.bpm == 120.0
    assert resultado.key == "Am"

    # Versao diferente -> invalida
    servico._cache["chave2"] = {
        "bpm": 100.0,
        "bpm_confidence": 0.8,
        "key": "C",
        "mode": "major",
        "analyzer_version": "999",
    }
    resultado2 = servico._get_cache("chave2")
    assert resultado2 is None

    # Chave inexistente
    assert servico._get_cache("inexistente") is None


def test_chave_cache_deterministica():
    """A mesma entrada gera a mesma chave."""
    from xapp_studio_bass.paths import Paths

    caminhos = Paths(data_home=Path("/tmp"))
    servico = AnalysisService(paths=caminhos)

    chave1 = servico._chave_cache("/home/user/musica.mp3")
    chave2 = servico._chave_cache("/home/user/musica.mp3")
    assert chave1 == chave2
    assert len(chave1) == 40  # SHA1 hex

    # Entradas diferentes geram chaves diferentes
    chave3 = servico._chave_cache("/home/user/outra.mp3")
    assert chave1 != chave3


def test_analise_sem_librosa_levanta_erro(tmp_path, monkeypatch):
    """Sem librosa no venv, levanta DependencyMissingError."""
    from xapp_studio_bass.paths import Paths

    caminhos = Paths(data_home=tmp_path / "data")
    # Nao cria venv, entao nao tem librosa
    servico = AnalysisService(paths=caminhos)

    track = Track(id=1, path="/tmp/qualquer.mp3", title="Musica")

    token = MagicMock()
    token.cancelled = False

    progress_chamadas = []

    def progress(pct, msg):
        progress_chamadas.append((pct, msg))

    try:
        servico.analyze(track, token, progress)
        assert False, "Deveria levantar DependencyMissingError"
    except DependencyMissingError as e:
        assert e.component == "librosa"


def test_analysis_result_campos():
    """AnalysisResult tem os campos esperados."""
    r = AnalysisResult(
        track_id=1,
        bpm=124.0,
        bpm_confidence=0.82,
        key="Am",
        mode="minor",
        analyzer_version="1",
    )
    assert r.track_id == 1
    assert r.bpm == 124.0
    assert r.bpm_confidence == 0.82
    assert r.key == "Am"
    assert r.mode == "minor"
    assert r.analyzer_version == "1"
