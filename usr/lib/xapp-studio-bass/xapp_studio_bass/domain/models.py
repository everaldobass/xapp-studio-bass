"""Modelos de dominio (dataclasses imutaveis) - doc 05."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class Track:
    id: int | None = None
    path: str = ""
    title: str = ""
    artist: str | None = None
    duration_s: float | None = None
    format: str | None = None
    bitrate_kbps: int | None = None
    source_url: str | None = None
    bpm: float | None = None
    key: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    last_played_at: str | None = None


@dataclass(frozen=True)
class Stem:
    id: int | None = None
    track_id: int = 0
    kind: str = ""  # vocals | drums | bass | other
    path: str = ""
    model: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass(frozen=True)
class AnalysisResult:
    track_id: int = 0
    bpm: float | None = None
    bpm_confidence: float | None = None
    key: str | None = None  # ex: "Am"
    mode: str | None = None  # major | minor
    analyzer_version: str = "1"


@dataclass(frozen=True)
class Task:
    id: int | None = None
    kind: str = ""  # download | convert | analyze | separate | export | install
    state: str = "queued"  # queued | running | succeeded | failed | cancelled
    progress: float = 0.0  # 0-1
    message: str = ""
    params: dict = field(default_factory=dict)
    error: str | None = None
    error_detail: str | None = None
    track_id: int | None = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    started_at: str | None = None
    finished_at: str | None = None
    output_paths: list[str] = field(default_factory=list)


class TaskState:
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class DependencyStatus:
    name: str
    installed: bool = False
    version: str | None = None
    path: str | None = None
    hint: str | None = None
