"""Testes do barramento de eventos (doc 05 - Aplicacao)."""

from __future__ import annotations

from xapp_studio_bass.application.events import EventBus


def test_event_bus_publica_e_recebe():
    bus = EventBus()
    recebidos = []

    def cb(**payload):
        recebidos.append(payload)

    token = bus.subscribe("task.created", cb)
    bus.publish("task.created", task_id=1, kind="download")
    assert len(recebidos) == 1
    assert recebidos[0]["task_id"] == 1
    bus.unsubscribe(token)
    bus.publish("task.created", task_id=2, kind="convert")
    assert len(recebidos) == 1
