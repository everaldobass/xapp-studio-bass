"""Execucao de subprocessos com cancelamento (doc 05 - Infraestrutura).

run_streaming(cmd: list[str], on_line, token) -> int.
Usa subprocess.Popen com stdout=PIPE, le linha a linha, mata o processo
(SIGTERM e depois SIGKILL apos 3 s) quando o CancellationToken e acionado.
Nunca usa shell=True.
"""

from __future__ import annotations

import subprocess
import threading
from collections.abc import Callable
from pathlib import Path

from ..domain.errors import StudioConvertError


class ProcessError(StudioConvertError):
    """Erro na execucao de um subprocesso."""


def run_streaming(
    cmd: list[str],
    on_line: Callable[[str], None] | None = None,
    token: object | None = None,
    cwd: str | Path | None = None,
    env: dict[str, str] | None = None,
) -> int:
    """Executa cmd (lista de argumentos) e chama on_line para cada linha de stdout.

    Retorna o codigo de saida do processo.
    Se token.cancelled for True, envia SIGTERM e depois SIGKILL apos 3 s.
    """

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        cwd=str(cwd) if cwd else None,
        env=env,
    )

    erro: list[BaseException] = []

    def reader() -> None:
        assert proc.stdout is not None
        try:
            for line in proc.stdout:
                line = line.rstrip("\n")
                if on_line is not None:
                    on_line(line)
                if token is not None and getattr(token, "cancelled", False):
                    break
        except BaseException as exc:  # propagado para a thread principal abaixo
            erro.append(exc)

    thread = threading.Thread(target=reader, daemon=True)
    thread.start()

    # Aguarda o termino da leitura ou cancelamento
    while thread.is_alive():
        thread.join(timeout=0.2)
        if token is not None and getattr(token, "cancelled", False):
            try:
                proc.terminate()
            except Exception:
                pass
            # Aguarda ate 3 s antes de matar
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                except Exception:
                    pass

    thread.join()
    # Garante que o processo foi reaped e o returncode esta disponível
    try:
        proc.wait()
    except Exception:
        pass

    # Excecoes levantadas por on_line vivem na thread do reader. Repassa-as
    # para a thread chamadora para que o servico mostre a mensagem correta.
    if erro and (token is None or not getattr(token, "cancelled", False)):
        raise erro[0]

    return proc.returncode if proc.returncode is not None else -1
