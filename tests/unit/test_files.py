"""Testes de utilitarios de arquivos (doc 05 - Infraestrutura)."""

from __future__ import annotations

import os
from pathlib import Path

from xapp_studio_bass.infrastructure.files import safe_filename, unique_path, atomic_write, ensure_free_space
from xapp_studio_bass.domain.errors import StorageError


def test_safe_filename_remove_perigosos():
    assert "../" not in safe_filename("../../etc/passwd")
    assert "\n" not in safe_filename("a\nb")
    assert safe_filename("") != ""
    assert ":" not in safe_filename("a:b")


def test_safe_filename_limita_tamanho():
    longo = "a" * 500
    resultado = safe_filename(longo)
    assert len(resultado.encode("utf-8")) <= 150


def test_unique_path_nao_colide(tmp_path):
    alvo = tmp_path / "arquivo.txt"
    alvo.write_text("x")
    novo = unique_path(alvo)
    assert novo != alvo
    assert not novo.exists()
    # Cria o caminho retornado e verifica que o proximo e diferente
    novo.write_text("y")
    novo2 = unique_path(alvo)
    assert novo2 != alvo
    assert novo2 != novo
    assert not novo2.exists()


def test_atomic_write(tmp_path):
    alvo = tmp_path / "arquivo.txt"
    atomic_write(alvo, b"conteudo teste")
    assert alvo.read_bytes() == b"conteudo teste"
    # Nao deve deixar arquivos .tmp
    tmp = list(tmp_path.glob(".tmp_*"))
    assert tmp == []


def test_ensure_free_space_suficiente(tmp_path):
    # Deve passar sem erro (espaco suficiente)
    ensure_free_space(tmp_path, 1024)


def test_ensure_free_space_insuficiente(tmp_path):
    try:
        ensure_free_space(tmp_path, 10**15)  # 1 petabyte
        assert False, "Deveria levantar StorageError"
    except StorageError:
        pass
