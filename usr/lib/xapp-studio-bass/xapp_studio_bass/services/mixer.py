"""Servico de mixer de stems (doc 08 - Player e mixer).

Placeholder Fase 7.
"""

from __future__ import annotations


class MixerService:
    def __init__(self) -> None:
        self.channels: dict[str, float] = {
            "vocals": 1.0,
            "drums": 1.0,
            "bass": 1.0,
            "other": 1.0,
        }
        self.mute: dict[str, bool] = {
            "vocals": False,
            "drums": False,
            "bass": False,
            "other": False,
        }
        self.solo: dict[str, bool] = {
            "vocals": False,
            "drums": False,
            "bass": False,
            "other": False,
        }

    def set_volume(self, stem: str, volume: float) -> None:
        if stem in self.channels:
            self.channels[stem] = max(0.0, min(1.5, volume))

    def set_mute(self, stem: str, mudo: bool) -> None:
        if stem in self.mute:
            self.mute[stem] = mudo

    def set_solo(self, stem: str, solo: bool) -> None:
        if stem in self.solo:
            self.solo[stem] = solo
