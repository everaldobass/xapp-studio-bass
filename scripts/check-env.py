#!/usr/bin/python3
"""Verificacao de ambiente (doc 03 - Script de verificacao).

Imprime uma tabela com versao do Python, GTK, XApp, GStreamer, presenca de
ffmpeg, yt-dlp, estado do venv e componentes opcionais.
"""

from __future__ import annotations

import shutil
import subprocess
import sys

try:
    from rich.console import Console
    from rich.table import Table
except Exception:
    Console = None  # type: ignore
    Table = None  # type: ignore

console = Console() if Console else None


def _cmd(cmd: list[str]) -> str | None:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            return r.stdout.strip().splitlines()[0] if r.stdout else "ok"
    except Exception:
        pass
    return None


def _gi_version(name: str) -> str:
    try:
        import gi
        gi.require_version(name, "1.0" if name == "XApp" else "3.0")
        from gi.repository import Gtk  # type: ignore
        if name == "Gtk":
            from gi.repository import Gtk as _Gtk
            return f"{_Gtk.MAJOR_VERSION}.{_Gtk.MINOR_VERSION}.{_Gtk.MICRO_VERSION}"
        if name == "XApp":
            return "1.0"
    except Exception:
        return "nao instalado"
    return "nao instalado"


def main() -> int:
    if console:
        table = Table(title="Diagnostico de ambiente - XApp Studio Bass")
        table.add_column("Item", style="cyan")
        table.add_column("Status", style="green")
        table.add_column("Detalhe")
    else:
        print("Diagnostico de ambiente - XApp Studio Bass")
        print("=" * 60)

    niveis = [
        ("Python", f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}", ""),
        ("GTK 3", _gi_version("Gtk"), ""),
        ("XApp 1.0", _gi_version("XApp"), ""),
        ("GStreamer", _cmd(["gst-inspect-1.0", "--version"]).split(" ")[-1] if _cmd(["gst-inspect-1.0", "--version"]) else "nao encontrado", ""),
        ("ffmpeg", _cmd(["ffmpeg", "-version"]) or "nao encontrado", ""),
        ("yt-dlp", _cmd(["yt-dlp", "--version"]) or "nao encontrado", ""),
    ]

    # Venv e componentes
    from pathlib import Path
    venv = Path.home() / ".local/share/xapp-studio-bass/venv/bin/python"
    venv_ok = venv.exists()
    niveis.append(("Venv do usuario", "sim" if venv_ok else "nao", str(venv)))

    if console:
        for item, status, detalhe in niveis:
            table.add_row(item, status, detalhe)
        console.print(table)
    else:
        for item, status, detalhe in niveis:
            print(f"{item:25} {status:15} {detalhe}")

    # D-Bus
    import os
    dbus = bool(os.environ.get("DBUS_SESSION_BUS_ADDRESS"))
    msg = f"Sessao D-Bus: {'sim' if dbus else 'nao (aviso: abertura pode demorar ~25s)'}"
    if console:
        console.print(msg)
    else:
        print(msg)

    return 0 if all(s not in ("nao encontrado", "nao instalado", "nao") for _, s, _ in niveis[:6]) else 0


if __name__ == "__main__":
    sys.exit(main())
