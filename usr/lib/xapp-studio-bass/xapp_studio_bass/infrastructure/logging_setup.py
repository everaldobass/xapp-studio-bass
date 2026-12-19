"""Configuracao de logs rotativos (doc 05 - Infraestrutura).

Logs em STATE_DIR/logs/xapp-studio-bass.log, RotatingFileHandler
(1 MB x 5), mais stderr em modo --debug.
"""

from __future__ import annotations

import logging
import logging.handlers
import sys
from pathlib import Path


def setup_logging(log_dir: Path, debug: bool = False) -> None:
    """Configura logging raiz do aplicativo."""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "xapp-studio-bass.log"

    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG if debug else logging.INFO)

    # Remove handlers existentes (evita duplicacao em recarregamentos)
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Arquivo rotativo: 1 MB x 5
    file_handler = logging.handlers.RotatingFileHandler(
        log_file, maxBytes=1_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    # Stderr apenas em modo debug
    if debug:
        stream_handler = logging.StreamHandler(sys.stderr)
        stream_handler.setLevel(logging.DEBUG)
        stream_handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
        logger.addHandler(stream_handler)

    logging.getLogger("xapp_studio_bass").info("Logging inicializado em %s", log_file)
