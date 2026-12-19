"""Serviço de download (doc 07 - Download e conversao).

Usa yt-dlp via process.run_streaming. Valida URL, mapeia erros,
reporta progresso por linha e nunca usa shell=True.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from collections.abc import Callable

from ..domain.errors import (
    DependencyMissingError,
    DownloadError,
    ValidationError,
)
from ..infrastructure.process import run_streaming
from ..paths import build as build_paths

# Regex para validar URL (esquema http/https, host nao vazio, sem espacos)
_URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECODE if False else re.IGNORECASE)

_HOSTS_PRIVADOS = (
    "localhost",
    "127.",
    "10.",
    "172.16.",
    "172.17.",
    "172.18.",
    "172.19.",
    "172.20.",
    "172.21.",
    "172.22.",
    "172.23.",
    "172.24.",
    "172.25.",
    "172.26.",
    "172.27.",
    "172.28.",
    "172.29.",
    "172.30.",
    "172.31.",
    "192.168.",
    "::1",
    "fe80:",
)


class DownloaderService:
    """Baixa o melhor áudio disponível de uma URL via yt-dlp."""

    def __init__(self, paths=None) -> None:
        self.paths = paths or build_paths()

    # ------------------------------------------------------------------
    # Disponibilidade
    # ------------------------------------------------------------------
    def is_available(self) -> bool:
        """Verifica se yt-dlp existe (venv ou apt)."""
        return self._cmd() is not None

    def _cmd(self) -> list[str] | None:
        """Monta o comando yt-dlp: usa python -m yt_dlp do venv quando disponível,
        senão cai para o executavel do sistema (apt)."""
        venv_python = self.paths.venv_python()
        if venv_python.exists():
            try:
                resultado = subprocess.run(
                    [str(venv_python), "-c", "import yt_dlp"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                if resultado.returncode == 0:
                    return [str(venv_python), "-m", "yt_dlp"]
            except Exception:
                pass
        exe = shutil.which("yt-dlp")
        if exe:
            return [exe]
        return None

    def _env(self) -> dict[str, str] | None:
        """Ambiente com PYTHONPATH do venv para que python -m yt_dlp
        use os pacotes instalados no venv (nao os do sistema)."""
        venv_python = self.paths.venv_python()
        if not venv_python.exists():
            return None
        # Descobre o site-packages do venv (ex: venv/lib/python3.14/site-packages)
        try:
            resultado = subprocess.run(
                [str(venv_python), "-c", "import site; print(site.getsitepackages()[0])"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            site_packages = resultado.stdout.strip() if resultado.returncode == 0 else None
        except Exception:
            site_packages = None
        if not site_packages:
            return None
        env = os.environ.copy()
        env["PYTHONPATH"] = site_packages + os.pathsep + env.get("PYTHONPATH", "")
        return env

    # ------------------------------------------------------------------
    # Validacao de URL
    # ------------------------------------------------------------------
    @staticmethod
    def validar_url(url: str) -> None:
        """Valida a URL; levanta ValidationError se invalida."""
        if not url or not url.strip():
            raise ValidationError("URL não informada.", user_message="Informe uma URL válida.")

        url = url.strip()

        if " " in url or "\t" in url or "\n" in url:
            raise ValidationError(
                "URL contém espaços.", user_message="A URL não pode conter espaços."
            )

        if not _URL_RE.match(url):
            raise ValidationError(
                "Esquema ou host inválido.", user_message="URL inválida. Use http:// ou https://."
            )

        # Rejeitar hosts privados/link-local (evita proxy de rede interna)
        for host in _HOSTS_PRIVADOS:
            if host in url:
                raise ValidationError(
                    "Host privado ou link-local.",
                    user_message="Não é permitido baixar de endereços locais ou privados.",
                )

    # ------------------------------------------------------------------
    # Download
    # ------------------------------------------------------------------
    def download(
        self,
        url: str,
        tmpdir: str,
        token,
        on_progress: Callable[[float, str], None] | None = None,
    ) -> dict:
        """Executa o download yt-dlp e devolve metadados.

        Retorna dict com: caminho_arquivo, titulo, artista, duracao, id_origem.
        """
        self.validar_url(url)

        cmd_base = self._cmd()
        if not cmd_base:
            raise DependencyMissingError(
                component="yt-dlp",
                message="O yt-dlp não está instalado. Instale o componente 'yt-dlp' em Configurações → Componentes ou via apt.",
            )

        saida = f"{tmpdir}/%(id)s.%(ext)s"

        cmd = [
            *cmd_base,
            "--no-playlist",
            "--no-warnings",
            "--newline",
            "--progress-template",
            "download:%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s",
            "-f",
            "bestaudio/best",
            "-x",
            "--print-json",
            "-o",
            saida,
            "--",
            url,
        ]

        metadados: dict = {}
        ultimo_percent = [0.0]
        ultimas_linhas: list[str] = []

        def on_line(linha: str) -> None:
            if token.cancelled:
                return
            if not linha.startswith("download:") and not linha.startswith("{"):
                if linha.strip():
                    ultimas_linhas.append(linha.strip())
                    if len(ultimas_linhas) > 20:
                        ultimas_linhas.pop(0)
            # Progresso
            if linha.startswith("download:"):
                partes = linha[len("download:") :].split("|")
                if partes and partes[0]:
                    try:
                        pct = float(partes[0].replace("%", ""))
                        ultimo_percent[0] = pct
                        if on_progress:
                            on_progress(pct, partes[1] if len(partes) > 1 else "")
                    except ValueError:
                        pass
            # Metadados JSON (uma linha por video)
            elif linha.startswith("{"):
                import json

                try:
                    dados = json.loads(linha)
                    if isinstance(dados, dict):
                        metadados.update(dados)
                except Exception:
                    pass

        rc = run_streaming(cmd, on_line=on_line, token=token, env=self._env())

        if token.cancelled:
            from ..domain.errors import CancelledError

            raise CancelledError("Download cancelado pelo usuário")

        if rc != 0:
            # yt-dlp escreve o motivo da falha no mesmo stream (stderr mesclado).
            detalhe = "\n".join(ultimas_linhas[-8:]) or "Sem mensagem do yt-dlp."
            mensagem = ultimas_linhas[-1] if ultimas_linhas else "Falha ao baixar o áudio."
            raise DownloadError(
                f"yt-dlp retornou código {rc}: {mensagem}",
                user_message=f"Falha ao baixar o áudio: {mensagem[:180]}",
                detail=f"Comando: {' '.join(cmd)}\n{detalhe}",
            )

        # Encontra o arquivo baixado (yt-dlp pode mudar a extensão)
        arquivos = [f for f in os.listdir(tmpdir) if os.path.isfile(os.path.join(tmpdir, f))]
        if not arquivos:
            raise DownloadError(
                "Nenhum arquivo baixado.", user_message="O download não produziu arquivo de áudio."
            )

        caminho_arquivo = os.path.join(tmpdir, arquivos[0])

        return {
            "caminho": caminho_arquivo,
            "titulo": metadados.get("title", ""),
            "artista": metadados.get("artist") or metadados.get("uploader", ""),
            "duracao_s": metadados.get("duration"),
            "id_origem": metadados.get("id", ""),
            "source_url": url,
        }
