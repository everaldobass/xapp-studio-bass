"""Servico de mixer de stems (doc 08 - Player e mixer).

Placeholder Fase 7.
"""

from __future__ import annotations

from ..domain.errors import StudioConvertError


class MixerService:
    def __init__(self) -> None:
        self.channels = {"vocals": 1.0, "drums": 1.0, "bass": 1.0, "other": 1.0}

    def set_volume(self, stem: str, volume: float) -> None:
        if stem in self.channels:
            self.channels[stem] = max(0.0, min(1.5, volume))
