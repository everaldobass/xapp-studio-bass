"""Worker de separacao de stems (doc 10).

Roda no Python do venv:
  VENV/bin/python -m xapp_studio_bass.workers.separation_worker --probe
  VENV/bin/python -m xapp_studio_bass.workers.separation_worker --input ... --model ... --device ... --out ...

Imprime linhas JSON na saida padrao:
  {"type":"probe","torch":"2.9.1+cpu","cuda":false,"vram_gb":0}
  {"type":"progress","value":40,"message":"Separando..."}
  {"type":"result","stems":[{"kind":"vocals","path":"..."},...]}
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

STEMS = ["vocals", "drums", "bass", "other"]


def probe() -> dict:
    """Diagnostico de hardware: torch, cuda, memoria."""
    try:
        import torch

        cuda = torch.cuda.is_available()
        vram = 0.0
        device_name = ""
        if cuda:
            vram = torch.cuda.get_device_properties(0).total_memory / (1024**3)
            device_name = torch.cuda.get_device_name(0)
        return {
            "torch": torch.__version__,
            "cuda": cuda,
            "device_name": device_name,
            "vram_gb": round(vram, 1),
        }
    except Exception:
        return {"torch": None, "cuda": False, "device_name": "", "vram_gb": 0}


def _normalizar_device(device: str) -> str:
    """Converte auto/gpu (da UI) para cpu/cuda (esperado pelo Demucs)."""
    if device in ("auto", "gpu", "cuda"):
        try:
            import torch

            if torch.cuda.is_available():
                return "cuda"
        except Exception:
            pass
        return "cpu"
    return "cpu"


def _coletar_stems(out_path: Path) -> list[dict]:
    """Localiza os 4 WAVs gerados e os devolve em ordem previsivel."""
    stems: list[dict] = []
    for stem in STEMS:
        encontrados = sorted(out_path.rglob(f"*{stem}*.wav"))
        destino = out_path / f"{stem}.wav"
        if not destino.exists() and encontrados:
            shutil.copy2(encontrados[0], destino)
        if destino.exists():
            stems.append({"kind": stem, "path": str(destino)})
    return stems


def _executar_api(
    input_path: str,
    model: str,
    device: str,
    out_path: Path,
    on_progress=None,
    token=None,
) -> list[dict]:
    """Usa a API Python oficial do Demucs (uma unica separacao)."""
    from demucs.api import Separator
    from demucs.audio import save_audio

    if on_progress:
        on_progress(5, f"Carregando modelo {model} ({device})")
    separator = Separator(model=model, device=device)

    if token is not None and getattr(token, "cancelled", False):
        raise KeyboardInterrupt("Separacao cancelada")

    if on_progress:
        on_progress(20, "Separando faixa...")
    _origem, separados = separator.separate_audio_file(Path(input_path))

    for indice, stem in enumerate(STEMS):
        if token is not None and getattr(token, "cancelled", False):
            raise KeyboardInterrupt("Separacao cancelada")
        tensor = separados.get(stem)
        if tensor is None:
            continue
        save_audio(tensor, out_path / f"{stem}.wav", separator.samplerate)
        if on_progress:
            on_progress(20 + round((indice + 1) / len(STEMS) * 75), f"Salvando {stem}...")

    return _coletar_stems(out_path)


def _executar_cli(
    input_path: str,
    model: str,
    device: str,
    out_path: Path,
    on_progress=None,
    token=None,
) -> list[dict]:
    """Fallback pela CLI do Demucs, usando o mesmo Python do venv."""
    cmd = [
        sys.executable,
        "-m",
        "demucs.separate",
        "--input",
        input_path,
        "--model",
        model,
        "--device",
        device,
        "--out",
        str(out_path),
        "--filename",
        "{stem}.wav",
    ]
    if on_progress:
        on_progress(10, "Executando Demucs (CLI)...")
    resultado = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    if resultado.returncode != 0:
        raise RuntimeError(f"Demucs falhou (codigo {resultado.returncode}): {resultado.stderr}")
    if token is not None and getattr(token, "cancelled", False):
        raise KeyboardInterrupt("Separacao cancelada")
    if on_progress:
        on_progress(95, "Coletando stems...")
    return _coletar_stems(out_path)


def _executar_demucs(
    input_path: str,
    model: str,
    device: str,
    out_dir: str,
    on_progress=None,
    token=None,
) -> list[dict]:
    """Separa a faixa em 4 stems e devolve [{"kind","path"}, ...]."""
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    device = _normalizar_device(device)

    try:
        return _executar_api(input_path, model, device, out_path, on_progress, token)
    except KeyboardInterrupt:
        raise
    except Exception:
        # API indisponível/incompatível: tenta a CLI do mesmo venv.
        return _executar_cli(input_path, model, device, out_path, on_progress, token)


def main() -> int:
    parser = argparse.ArgumentParser(description="Worker de separacao de stems")
    parser.add_argument("--probe", action="store_true", help="Diagnostico de hardware")
    parser.add_argument("--input", help="Arquivo de entrada")
    parser.add_argument("--model", default="htdemucs")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--out", help="Diretorio de saida")
    args = parser.parse_args()

    if args.probe:
        print(json.dumps({"type": "probe", **probe()}))
        return 0

    if not args.input or not args.out:
        print(
            json.dumps({"type": "error", "message": "Argumentos --input e --out sao obrigatorios"}),
            file=sys.stderr,
        )
        return 1

    try:
        stems = _executar_demucs(
            args.input,
            args.model,
            args.device,
            args.out,
            on_progress=lambda pct, msg: (
                print(json.dumps({"type": "progress", "value": pct, "message": msg})),
                sys.stdout.flush(),
            ),
        )
        print(json.dumps({"type": "result", "stems": stems}))
        sys.stdout.flush()
        return 0
    except Exception as e:  # pragma: no cover
        print(json.dumps({"type": "error", "message": str(e)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
