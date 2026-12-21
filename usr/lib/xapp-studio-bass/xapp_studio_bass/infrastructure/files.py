"""Utilitarios de sistema de arquivos (doc 05 - Infraestrutura).

safe_filename, unique_path, atomic_write, ensure_free_space.
"""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def safe_filename(name: str, max_bytes: int = 150) -> str:
    """Sanitiza um nome de arquivo: remove caracteres invalidos e limita tamanho."""
    # Remove caracteres de controle e separadores de caminho
    name = re.sub(r"[\x00-\x1f\x7f]", "", name)
    name = name.replace("/", "_").replace("\\", "_")
    name = re.sub(r'[:*?"<>|]', "_", name)
    name = name.strip().strip(".")
    if not name:
        name = "arquivo"
    # Limita a max_bytes (UTF-8)
    encoded = name.encode("utf-8", errors="ignore")[:max_bytes]
    name = encoded.decode("utf-8", errors="ignore")
    # Nomes reservados do Windows (evita problemas em unidades compartilhadas)
    base = name.rsplit(".", 1)[0].upper()
    if base in _RESERVED_NAMES:
        name = f"_{name}"
    return name


def unique_path(path: Path) -> Path:
    """Se path existe, acrescenta ' (2)', ' (3)'... antes da extensao."""
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    i = 2
    while True:
        candidato = parent / f"{stem} ({i}){suffix}"
        if not candidato.exists():
            return candidato
        i += 1


def atomic_write(path: Path, data: bytes | str) -> None:
    """Escreve em arquivo temporario no mesmo diretorio e faz os.replace."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def ensure_free_space(path: Path | str, needed_bytes: int) -> None:
    """Verifica se espaco livre suficiente; levanta StorageError se nao."""
    from ..domain.errors import StorageError

    p = Path(path)
    if not p.exists():
        p = p.parent
    p.mkdir(parents=True, exist_ok=True)
    st = os.statvfs(str(p))
    free = st.f_frsize * st.f_bavail
    if free < needed_bytes:
        raise StorageError(
            f"Espaco insuficiente: necessario {needed_bytes} bytes, livre {free} bytes.",
            detail=f"Caminho: {p}, livre={free}, necessario={needed_bytes}",
        )


def duracao_ffprobe(caminho: str | Path, timeout: int = 30) -> float:
    """Retorna a duracao do arquivo em segundos via ffprobe, ou 0.0 se nao puder ler."""
    import shutil
    import subprocess

    if not shutil.which("ffprobe"):
        return 0.0
    try:
        resultado = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=nw=1:nk=1",
                str(caminho),
            ],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if resultado.returncode == 0 and resultado.stdout.strip():
            return float(resultado.stdout.strip())
    except Exception:
        pass
    return 0.0
