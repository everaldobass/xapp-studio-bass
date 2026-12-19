"""Camada sobre Gio.Settings (doc 12 - Configuracoes GSettings)."""

from __future__ import annotations

from gi.repository import Gio

SCHEMA_ID = "com.github.everaldobass.xapp_studio_bass"


class AppSettings:
    def __init__(self) -> None:
        try:
            self._gs = Gio.Settings.new(SCHEMA_ID)
        except Exception:
            # Em desenvolvimento, schema pode nao estar compilado; usa valores padrao
            self._gs = None

    def get(self, key: str):
        if self._gs is None:
            return None
        return self._gs.get_value(key).unpack()

    def set(self, key: str, value) -> None:
        if self._gs is None:
            return
        self._gs.set_value(key, value)

    def bind(self, key: str, widget, prop: str, flags=Gio.SettingsBindFlags.DEFAULT) -> None:
        if self._gs is None:
            return
        self._gs.bind(key, widget, prop, flags)

    def connect_changed(self, key: str, cb) -> None:
        if self._gs is None:
            return
        self._gs.connect(f"changed::{key}", cb)

    def reset(self, key: str) -> None:
        if self._gs is None:
            return
        self._gs.reset(key)
