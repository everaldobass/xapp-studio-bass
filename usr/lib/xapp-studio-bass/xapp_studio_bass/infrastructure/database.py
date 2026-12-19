"""Banco de dados SQLite (doc 11 - Biblioteca e historico).

Esquema: schema_version, tracks, stems, tasks, queue_items.
Migracoes numeradas, WAL, foreign_keys=ON, consultas parametrizadas.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..domain.models import Task, TaskState

SCHEMA_VERSION = 1

MIGRATIONS = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL);

        CREATE TABLE IF NOT EXISTS tracks (
          id             INTEGER PRIMARY KEY AUTOINCREMENT,
          path           TEXT NOT NULL UNIQUE,
          title          TEXT NOT NULL,
          artist         TEXT,
          duration_s     REAL,
          format         TEXT,
          bitrate_kbps   INTEGER,
          source_url     TEXT,
          bpm            REAL,
          key            TEXT,
          created_at     TEXT NOT NULL,
          last_played_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_tracks_title  ON tracks(title COLLATE NOCASE);
        CREATE INDEX IF NOT EXISTS idx_tracks_artist ON tracks(artist COLLATE NOCASE);

        CREATE TABLE IF NOT EXISTS stems (
          id        INTEGER PRIMARY KEY AUTOINCREMENT,
          track_id  INTEGER NOT NULL REFERENCES tracks(id) ON DELETE CASCADE,
          kind      TEXT NOT NULL CHECK (kind IN ('vocals','drums','bass','other')),
          model     TEXT NOT NULL,
          path      TEXT NOT NULL,
          created_at TEXT NOT NULL,
          UNIQUE (track_id, kind, model)
        );

        CREATE TABLE IF NOT EXISTS tasks (
          id          INTEGER PRIMARY KEY AUTOINCREMENT,
          kind        TEXT NOT NULL CHECK (kind IN ('download','convert','analyze','separate','export','install')),
          state       TEXT NOT NULL CHECK (state IN ('queued','running','succeeded','failed','cancelled')),
          progress    REAL NOT NULL DEFAULT 0,
          message     TEXT,
          params      TEXT NOT NULL,
          error       TEXT,
          error_detail TEXT,
          track_id    INTEGER REFERENCES tracks(id) ON DELETE SET NULL,
          created_at  TEXT NOT NULL,
          started_at  TEXT,
          finished_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_tasks_created ON tasks(created_at DESC);

        CREATE TABLE IF NOT EXISTS queue_items (
          position INTEGER PRIMARY KEY,
          track_id INTEGER NOT NULL REFERENCES tracks(id) ON DELETE CASCADE
        );

        INSERT INTO schema_version (version) VALUES (1);
        """,
    ),
]


class Database:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False, isolation_level=None)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.row_factory = sqlite3.Row
        self._migrate()

    def _migrate(self) -> None:
        # Tabela schema_version pode nao existir em banco criado por versao anterior
        try:
            cur = self._conn.execute(
                "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
            )
            row = cur.fetchone()
            current = row["version"] if row else 0
        except sqlite3.OperationalError:
            current = 0

        if current > SCHEMA_VERSION:
            backup = self.path.with_suffix(f".db.bak-{current}")
            try:
                import shutil

                shutil.copy2(self.path, backup)
            except Exception:
                pass
            raise RuntimeError(
                f"Banco criado por versao mais nova ({current} > {SCHEMA_VERSION}). "
                f"Backup em {backup}"
            )

        for version, sql in MIGRATIONS:
            if version > current:
                self._conn.executescript(sql)
                current = version

    def _ensure_connection(self) -> None:
        """Reabre a conexao se estiver fechada (seguro para threads)."""
        try:
            self._conn.execute("SELECT 1")
        except Exception:
            self._conn = sqlite3.connect(
                str(self.path), check_same_thread=False, isolation_level=None
            )
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._conn.row_factory = sqlite3.Row

    def close(self) -> None:
        try:
            self._conn.close()
        except Exception:
            pass

    # --- tracks -------------------------------------------------------
    def add_track(self, meta: dict[str, Any]) -> int:
        self._ensure_connection()
        cur = self._conn.execute(
            """
            INSERT INTO tracks (path, title, artist, duration_s, format, bitrate_kbps,
                                source_url, bpm, key, created_at, last_played_at)
            VALUES (:path, :title, :artist, :duration_s, :format, :bitrate_kbps,
                    :source_url, :bpm, :key, :created_at, :last_played_at)
            ON CONFLICT(path) DO UPDATE SET
              title=excluded.title, artist=excluded.artist, duration_s=excluded.duration_s,
              format=excluded.format, bitrate_kbps=excluded.bitrate_kbps,
              source_url=excluded.source_url, bpm=excluded.bpm, key=excluded.key
            """,
            {
                "path": meta.get("path", ""),
                "title": meta.get("title", ""),
                "artist": meta.get("artist"),
                "duration_s": meta.get("duration_s"),
                "format": meta.get("format"),
                "bitrate_kbps": meta.get("bitrate_kbps"),
                "source_url": meta.get("source_url"),
                "bpm": meta.get("bpm"),
                "key": meta.get("key"),
                "created_at": meta.get("created_at", datetime.now(UTC).isoformat()),
                "last_played_at": meta.get("last_played_at"),
            },
        )
        return int(cur.lastrowid)

    def get_track(self, track_id: int) -> dict[str, Any] | None:
        self._ensure_connection()
        cur = self._conn.execute("SELECT * FROM tracks WHERE id=?", (track_id,))
        row = cur.fetchone()
        return dict(row) if row else None

    def list_tracks(
        self, query: str | None = None, order: str | None = None, limit: int | None = None
    ) -> list[dict[str, Any]]:
        self._ensure_connection()
        sql = "SELECT * FROM tracks"
        params: list[Any] = []
        if query:
            sql += " WHERE title LIKE ? OR artist LIKE ?"
            like = f"%{query}%"
            params.extend([like, like])
        if order:
            sql += f" ORDER BY {order}"
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        cur = self._conn.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]

    def update_track(self, track_id: int, **fields: Any) -> None:
        self._ensure_connection()
        if not fields:
            return
        cols = ", ".join(f"{k}=?" for k in fields)
        values = [*list(fields.values()), track_id]
        self._conn.execute(f"UPDATE tracks SET {cols} WHERE id=?", values)

    def remove_track(self, track_id: int, delete_files: bool = False) -> None:
        self._ensure_connection()
        # stems e tarefas sao removidos por cascata / SET NULL no schema
        self._conn.execute("DELETE FROM tracks WHERE id=?", (track_id,))

    # --- tasks --------------------------------------------------------
    def record_task(self, task: Task) -> int:
        self._ensure_connection()
        import json

        cur = self._conn.execute(
            """
            INSERT INTO tasks (kind, state, progress, message, params, error,
                               error_detail, track_id, created_at, started_at, finished_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task.kind,
                task.state,
                task.progress,
                task.message,
                json.dumps(task.params, ensure_ascii=False),
                task.error,
                task.error_detail,
                task.track_id,
                task.created_at,
                task.started_at,
                task.finished_at,
            ),
        )
        return int(cur.lastrowid)

    def update_task(self, task_id: int, **fields: Any) -> None:
        self._ensure_connection()
        if not fields:
            return
        import json

        cols = []
        values: list[Any] = []
        for k, v in fields.items():
            if k == "params":
                cols.append("params=?")
                values.append(json.dumps(v, ensure_ascii=False))
            else:
                cols.append(f"{k}=?")
                values.append(v)
        values.append(task_id)
        self._conn.execute(f"UPDATE tasks SET {', '.join(cols)} WHERE id=?", values)

    def list_tasks(self, limit: int = 200) -> list[dict[str, Any]]:
        self._ensure_connection()
        cur = self._conn.execute("SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,))
        return [dict(r) for r in cur.fetchall()]

    def recover_interrupted_tasks(self) -> list[int]:
        """Tarefas running/queued do ciclo anterior viram failed."""
        self._ensure_connection()
        cur = self._conn.execute(
            "SELECT id FROM tasks WHERE state IN (?, ?)",
            (TaskState.RUNNING, TaskState.QUEUED),
        )
        ids = [r["id"] for r in cur.fetchall()]
        now = datetime.now(UTC).isoformat()
        for tid in ids:
            self.update_task(
                tid,
                state=TaskState.FAILED,
                error="Interrompida ao fechar o aplicativo",
                finished_at=now,
            )
        return ids

    # --- stems --------------------------------------------------------
    def add_stems(self, track_id: int, stems: list[dict[str, Any]]) -> None:
        self._ensure_connection()
        for s in stems:
            self._conn.execute(
                """
                INSERT OR IGNORE INTO stems (track_id, kind, model, path, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    track_id,
                    s.get("kind", ""),
                    s.get("model", ""),
                    s.get("path", ""),
                    datetime.now(UTC).isoformat(),
                ),
            )

    def list_stems(self, track_id: int) -> list[dict[str, Any]]:
        self._ensure_connection()
        cur = self._conn.execute("SELECT * FROM stems WHERE track_id=?", (track_id,))
        return [dict(r) for r in cur.fetchall()]
