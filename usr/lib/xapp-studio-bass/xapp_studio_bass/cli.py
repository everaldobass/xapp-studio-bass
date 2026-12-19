"""CLI do XApp Studio Bass (doc 13 - Integracao desktop).

Equivalente de terminal, sem importar Gtk. Usa rich para saida.
Subcomandos: download, convert, analyze, separate, library, doctor, install-component.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    from rich.console import Console
    from rich.panel import Panel
except Exception:
    Console = None  # type: ignore

from datetime import UTC

from .backend_service import BackendService
from .domain.errors import StudioConvertError
from .domain.models import TaskState

console = Console() if Console else None


def _print(msg: str) -> None:
    if console:
        console.print(msg)
    else:
        print(msg)


def _error(msg: str, code: int = 1) -> None:
    if console:
        console.print(Panel(msg, title="Erro", border_style="red"))
    else:
        print(f"Erro: {msg}", file=sys.stderr)
    sys.exit(code)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="xapp-studio-bass-cli", description="CLI do XApp Studio Bass"
    )
    sub = parser.add_subparsers(dest="comando")

    p_download = sub.add_parser("download", help="Baixar e converter uma URL")
    p_download.add_argument("url")
    p_download.add_argument("-f", "--format", default="mp3")
    p_download.add_argument("-p", "--preset", default="cbr320")
    p_download.add_argument("-o", "--output", default=None)
    p_download.add_argument("--analyze", action="store_true")

    p_convert = sub.add_parser("convert", help="Converter arquivo local")
    p_convert.add_argument("arquivos", nargs="+")
    p_convert.add_argument("-f", "--format", default="mp3")
    p_convert.add_argument("-p", "--preset", default="cbr320")
    p_convert.add_argument("-o", "--output", default=None)

    sub.add_parser("analyze", help="Analisar BPM e tom").add_argument("arquivos", nargs="+")

    p_sep = sub.add_parser("separate", help="Separar stems")
    p_sep.add_argument("arquivo")
    p_sep.add_argument("-m", "--model", default="htdemucs")
    p_sep.add_argument("-d", "--device", default="auto")

    p_lib = sub.add_parser("library", help="Listar biblioteca")
    p_lib.add_argument("acao", choices=["list"])
    p_lib.add_argument("--json", action="store_true")
    p_lib.add_argument("--query", default=None)

    sub.add_parser("doctor", help="Diagnostico de dependencias")

    p_comp = sub.add_parser("install-component", help="Instalar componente opcional")
    p_comp.add_argument("nome", choices=["ytdlp", "analysis", "separation"])

    args = parser.parse_args(argv)

    if not args.comando:
        parser.print_help()
        return 1

    backend = BackendService()

    try:
        if args.comando == "doctor":
            diag = backend.diagnostics()
            for k, v in diag.items():
                _print(f"{k}: {'OK' if v else 'FALTA'}")
            return 0

        if args.comando == "library" and args.acao == "list":
            tracks = backend.list_tracks(query=args.query)
            if args.json:
                _print(json.dumps(tracks, ensure_ascii=False, indent=2))
            else:
                for t in tracks:
                    _print(f"{t['id']} - {t['title']} ({t.get('format', '?')})")
            return 0

        if args.comando == "install-component":
            tarefa = backend._task_manager.run_inline("install", {"component": args.nome})
            ok = tarefa["state"] == TaskState.SUCCEEDED
            _print(f"Componente {args.nome}: {'instalado' if ok else 'falhou'}")
            return 0 if ok else 1

        if args.comando == "download":
            # Execucao sincrona via run_inline (CLI nao tem GLib main loop)
            tarefa = backend._task_manager.run_inline(
                "download",
                {
                    "url": args.url,
                    "format": args.format,
                    "preset": args.preset,
                },
            )
            if tarefa["state"] == "succeeded":
                _print(f"Download concluído: {tarefa.get('error') or 'OK'}")
                return 0
            else:
                _error(tarefa.get("error") or "Falha no download", code=1)

        if args.comando == "convert":
            erros = []
            for arquivo in args.arquivos:
                try:
                    tarefa = backend._task_manager.run_inline(
                        "convert",
                        {
                            "path": arquivo,
                            "format": args.format,
                            "preset": args.preset,
                        },
                    )
                    if tarefa["state"] == "succeeded":
                        _print(f"Convertido: {arquivo}")
                    else:
                        erros.append(f"{arquivo}: {tarefa.get('error')}")
                except Exception as e:
                    erros.append(f"{arquivo}: {e}")
            if erros:
                _error("\n".join(erros), code=1)
            return 0

        if args.comando == "analyze":
            erros = []
            for arquivo in args.arquivos:
                try:
                    # Encontra o track pelo caminho na biblioteca
                    tracks = backend.list_tracks()
                    track_id = None
                    for t in tracks:
                        if t.get("path") == arquivo:
                            track_id = t["id"]
                            break
                    if track_id is None:
                        # Adiciona à biblioteca primeiro
                        from datetime import datetime

                        tid = backend._db.add_track(
                            {
                                "path": arquivo,
                                "title": Path(arquivo).stem,
                                "artist": None,
                                "format": Path(arquivo).suffix.lstrip("."),
                                "created_at": datetime.now(UTC).isoformat(),
                            }
                        )
                        track_id = tid
                    tarefa = backend._task_manager.run_inline(
                        "analyze",
                        {
                            "track_id": track_id,
                        },
                    )
                    if tarefa["state"] == "succeeded":
                        _print(f"Analisado: {arquivo}")
                    else:
                        erros.append(f"{arquivo}: {tarefa.get('error')}")
                except Exception as e:
                    erros.append(f"{arquivo}: {e}")
            if erros:
                _error("\n".join(erros), code=1)
            return 0

        if args.comando == "separate":
            try:
                tracks = backend.list_tracks()
                track_id = None
                for t in tracks:
                    if t.get("path") == args.arquivo:
                        track_id = t["id"]
                        break
                if track_id is None:
                    _error(f"Arquivo não encontrado na biblioteca: {args.arquivo}", code=1)
                tarefa = backend._task_manager.run_inline(
                    "separate",
                    {
                        "track_id": track_id,
                        "model": args.model,
                        "device": args.device,
                    },
                )
                if tarefa["state"] == "succeeded":
                    _print(f"Separado: {args.arquivo}")
                else:
                    _error(tarefa.get("error") or "Falha na separação", code=1)
            except Exception as e:
                _error(str(e), code=1)
            return 0

        _error("Comando não implementado nesta versão", code=2)

    except StudioConvertError as e:
        _error(e.user_message or str(e), code=1)
    except Exception as e:  # pragma: no cover
        _error(str(e), code=1)

    return 0
