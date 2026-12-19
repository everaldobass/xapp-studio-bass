"""Testes de modelos de dominio (doc 05 - Dominio)."""

from __future__ import annotations

from xapp_studio_bass.domain.models import Track, Stem, AnalysisResult, Task, TaskState


def test_track_defaults():
    t = Track(path="/home/user/musica.mp3", title="Musica")
    assert t.path == "/home/user/musica.mp3"
    assert t.title == "Musica"
    assert t.id is None
    assert t.artist is None
    assert t.bpm is None


def test_stem_kinds():
    for kind in ("vocals", "drums", "bass", "other"):
        s = Stem(track_id=1, kind=kind, path=f"/tmp/{kind}.wav", model="htdemucs")
        assert s.kind == kind


def test_analysis_result():
    a = AnalysisResult(track_id=1, bpm=124.0, key="Am", mode="minor")
    assert a.bpm == 124.0
    assert a.key == "Am"


def test_task_states():
    assert TaskState.QUEUED == "queued"
    assert TaskState.RUNNING == "running"
    assert TaskState.SUCCEEDED == "succeeded"
    assert TaskState.FAILED == "failed"
    assert TaskState.CANCELLED == "cancelled"
