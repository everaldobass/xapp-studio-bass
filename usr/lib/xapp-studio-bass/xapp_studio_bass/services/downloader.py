"""Serviço de download (doc 07 - Download e conversao).

Usa yt-dlp via process.run_streaming. Valida URL, mapeia erros,
reporta progresso por linha e nunca usa shell=True.
"""

from __future__ import annotations

import re
import shutil
from typing import Callable

from ..domain.errors import (
    DependencyMissingError,
    DownloadError,
    DownloadForbiddenError,
    DownloadUnavailableError,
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
        venv_yt = self.paths.VENV_DIR / "bin" / "yt-dlp"
        if venv_yt.exists():
            return True
        return shutil.which("yt-dlp") is not None

    def _executavel(self) -> str | None:
        venv_yt = self.paths.VENV_DIR / "bin" / "yt-dlp"
        if venv_yt.exists():
            return str(venv_yt)
        return shutil.which("yt-dlp")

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
            raise ValidationError("URL contém espaços.", user_message="A URL não pode conter espaços.")

        if not _URL_RE.match(url):
            raise ValidationError("Esquema ou host inválido.", user_message="URL inválida. Use http:// ou https://.")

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

        exe = self._executavel()
        if not exe:
            raise DependencyMissingError(
                component="yt-dlp",
                user_message="O yt-dlp não está instalado.",
                detail="Instale o componente 'yt-dlp' em Configurações → Componentes ou via apt.",
            )

        saida = f"{tmpdir}/%(id)s.%(ext)s"

        cmd = [
            exe,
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

        def on_line(linha: str) -> None:
            if token.cancelled:
                return
            # Progresso
            if linha.startswith("download:"):
                partes = linha[len("download:"):].split("|")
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

        rc = run_streaming(cmd, on_line=on_line, token=token)

        if token.cancelled:
            from ..domain.errors import CancelledError
            raise CancelledError("Download cancelado pelo usuário")

        if rc != 0:
            # Mapeamento de erro baseado na última linha capturada
            raise DownloadError(
                f"yt-dlp retornou código {rc}",
                user_message="Falha ao baixar o áudio.",
                detail=f"Comando: {' '.join(cmd)}",
            )

        # Encontra o arquivo baixado (yt-dlp pode mudar a extensão)
        import os
        arquivos = [f for f in os.listdir(tmpdir) if os.path.isfile(os.path.join(tmpdir, f))]
        if not arquivos:
            raise DownloadError("Nenhum arquivo baixado.", user_message="O download não produziu arquivo de áudio.")

        caminho_arquivo = os.path.join(tmpdir, arquivos[0])

        return {
            "caminho": caminho_arquivo,
            "titulo": metadados.get("title", ""),
            "artista": metadados.get("artist") or metadados.get("uploader", ""),
            "duracao_s": metadados.get("duration"),
            "id_origem": metadados.get("id", ""),
            "source_url": url,
        }
