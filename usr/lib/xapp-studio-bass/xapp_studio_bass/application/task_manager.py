"""Gerenciador de tarefas (doc 05 - Aplicacao).

Fila FIFO com N workers (max-parallel-tasks, padrao 2).
Separacao pesada conta como 1 worker e no maximo 1 separacao simultanea.
Suporta executores de tarefa registrados externamente (backend_service).
"""

from __future__ import annotations

import json
import sys
import threading
import traceback
from collections.abc import Callable
from datetime import UTC, datetime

from ..domain.errors import CancelledError
from ..domain.models import Task, TaskState
from ..infrastructure.database import Database
from .cancellation import CancellationToken
from .events import EventBus


class ProgressReporter:
    def __init__(self, bus: EventBus, task_id: int) -> None:
        self._bus = bus
        self._task_id = task_id

    def update(self, progress: float, message: str = "") -> None:
        self._bus.publish(
            "task.progress", task_id=self._task_id, progress=progress, message=message
        )


class TaskManager:
    def __init__(self, database: Database, bus: EventBus, max_parallel: int = 2) -> None:
        self._db = database
        self._bus = bus
        self._max_parallel = max_parallel
        self._lock = threading.Lock()
        self._running: dict[int, threading.Thread] = {}
        self._tokens: dict[int, CancellationToken] = {}
        self._separation_running = False
        # Executores registrados: kind -> callable(task, reporter, token) -> None
        self._executores: dict[str, Callable] = {}

    # ------------------------------------------------------------------
    # Registro de executores
    # ------------------------------------------------------------------
    def registrar_executor(self, kind: str, executor: Callable) -> None:
        """Registra um executor para um tipo de tarefa."""
        self._executores[kind] = executor

    # ------------------------------------------------------------------
    # Submissao
    # ------------------------------------------------------------------
    def submit(self, kind: str, params: dict, *, inline: bool = False) -> Task:
        now = datetime.now(UTC).isoformat()
        task = Task(kind=kind, state=TaskState.QUEUED, params=params, created_at=now)
        task_id = self._db.record_task(task)
        object.__setattr__(task, "id", task_id)  # Task e frozen
        self._bus.publish("task.created", task_id=task_id, kind=kind)
        if not inline:
            self._maybe_start_next()
        return task

    # ------------------------------------------------------------------
    # Execucao
    # ------------------------------------------------------------------
    def _maybe_start_next(self) -> None:
        with self._lock:
            if len(self._running) >= self._max_parallel:
                return
            tarefas = self._db.list_tasks(limit=50)
            pendentes = [t for t in tarefas if t["state"] == TaskState.QUEUED]
            if not pendentes:
                return
            if any(t["kind"] == "separate" for t in pendentes) and self._separation_running:
                nao_separacao = [t for t in pendentes if t["kind"] != "separate"]
                if not nao_separacao:
                    return
                proximo = nao_separacao[0]
            else:
                proximo = pendentes[0]

            task_id = proximo["id"]
            params = json.loads(proximo["params"] or "{}")
            self._start_task(task_id, proximo["kind"], params)

    def _start_task(self, task_id: int, kind: str, params: dict) -> None:
        token = CancellationToken()
        self._tokens[task_id] = token
        self._db.update_task(
            task_id, state=TaskState.RUNNING, started_at=datetime.now(UTC).isoformat()
        )
        self._bus.publish("task.progress", task_id=task_id, progress=0.0, message="Iniciando...")

        if kind == "separate":
            self._separation_running = True

        thread = threading.Thread(
            target=self._run_task, args=(task_id, kind, params, token), daemon=True
        )
        # Registra antes de iniciar: _maybe_start_next() usa _running para
        # respeitar max_parallel e nao disparar a mesma tarefa duas vezes.
        self._running[task_id] = thread
        thread.start()

    def _run_task(self, task_id: int, kind: str, params: dict, token: CancellationToken) -> None:
        try:
            token.raise_if_cancelled()
            reporter = ProgressReporter(self._bus, task_id)

            executor = self._executores.get(kind)
            if executor is None:
                # Executor default (placeholder para tarefas nao implementadas)
                import time

                for i in range(1, 11):
                    token.raise_if_cancelled()
                    time.sleep(0.1)
                    reporter.update(i * 10.0, f"Processando {i * 10}%...")
            else:
                executor(task_id, params, reporter, token)

            if token.cancelled:
                self._finalizar(task_id, TaskState.CANCELLED, message="Cancelado pelo usuário")
                return

            self._finalizar(task_id, TaskState.SUCCEEDED, progress=1.0, message="Concluído")
        except CancelledError:
            self._finalizar(task_id, TaskState.CANCELLED, message="Cancelado pelo usuário")
        except Exception as erro:  # pragma: no cover
            self._finalizar(task_id, TaskState.FAILED, error=str(erro), error_detail=str(erro))
        finally:
            with self._lock:
                self._running.pop(task_id, None)
                self._tokens.pop(task_id, None)
                if kind == "separate":
                    self._separation_running = False
            self._maybe_start_next()

    def _finalizar(self, task_id: int, state: str, **kwargs) -> None:
        now = datetime.now(UTC).isoformat()
        fields = {"state": state, "finished_at": now}
        fields.update(kwargs)
        self._db.update_task(task_id, **fields)
        self._bus.publish("task.finished", task_id=task_id, state=state)

    # ------------------------------------------------------------------
    # Controle
    # ------------------------------------------------------------------
    def cancel(self, task_id: int) -> None:
        token = self._tokens.get(task_id)
        if token is not None:
            token.cancel()

    def retry(self, task_id: int) -> Task:
        for t in self._db.list_tasks(limit=1000):
            if t["id"] == task_id:
                params = json.loads(t["params"] or "{}")
                self._db.update_task(task_id, state=TaskState.CANCELLED)
                return self.submit(t["kind"], params)
        raise KeyError(f"Tarefa {task_id} não encontrada")

    def list_tasks(self, limit: int = 200):
        return self._db.list_tasks(limit=limit)

    def get_task(self, task_id: int):
        for t in self._db.list_tasks(limit=1000):
            if t["id"] == task_id:
                return t
        return None

    def run_inline(self, kind: str, params: dict) -> Task:
        """Executa uma tarefa de forma sínseca (bloqueante), sem thread.

        Usado pelo CLI (sem GLib main loop). O executor roda diretamente
        e reporta progresso via EventBus (despacho direto).
        """
        # inline=True evita que submit() inicie também uma thread daemon:
        # isso executaria a tarefa duas vezes e a thread morreria ao sair do CLI.
        tarefa = self.submit(kind, params, inline=True)
        token = CancellationToken()
        self._tokens[tarefa.id] = token
        self._db.update_task(
            tarefa.id, state=TaskState.RUNNING, started_at=datetime.now(UTC).isoformat()
        )
        reporter = ProgressReporter(self._bus, tarefa.id)

        executor = self._executores.get(kind)
        if executor is None:
            raise NotImplementedError(f"Executor para '{kind}' não registrado")

        try:
            executor(tarefa.id, params, reporter, token)
            if token and token.cancelled:
                self._finalizar(tarefa.id, TaskState.CANCELLED, message="Cancelado pelo usuário")
            else:
                self._finalizar(tarefa.id, TaskState.SUCCEEDED, progress=1.0, message="Concluído")
        except CancelledError:
            self._finalizar(tarefa.id, TaskState.CANCELLED, message="Cancelado pelo usuário")
        except Exception as erro:
            tb = traceback.format_exc()
            print(f"ERRO DETALHADO tarefa {tarefa.id}:", tb, file=sys.stderr)
            self._finalizar(tarefa.id, TaskState.FAILED, error=str(erro), error_detail=tb)

        return self.get_task(tarefa.id)
