"""Resolucao de caminhos do XApp Studio Bass.

Contrato esperado (doc 04 - Estrutura de pastas):

- DATA_DIR:      /usr/share/xapp-studio-bass  (ou <repo>/usr/share/xapp-studio-bass em desenvolvimento)
- UI_DIR:        DATA_DIR / "views"
- CONFIG_DIR:    GLib.get_user_config_dir()/xapp-studio-bass
- DATA_HOME:     GLib.get_user_data_dir()/xapp-studio-bass        (venv, banco)
- CACHE_DIR:     GLib.get_user_cache_dir()/xapp-studio-bass       (analises JSON)
- STATE_DIR:     ~/.local/state/xapp-studio-bass                  (logs)
- MUSIC_DIR:     GLib.get_user_special_dir(MUSIC)/XAppStudioBass  (downloads, stems, exports)
- VENV_DIR:      DATA_HOME / "venv"

Em desenvolvimento, DATA_DIR eh detectado procurando usr/share/xapp-studio-bass
relativo ao arquivo. Se STUDIO_BASS_DATA_DIR estiver definida, ela vence.
"""

from __future__ import annotations

import os
from pathlib import Path

try:
    from gi.repository import GLib
except Exception:  # pragma: no cover - gi nao disponivel em testes sem display
    GLib = None  # type: ignore

REPO_ROOT = Path(__file__).resolve().parents[3]  # .../xapp-studio-bass
DEV_DATA_DIR = REPO_ROOT / "usr" / "share" / "xapp-studio-bass"


def _xdg(name: str) -> str | None:
    if GLib is None:
        return None
    try:
        return getattr(GLib, f"get_user_{name}_dir")()
    except Exception:
        return None


def _getenv(key: str, default: str | None = None) -> str | None:
    return os.environ.get(key, default)


class Paths:
    def __init__(
        self,
        data_dir: Path | None = None,
        config_dir: Path | None = None,
        data_home: Path | None = None,
        cache_dir: Path | None = None,
        state_dir: Path | None = None,
        music_dir: Path | None = None,
    ) -> None:
        env_data_dir = _getenv("STUDIO_BASS_DATA_DIR")
        if env_data_dir:
            self.DATA_DIR = Path(env_data_dir)
        elif data_dir is not None:
            self.DATA_DIR = data_dir
        elif DEV_DATA_DIR.exists():
            self.DATA_DIR = DEV_DATA_DIR
        else:
            self.DATA_DIR = Path("/usr/share/xapp-studio-bass")

        self.UI_DIR = self.DATA_DIR / "views"

        self.CONFIG_DIR = (
            Path(config_dir)
            if config_dir
            else Path(_xdg("config") or "~/.config") / "xapp-studio-bass"
        )
        self.DATA_HOME = (
            Path(data_home)
            if data_home
            else Path(_xdg("data") or "~/.local/share") / "xapp-studio-bass"
        )
        self.CACHE_DIR = (
            Path(cache_dir) if cache_dir else Path(_xdg("cache") or "~/.cache") / "xapp-studio-bass"
        )
        self.STATE_DIR = (
            Path(state_dir)
            if state_dir
            else Path(_xdg("state") or "~/.local/state") / "xapp-studio-bass"
        )
        music_default = _xdg("music") or os.path.expanduser("~/Música")
        self.MUSIC_DIR = Path(music_dir) if music_dir else Path(music_default) / "XAppStudioBass"
        self.VENV_DIR = self.DATA_HOME / "venv"

        # Diretorio que CONTEM o pacote xapp_studio_bass. Funciona tanto no
        # checkout (<repo>/usr/lib/xapp-studio-bass) quanto instalado
        # (/usr/lib/xapp-studio-bass). Usado como PYTHONPATH dos workers.
        self.MODULE_DIR = Path(__file__).resolve().parent.parent

        # Marcador da instalacao automatica dos componentes na primeira execucao.
        self.SETUP_MARKER = self.CONFIG_DIR / "auto-setup.done"

        self.database_path = self.DATA_HOME / "xapp-studio-bass.db"
        self.log_dir = self.STATE_DIR / "logs"

    def ensure_directories(self) -> None:
        """Cria os diretores necessarios (modo 0700 para locais do usuario)."""
        for d in (
            self.DATA_HOME,
            self.CACHE_DIR,
            # _executar_download() cria um TemporaryDirectory aqui; sem ele
            # o download falha antes de chamar o yt-dlp.
            self.CACHE_DIR / "tmp",
            self.STATE_DIR,
            self.MUSIC_DIR,
            self.log_dir,
            self.CONFIG_DIR,
        ):
            d.mkdir(parents=True, exist_ok=True)
        # Logs rotativos ficam em STATE_DIR/logs
        (self.log_dir).mkdir(parents=True, exist_ok=True)

    def venv_python(self) -> Path:
        return self.VENV_DIR / "bin" / "python"

    def pythonpath(self) -> str:
        """Retorna o PYTHONPATH correto para os workers do venv."""
        return str(self.MODULE_DIR)

    def __repr__(self) -> str:  # pragma: no cover - apenas debug
        return (
            f"Paths(DATA_DIR={self.DATA_DIR}, DATA_HOME={self.DATA_HOME}, "
            f"CACHE_DIR={self.CACHE_DIR}, MUSIC_DIR={self.MUSIC_DIR})"
        )


def build() -> Paths:
    """Construi o objeto Paths detectando o ambiente (desenvolvimento ou instalado)."""
    return Paths()
