"""Servico de biblioteca (doc 11 - Biblioteca e historico).

Placeholder Fase 5.
"""

from __future__ import annotations

from ..infrastructure.database import Database


class LibraryService:
    def __init__(self, database: Database) -> None:
        self._db = database

    def list_tracks(self, query=None, order=None):
        return self._db.list_tracks(query=query, order=order)

    def add_track(self, meta: dict):
        return self._db.add_track(meta)
