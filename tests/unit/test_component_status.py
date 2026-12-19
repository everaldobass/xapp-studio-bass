"""Testes do status de componentes (doc 03 e 10 - Dependências)."""

from __future__ import annotations

from xapp_studio_bass.backend_service import BackendService


def test_component_status_retorna_lista():
    """component_status deve retornar uma lista de DependencyStatus."""
    b = BackendService()
    deps = b.component_status()
    assert isinstance(deps, list)
    nomes = {d.name for d in deps}
    assert "ytdlp" in nomes
    assert "analysis" in nomes
    assert "separation" in nomes

    for d in deps:
        assert hasattr(d, "name")
        assert hasattr(d, "installed")
        assert hasattr(d, "version")
        assert hasattr(d, "path")
        assert hasattr(d, "hint")
