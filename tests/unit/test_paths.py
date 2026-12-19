"""Testes de paths.py (doc 04 - Estrutura de pastas)."""

from __future__ import annotations

from pathlib import Path

from xapp_studio_bass.paths import Paths


def test_build_returns_paths():
    p = Paths()
    assert p.DATA_DIR is not None
    assert p.DATA_HOME is not None
    assert p.CACHE_DIR is not None
    assert p.MUSIC_DIR is not None


def test_safe_filename_removes_dangerous_chars():
    from xapp_studio_bass.infrastructure.files import safe_filename
    assert "../" not in safe_filename("../../etc/passwd")
    assert "\n" not in safe_filename("a\nb")
    assert safe_filename("") != ""


def test_unique_path_nao_colide(tmp_path):
    from xapp_studio_bass.infrastructure.files import unique_path
    alvo = tmp_path / "arquivo.txt"
    alvo.write_text("x")
    novo = unique_path(alvo)
    assert novo != alvo
    assert not novo.exists()
