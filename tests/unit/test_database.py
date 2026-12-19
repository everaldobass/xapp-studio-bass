"""Testes do banco de dados SQLite (doc 11 - Biblioteca e historico)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from xapp_studio_bass.infrastructure.database import Database, SCHEMA_VERSION


def test_cria_banco_e_schema(tmp_path):
    db = Database(tmp_path / "test.db")
    cur = db._conn.execute("SELECT version FROM schema_version ORDER BY version DESC LIMIT 1")
    assert cur.fetchone()["version"] == SCHEMA_VERSION
    db.close()


def test_tabelas_existem(tmp_path):
    db = Database(tmp_path / "test.db")
    tabelas = {"tracks", "stems", "tasks", "queue_items", "schema_version"}
    cur = db._conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    criadas = {r["name"] for r in cur.fetchall()}
    assert tabelas.issubset(criadas)
    db.close()


def test_add_track_upsert_por_caminho(tmp_path):
    db = Database(tmp_path / "test.db")
    id1 = db.add_track({"path": "/a.mp3", "title": "A", "artist": "Artista", "duration_s": 120.0})
    id2 = db.add_track({"path": "/a.mp3", "title": "A alterada", "artist": "Artista 2"})
    assert id1 == id2  # upsert por caminho
    t = db.get_track(id1)
    assert t["title"] == "A alterada"
    db.close()


def test_list_tracks_busca_especiais(tmp_path):
    db = Database(tmp_path / "test.db")
    db.add_track({"path": "/a.mp3", "title": "100% sucesso", "artist": "X"})
    db.add_track({"path": "/b.mp3", "title": "normal", "artist": "Y"})
    resultados = db.list_tracks(query="100%")
    assert len(resultados) == 1
    assert resultados[0]["title"] == "100% sucesso"
    db.close()


def test_record_e_list_tasks(tmp_path):
    db = Database(tmp_path / "test.db")
    from xapp_studio_bass.domain.models import Task, TaskState

    t = Task(kind="download", state=TaskState.QUEUED, params={"url": "http://x"})
    tid = db.record_task(t)
    tarefas = db.list_tasks(limit=10)
    assert len(tarefas) == 1
    assert tarefas[0]["kind"] == "download"
    db.close()


def test_recuperar_tarefas_interrompidas(tmp_path):
    db = Database(tmp_path / "test.db")
    from xapp_studio_bass.domain.models import Task, TaskState

    db.record_task(Task(kind="download", state=TaskState.RUNNING, params={}))
    db.record_task(Task(kind="convert", state=TaskState.QUEUED, params={}))
    recuperadas = db.recover_interrupted_tasks()
    assert len(recuperadas) == 2
    for tid in recuperadas:
        t = db.get_track(tid) if False else None
        # verificar via list_tasks
        for tarefa in db.list_tasks(limit=10):
            if tarefa["id"] == tid:
                assert tarefa["state"] == TaskState.FAILED
                assert "Interrompida" in tarefa["error"]
    db.close()


def test_banco_versao_mais_nova_recusado(tmp_path):
    db = Database(tmp_path / "test.db")
    # Simula versao mais nova gravada no banco
    db._conn.execute("UPDATE schema_version SET version = 999")
    try:
        Database(tmp_path / "test.db")
        assert False, "Deveria recusar banco mais novo"
    except RuntimeError as e:
        assert "versao mais nova" in str(e).lower()
    db.close()
