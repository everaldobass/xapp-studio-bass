"""Utilitarios de thread (doc 05 - Aplicacao).

run_in_thread: inicia thread daemon.
on_main_loop: envolve callback com GLib.idle_add.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

try:
    from gi.repository import GLib
except Exception:  # pragma: no cover
    GLib = None  # type: ignore


def run_in_thread(func: Callable) -> threading.Thread:
    """Inicia func em uma thread daemon e retorna a thread."""
    t = threading.Thread(target=func, daemon=True)
    t.start()
    return t


def on_main_loop(func: Callable) -> Callable:
    """Envolve func para execucao na main loop do GTK via GLib.idle_add."""

    def wrapper(*args, **kwargs):
        if GLib is not None:
            return GLib.idle_add(func, *args, **kwargs)
        return func(*args, **kwargs)

    return wrapper
