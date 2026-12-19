"""Diagnostico e instalador de componentes opcionais (doc 03 e 10).

Nivel 2 - venv do usuario em ~/.local/share/xapp-studio-bass/venv/.
Componentes: ytdlp, analysis, separation.
Nunca roda pip como root nem usa --break-system-packages.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Callable

from ..domain.errors import DependencyMissingError, StorageError
from ..domain.models import DependencyStatus
from ..paths import build as build_paths
from .process import run_streaming

COMPONENTS = {
    "ytdlp": ["yt-dlp"],
    "analysis": ["librosa"],
    "separation": ["torch", "torchaudio", "demucs"],
}

PYTORCH_CPU_INDEX = "https://download.pytorch.org/whl/cpu"

# Versoes minimas (doc 03 - requirements-min.json deve conter isso)
REQUIREMENTS_MIN = {
    "yt-dlp": "2026.7.4",
    "librosa": "0.10.0",
    "torch": "2.1",
    "demucs": "4.0.0",
}


class ComponentInstaller:
    def __init__(self, paths=None) -> None:
        self.paths = paths or build_paths()

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------
    def status(self, name: str) -> DependencyStatus:
        if name not in COMPONENTS:
            return DependencyStatus(name=name, hint="Componente desconhecido")

        venv_python = self.paths.venv_python()
        installed = False
        version = None
        path = None

        if venv_python.exists():
            try:
                resultado = subprocess.run(
                    [str(venv_python), "-m", "pip", "show", name],
                    capture_output=True, text=True,
                )
                if resultado.returncode == 0:
                    installed = True
                    for linha in resultado.stdout.splitlines():
                        if linha.startswith("Version:"):
                            version = linha.split(":", 1)[1].strip()
                        elif linha.startswith("Location:"):
                            path = linha.split(":", 1)[1].strip()
            except Exception:
                pass

        hint = self._hint(name)
        return DependencyStatus(name=name, installed=installed, version=version, path=path, hint=hint)

    def all_status(self) -> list[DependencyStatus]:
        return [self.status(n) for n in COMPONENTS]

    # ------------------------------------------------------------------
    # Instalacao
    # ------------------------------------------------------------------
    def install_component(self, name: str, on_line: Callable[[str], None] | None = None, token=None) -> None:
        if name not in COMPONENTS:
            raise DependencyMissingError(component=name, user_message=f"Componente desconhecido: {name}")

        venv_python = self.paths.venv_python()
        self.paths.ensure_directories()

        # Criar venv se nao existir
        if not venv_python.exists():
            if on_line:
                on_line(f"Criando venv em {self.paths.VENV_DIR}...")
            subprocess.run(
                [sys.executable, "-m", "venv", "--system-site-packages", str(self.paths.VENV_DIR)],
                check=True,
            )
            # Atualiza pip dentro do venv
            subprocess.run(
                [str(venv_python), "-m", "pip", "install", "--upgrade", "pip"],
                check=True,
            )

        pacotes = list(COMPONENTS[name])

        if name == "separation":
            # torch via indice CPU oficial, antes do demucs (doc 10)
            cmd_torch = [
                str(venv_python), "-m", "pip", "install",
                "torch", "torchaudio",
                "--index-url", PYTORCH_CPU_INDEX,
            ]
            rc = run_streaming(cmd_torch, on_line=on_line, token=token)
            if token is not None and getattr(token, "cancelled", False):
                raise KeyboardInterrupt("Instalacao cancelada pelo usuario")
            if rc != 0:
                raise DependencyMissingError(
                    component="torch",
                    user_message="Falha ao instalar PyTorch. Verifique a versao do Python do sistema.",
                    detail="pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu",
                )

        cmd = [str(venv_python), "-m", "pip", "install"] + pacotes
        rc = run_streaming(cmd, on_line=on_line, token=token)
        if token is not None and getattr(token, "cancelled", False):
            raise KeyboardInterrupt("Instalacao cancelada pelo usuario")
        if rc != 0:
            raise DependencyMissingError(
                component=name,
                user_message=f"Falha ao instalar {name}.",
                detail=f"pip install {' '.join(pacotes)}",
            )

    def uninstall_component(self, name: str, on_line: Callable[[str], None] | None = None) -> None:
        if name not in COMPONENTS:
            return
        venv_python = self.paths.venv_python()
        if not venv_python.exists():
            return
        cmd = [str(venv_python), "-m", "pip", "uninstall", "-y"] + COMPONENTS[name]
        subprocess.run(cmd, check=False)

    def remove_venv(self) -> None:
        """Remove todo o venv apos confirmacao (chamado pela UI)."""
        import shutil
        venv_dir = self.paths.VENV_DIR
        if venv_dir.exists():
            shutil.rmtree(venv_dir)

    # ------------------------------------------------------------------
    # Ajuda
    # ------------------------------------------------------------------
    def _hint(self, name: str) -> str:
        dicas = {
            "ytdlp": "Instale pelo apt (yt-dlp) ou pelo componente 'yt-dlp' nas Configuracoes.",
            "analysis": "Instale o componente 'Analise musical' (librosa) nas Configuracoes.",
            "separation": "Instale o componente 'Separacao de stems' (torch, demucs) nas Configuracoes.",
        }
        return dicas.get(name, "")

    def verify_system_python(self) -> str:
        """Retorna a versao do Python do sistema (major.minor)."""
        return f"{sys.version_info.major}.{sys.version_info.minor}"
