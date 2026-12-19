"""Valores padrao e validacao de preferencias (doc 12)."""

from __future__ import annotations

from .settings import AppSettings


class Preferences:
    def __init__(self) -> None:
        self._settings = AppSettings()

    def get(self, key: str):
        return self._settings.get(key)

    def set(self, key: str, value) -> None:
        self._settings.set(key, value)

    def download_dir(self) -> str:
        valor = self._settings.get("download-dir") or ""
        if not valor:
            from ..paths import build as build_paths

            return str(build_paths().MUSIC_DIR / "downloads")
        return valor

    def library_dir(self) -> str:
        valor = self._settings.get("library-dir") or ""
        if not valor:
            from ..paths import build as build_paths

            return str(build_paths().MUSIC_DIR)
        return valor
