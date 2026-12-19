"""CancellationToken (doc 05 - Aplicacao)."""

from __future__ import annotations

import threading


class CancellationToken:
    def __init__(self) -> None:
        self._cancelled = False
        self._lock = threading.Lock()
        self._on_cancel_callbacks: list = []

    def cancel(self) -> None:
        with self._lock:
            if self._cancelled:
                return
            self._cancelled = True
            callbacks = list(self._on_cancel_callbacks)
        for cb in callbacks:
            try:
                cb()
            except Exception:  # pragma: no cover
                import logging

                logging.getLogger("xapp_studio_bass").exception("Erro no callback de cancelamento")

    @property
    def cancelled(self) -> bool:
        with self._lock:
            return self._cancelled

    def raise_if_cancelled(self) -> None:
        if self.cancelled:
            from ..domain.errors import CancelledError

            raise CancelledError("Operacao cancelada pelo usuario")

    def on_cancel(self, fn) -> None:
        with self._lock:
            self._on_cancel_callbacks.append(fn)
