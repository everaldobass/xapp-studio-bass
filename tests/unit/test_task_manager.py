"""Testes do gerenciador de tarefas (doc 05 - Aplicacao)."""

from __future__ import annotations

from xapp_studio_bass.application.events import EventBus
from xapp_studio_bass.application.task_manager import TaskManager
from xapp_studio_bass.infrastructure.database import Database


def test_submit_e_list_tasks(tmp_path):
    db = Database(tmp_path / "test.db")
    bus = EventBus()
    tm = TaskManager(db, bus, max_parallel=2)

    tarefa = tm.submit("download", {"url": "http://exemplo.com"})
    assert tarefa.id is not None
    assert tarefa.kind == "download"

    tasks = tm.list_tasks(limit=10)
    assert len(tasks) == 1
    assert tasks[0]["kind"] == "download"
    db.close()


def test_cancel_task(tmp_path):
    db = Database(tmp_path / "test.db")
    bus = EventBus()
    tm = TaskManager(db, bus, max_parallel=2)

    tarefa = tm.submit("download", {"url": "http://x"})
    tm.cancel(tarefa.id)
    assert tm._tokens.get(tarefa.id) is not None
    db.close()


def test_max_parallel_respeitado(tmp_path):
    db = Database(tmp_path / "test.db")
    bus = EventBus()
    tm = TaskManager(db, bus, max_parallel=1)

    tm.submit("download", {"url": "http://a"})
    tm.submit("download", {"url": "http://b"})
    assert len(tm._running) <= 1
    db.close()
