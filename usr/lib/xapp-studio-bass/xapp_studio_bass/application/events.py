"""Barramento de eventos thread-safe (doc 05 - Aplicacao).

Entrega na main loop do GTK via GLib.idle_add.
Tópicos: task.created, task.progress, task.finished, library.changed,
player.state, player.position, player.eos, settings.changed, dependency.changed.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

try:
    from gi.repository import GLib
except Exception:  # pragma: no cover - sem GTK em testes de unidade
    GLib = None  # type: ignore


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[tuple[int, Callable]]] = {}
        self._lock = threading.Lock()
        self._next_token = 0

    def subscribe(self, topic: str, callback: Callable) -> int:
        with self._lock:
            self._next_token += 1
            token = self._next_token
            self._subscribers.setdefault(topic, []).append((token, callback))
        return token

    def unsubscribe(self, token: int) -> None:
        with self._lock:
            for topic, subs in self._subscribers.items():
                self._subscribers[topic] = [(t, c) for t, c in subs if t != token]

    def publish(self, topic: str, **payload) -> None:
        """Pode ser chamada de qualquer thread; despacho ocorre na main loop.

        Se nao houver aplicacao GTK ativa (por exemplo em testes de
        unidade), o despacho e feito diretamente para nao perder eventos.
        """
        with self._lock:
            subscribers = list(self._subscribers.get(topic, []))

        if GLib is not None:
            try:
                import gi

                gi.require_version("Gtk", "3.0")
                from gi.repository import Gtk

                app = Gtk.Application.get_default()
                if app is not None:
                    GLib.idle_add(self._dispatch, topic, payload, subscribers)
                    return
            except Exception:
                pass
            # Sem aplicacao GTK ativa: despacha diretamente
            self._dispatch(topic, payload, subscribers)
        else:
            self._dispatch(topic, payload, subscribers)

    def _dispatch(self, topic: str, payload: dict, subscribers: list[tuple[int, Callable]]) -> None:
        for _token, callback in subscribers:
            try:
                callback(**payload)
            except Exception:  # pragma: no cover - nao deve quebrar o barramento
                import logging

                logging.getLogger("xapp_studio_bass").exception(
                    "Erro no callback do evento %s", topic
                )
