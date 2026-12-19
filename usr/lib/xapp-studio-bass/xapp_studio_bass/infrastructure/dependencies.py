"""Diagnostico e instalador de componentes opcionais (doc 03 e 10).

Nivel 2 - venv do usuario em ~/.local/share/xapp-studio-bass/venv/.
Componentes: ytdlp, analysis, separation.
Nunca roda pip como root nem usa --break-system-packages.

A instalacao automatica acontece na PRIMEIRA execucao da GUI, como usuario
normal, atraves de ComponentInstaller.ensure_components(). O marcador
CONFIG_DIR/auto-setup.done evita reinstalar em execucoes seguintes.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from ..domain.errors import DependencyMissingError
from ..domain.models import DependencyStatus
from ..paths import build as build_paths
from .process import run_streaming

# Nome da UI -> pacotes pip reais (nomes diferentes dos internos!).
COMPONENTS: dict[str, tuple[str, ...]] = {
    "ytdlp": ("yt-dlp",),
    "analysis": ("librosa",),
    "separation": ("torch", "demucs"),
}

# modulo Python correspondente a cada pacote, para checar importabilidade
PACKAGE_MODULES = {
    "yt-dlp": "yt_dlp",
    "librosa": "librosa",
    "torch": "torch",
    "demucs": "demucs",
}

PYTORCH_CPU_INDEX = "https://download.pytorch.org/whl/cpu"

# Dependencias de execucao do Demucs 4.x, exceto torch (instalado pelo indice
# CPU oficial). Instalar demucs com --no-deps evita o build CUDA do PyPI.
DEMUCSES_RUNTIME_DEPS = (
    "numpy",
    "einops",
    "huggingface-hub",
    "julius>=0.2.3",
    "lameenc>=1.2",
    "pyyaml",
    "safetensors",
    "sphn>=0.1.12",
    "tqdm",
)

# Versoes minimas (doc 03 - requirements-min.json deve conter isso)
REQUIREMENTS_MIN = {
    # 2026.3.17 (versao do apt no Mint 27) falha com HTTP 403 no YouTube.
    "yt-dlp": "2026.12.12",
    "librosa": "0.10.0",
    "torch": "2.1",
    "demucs": "4.0.0",
}


def _partes_versao(texto: str) -> tuple[int, ...]:
    """Extrai numeros de '2026.12.12' ou '2.16.0+cpu' para comparacao simples."""
    return tuple(int(parte) for parte in re.findall(r"\d+", texto)[:4])


def _versao_suficiente(versao: str | None, minima: str | None) -> bool:
    if not versao or not minima:
        return False
    atual = _partes_versao(versao)
    esperado = _partes_versao(minima)
    return atual[: len(esperado)] >= esperado


def _pacotes_ok(info: dict[str, dict], pacotes: tuple[str, ...]) -> bool:
    """Considera instalado apenas se importavel E na versao minima."""
    return all(
        info.get(p, {}).get("importable")
        and _versao_suficiente(info.get(p, {}).get("version"), REQUIREMENTS_MIN.get(p))
        for p in pacotes
    )


_INSPECTION_SCRIPT = (
    "import importlib.metadata as md, importlib.util as iu, json\n"
    "pares = [('yt-dlp', 'yt_dlp'), ('librosa', 'librosa'), "
    "('torch', 'torch'), ('demucs', 'demucs')]\n"
    "saida = {}\n"
    "for pkg, mod in pares:\n"
    "    try:\n"
    "        versao = md.version(pkg)\n"
    "    except Exception:\n"
    "        versao = None\n"
    "    try:\n"
    "        importable = iu.find_spec(mod) is not None\n"
    "    except Exception:\n"
    "        importable = False\n"
    "    saida[pkg] = {'version': versao, 'importable': importable}\n"
    "print(json.dumps(saida))\n"
)


class ComponentInstaller:
    def __init__(self, paths=None) -> None:
        self.paths = paths or build_paths()

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------
    def _inspecionar(self, python: Path | str) -> dict[str, dict]:
        """Pergunta ao interpretador quais pacotes reais estao disponiveis."""
        if not Path(python).exists():
            return {}
        try:
            resultado = subprocess.run(
                [str(python), "-c", _INSPECTION_SCRIPT],
                capture_output=True,
                text=True,
                timeout=20,
            )
            if resultado.returncode != 0:
                return {}
            return json.loads(resultado.stdout.strip().splitlines()[-1])
        except Exception:
            return {}

    def status(self, name: str) -> DependencyStatus:
        pacotes = COMPONENTS.get(name)
        if not pacotes:
            return DependencyStatus(name=name, hint="Componente desconhecido")

        venv_python = self.paths.venv_python()
        info = self._inspecionar(venv_python)
        caminho = str(self.paths.VENV_DIR) if info else None

        # yt-dlp tambem pode vir do apt. Nesse caso o venv criado com
        # --system-site-packages normalmente ja o enxerga; este fallback
        # cobre venvs antigos criados sem system-site-packages.
        if name == "ytdlp" and not _pacotes_ok(info, pacotes):
            sistema = self._inspecionar(sys.executable)
            if _pacotes_ok(sistema, pacotes):
                info = sistema
                caminho = str(Path(sys.executable).parent.parent)

        instalado = _pacotes_ok(info, pacotes)
        versoes = [info.get(p, {}).get("version") for p in pacotes]
        versao = " / ".join(v for v in versoes if v) or None

        return DependencyStatus(
            name=name,
            installed=instalado,
            version=versao,
            path=caminho if instalado else None,
            hint=self._hint(name),
        )

    def all_status(self) -> list[DependencyStatus]:
        return [self.status(n) for n in COMPONENTS]

    # ------------------------------------------------------------------
    # Instalacao
    # ------------------------------------------------------------------
    def _pip(
        self,
        venv_python: Path,
        args: list[str],
        componente: str,
        mensagem: str,
        on_line: Callable[[str], None] | None,
        token=None,
    ) -> None:
        cmd = [str(venv_python), "-m", "pip", *args]
        rc = run_streaming(cmd, on_line=on_line, token=token)
        if token is not None and getattr(token, "cancelled", False):
            raise KeyboardInterrupt("Instalacao cancelada pelo usuario")
        if rc != 0:
            raise DependencyMissingError(
                component=componente,
                message=f"{mensagem} Comando: pip {' '.join(args)}",
            )

    def _garantir_venv(self, on_line: Callable[[str], None] | None) -> Path:
        venv_python = self.paths.venv_python()
        self.paths.ensure_directories()

        if not venv_python.exists():
            if on_line:
                on_line(f"Criando venv em {self.paths.VENV_DIR}...")
            subprocess.run(
                [sys.executable, "-m", "venv", "--system-site-packages", str(self.paths.VENV_DIR)],
                check=True,
            )
            subprocess.run(
                [str(venv_python), "-m", "pip", "install", "--upgrade", "pip"],
                check=True,
            )
        return venv_python

    def install_component(
        self, name: str, on_line: Callable[[str], None] | None = None, token=None
    ) -> None:
        if name not in COMPONENTS:
            raise DependencyMissingError(component=name, message=f"Componente desconhecido: {name}")

        venv_python = self._garantir_venv(on_line)

        if name == "separation":
            # 1) PyTorch CPU oficial — antes de qualquer coisa que puxe torch.
            if on_line:
                on_line("Instalando PyTorch (build CPU oficial)...")
            self._pip(
                venv_python,
                ["install", "torch", "--index-url", PYTORCH_CPU_INDEX],
                "torch",
                "Falha ao instalar PyTorch CPU. Verifique a versao do Python do sistema.",
                on_line,
                token,
            )

            # 2) Demucs sem dependencias: o PyPI traria torch com CUDA (varios GB).
            if on_line:
                on_line("Instalando Demucs (sem torch CUDA)...")
            self._pip(
                venv_python,
                ["install", "--no-deps", "demucs"],
                "demucs",
                "Falha ao instalar o Demucs.",
                on_line,
                token,
            )

            # 3) Dependencias de execucao do Demucs, sem torch.
            self._pip(
                venv_python,
                ["install", *DEMUCSES_RUNTIME_DEPS],
                "demucs",
                "Falha ao instalar as dependencias do Demucs.",
                on_line,
                token,
            )
            return

        pacotes = list(COMPONENTS[name])
        if on_line:
            on_line(f"Instalando {name}: {' '.join(pacotes)}...")
        self._pip(
            venv_python,
            ["install", *pacotes],
            name,
            f"Falha ao instalar {name}.",
            on_line,
            token,
        )

    def ensure_components(
        self, on_line: Callable[[str], None] | None = None, token=None
    ) -> list[str]:
        """Instala na primeira execucao apenas o que falta. Retorna os nomes instalados."""
        instalados: list[str] = []
        for nome in COMPONENTS:
            if token is not None and getattr(token, "cancelled", False):
                break
            if self.status(nome).installed:
                continue
            self.install_component(nome, on_line=on_line, token=token)
            instalados.append(nome)
            if on_line:
                on_line(f"Componente {nome} instalado.")
        return instalados

    def setup_pendente(self) -> bool:
        return not self.paths.SETUP_MARKER.exists()

    def marcar_setup_concluido(self) -> None:
        self.paths.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        self.paths.SETUP_MARKER.write_text("ok\n", encoding="utf-8")

    def uninstall_component(self, name: str, on_line: Callable[[str], None] | None = None) -> None:
        if name not in COMPONENTS:
            return
        venv_python = self.paths.venv_python()
        if not venv_python.exists():
            return
        cmd = [str(venv_python), "-m", "pip", "uninstall", "-y", *COMPONENTS[name]]
        subprocess.run(cmd, check=False)

    def remove_venv(self) -> None:
        """Remove todo o venv apos confirmacao (chamado pela UI)."""
        import shutil

        venv_dir = self.paths.VENV_DIR
        if venv_dir.exists():
            shutil.rmtree(venv_dir)
        if self.paths.SETUP_MARKER.exists():
            self.paths.SETUP_MARKER.unlink()

    # ------------------------------------------------------------------
    # Ajuda
    # ------------------------------------------------------------------
    def _hint(self, name: str) -> str:
        dicas = {
            "ytdlp": "Instalado automaticamente pelo pacote Debian ou pelo componente yt-dlp.",
            "analysis": "Instalado automaticamente na primeira execucao (librosa).",
            "separation": "Instalado automaticamente na primeira execucao (PyTorch CPU + Demucs).",
        }
        return dicas.get(name, "")

    def verify_system_python(self) -> str:
        """Retorna a versao do Python do sistema (major.minor)."""
        return f"{sys.version_info.major}.{sys.version_info.minor}"
