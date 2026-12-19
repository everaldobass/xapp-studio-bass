"""Testes de execucao de subprocessos com cancelamento (doc 05 - Infraestrutura)."""

from __future__ import annotations

import threading
import time

from xapp_studio_bass.application.cancellation import CancellationToken
from xapp_studio_bass.infrastructure.process import run_streaming


def test_run_streaming_sucesso():
    linhas = []
    rc = run_streaming(["python3", "-c", "print('linha1'); print('linha2')"], on_line=linhas.append)
    assert rc == 0
    assert linhas == ["linha1", "linha2"]


def test_run_streaming_cancelamento():
    """Cancela um processo que demora (sleep) e verifica que e morto."""
    token = CancellationToken()
    linhas = []

    def cancela_apos_curto_tempo():
        time.sleep(0.2)
        token.cancel()

    t = threading.Thread(target=cancela_apos_curto_tempo, daemon=True)
    t.start()

    inicio = time.time()
    rc = run_streaming(
        ["python3", "-c", "import time; time.sleep(10)"], on_line=linhas.append, token=token
    )
    duracao = time.time() - inicio

    # Deve terminar rapidamente (cancelado), nao apos 10s
    assert duracao < 5, "Processo nao foi cancelado: demorou %.1fs" % duracao
