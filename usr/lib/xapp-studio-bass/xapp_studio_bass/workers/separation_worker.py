"""Worker de separacao de stems (doc 10).

Roda no Python do venv:
  VENV/bin/python -m xapp_studio_bass.workers.separation_worker --probe
  VENV/bin/python -m xapp_studio_bass.workers.separation_worker --input ... --model ... --device ... --out ...

Imprime linhas JSON na saida padrao:
  {"type":"probe","torch":"2.1","cuda":false,"vram_gb":0}
  {"type":"progress","value":0.4}
  {"type":"result","stems":[{"kind":"vocals","path":"..."},...]}
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path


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


def _executar_demucs(
    input_path: str,
    model: str,
    device: str,
    out_dir: str,
    on_progress=None,
    token=None,
) -> list[dict]:
    """Executa o Demucs para separar stems.

    Tenta usar a API Python do Demucs (demucs.api.Separator) se disponível,
    caso contrário usa a linha de comando (demucs.separate.main).
    Retorna lista de dicts com kind e path dos 4 stems.
    """
    import subprocess

    STEMS = ["vocals", "drums", "bass", "other"]
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # Tenta API Python primeiro
    try:
        from demucs.api import Separator

        separator = Separator(model=model, device=device)
        total = len(STEMS)
        for i, stem in enumerate(STEMS):
            if token is not None and getattr(token, "cancelled", False):
                break
            origem, restos = separator.separate(input_path)
            # O Separator retorna um dicionário com os stems
            if isinstance(restos, dict) and stem in restos:
                caminho_saida = out_path / f"{stem}.wav"
                # Salva o stem
                import soundfile as sf

                sf.write(str(caminho_saida), restos[stem], separator.samplerate)
            if on_progress:
                on_progress((i + 1) / total * 100.0, f"Separando {stem}...")
    except Exception:
        # Fallback: linha de comando do demucs
        cmd = [
            "python3", "-m", "demucs.separate",
            "--input", input_path,
            "--model", model,
            "--device", device,
            "--out", str(out_path),
            "--mp3", "0",  # WAV
            "--two-stems", "vocals",  # garante vocals separado
        ]
        if device == "cpu":
            cmd.extend(["--cpu"])
        elif device == "cuda":
            cmd.extend(["--cuda"])

        rc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if rc.returncode != 0:
            raise RuntimeError(f"Demucs falhou (codigo {rc.returncode}): {rc.stderr}")

        # Simula progresso baseado no tempo (sem callback do Demucs CLI)
        if on_progress:
            for i in range(1, 11):
                if token is not None and getattr(token, "cancelled", False):
                    break
                time.sleep(0.2)
                on_progress(i * 10.0, f"Processando segmento {i}/10...")

    # Coleta os 4 stems gerados
    stems = []
    for stem in STEMS:
        # Demucs cria pasta separated/<model>/<nome_sem_extensao>/
        for pasta in out_path.rglob(f"*{stem}*.wav"):
            stems.append({"kind": stem, "path": str(pasta)})
            break
        else:
            # Tenta nome direto
            caminho = out_path / f"{stem}.wav"
            if caminho.exists():
                stems.append({"kind": stem, "path": str(caminho)})

    return stems


def main() -> int:
    parser = argparse.ArgumentParser(description="Worker de separacao de stems")
    parser.add_argument("--probe", action="store_true", help="Diagnostico de hardware")
    parser.add_argument("--input", help="Arquivo de entrada")
    parser.add_argument("--model", default="htdemucs")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--out", help="Diretorio de saida")
    args = parser.parse_args()

    if args.probe:
        resultado = probe()
        print(json.dumps({"type": "probe", **resultado}))
        return 0

    if not args.input or not args.out:
        print(json.dumps({"type": "error", "message": "Argumentos --input e --out sao obrigatorios"}), file=sys.stderr)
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
