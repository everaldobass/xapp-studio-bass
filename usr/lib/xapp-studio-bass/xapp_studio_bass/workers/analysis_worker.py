"""Worker de analise musical (doc 09).

Roda no Python do venv:
  VENV/bin/python -m xapp_studio_bass.workers.analysis_worker <caminho>

Imprime linhas JSON na saida padrao:
  {"type":"progress","value":0.3,"message":"Calculando batidas"}
  {"type":"result","bpm":124.0,"bpm_confidence":0.82,"key":"A","mode":"minor","analyzer_version":"1"}
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from pathlib import Path


def _calcular_hash_arquivo(caminho: str) -> str:
    """Calcula SHA1 do caminho absoluto + tamanho + mtime_ns (doc 09)."""
    p = Path(caminho)
    try:
        stat = p.stat()
        dados = f"{p.resolve()}:{stat.st_size}:{stat.st_mtime_ns}"
    except OSError:
        dados = str(caminho)
    return hashlib.sha1(dados.encode("utf-8")).hexdigest()


def _perfil_tonal(croma_medio) -> tuple[str, str]:
    """Escolhe o tom (nota + modo) a partir do vetor croma medio.

    Usa os perfis de Krumhansl-Schmuckler (maior e menor) em 12 rotacoes.
    """
    import numpy as np

    notas = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

    # Perfis de Krumhansl-Schmuckler (maior e menor)
    perfil_maior = np.array(
        [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
    )
    perfil_menor = np.array(
        [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.99, 2.69, 3.34, 3.17]
    )

    # Normaliza o croma medio
    norma = np.linalg.norm(croma_medio)
    if norma == 0:
        return "C", "major"
    croma_norm = croma_medio / norma

    melhor_correlacao = -1.0
    melhor_nota = "C"
    melhor_modo = "major"

    for modo_nome, perfil in (("major", perfil_maior), ("minor", perfil_menor)):
        perfil_norm = perfil / np.linalg.norm(perfil)
        for rotacao in range(12):
            perfil_rot = np.roll(perfil_norm, rotacao)
            correlacao = float(np.dot(croma_norm, perfil_rot))
            if correlacao > melhor_correlacao:
                melhor_correlacao = correlacao
                melhor_nota = notas[rotacao]
                melhor_modo = modo_nome

    return melhor_nota, melhor_modo


def _ajustar_oitava(bpm: float, corrigir: bool = True) -> float:
    """Ajusta oitavas do BPM para ficar entre 70 e 180 (doc 09)."""
    # Audio sem batidas (ou silencio) pode gerar bpm=0/NaN. Sem esta
    # guarda os loops abaixo nunca terminam (0 * 2 == 0).
    if not math.isfinite(bpm) or bpm <= 0:
        return 0.0
    if not corrigir:
        return round(bpm, 1)
    while bpm < 70:
        bpm *= 2
    while bpm > 180:
        bpm /= 2
    return round(bpm, 1)


def _confianca_bpm(y, sr, tempo, batidas) -> float:
    """Calcula confianca do BPM: proporcao de batidas dentro de +/-8% do intervalo medio."""
    import numpy as np

    if len(batidas) < 2:
        return 0.0
    intervalos = np.diff(batidas)
    if len(intervalos) == 0:
        return 0.0
    intervalo_medio = np.mean(intervalos)
    if intervalo_medio <= 0:
        return 0.0
    dentro = np.sum(np.abs(intervalos - intervalo_medio) <= 0.08 * intervalo_medio)
    return float(dentro / len(intervalos))


def analisar(caminho: str, corrigir_oitava: bool = True) -> dict:
    """Executa a analise de BPM e tom usando librosa.

    Retorna dict com bpm, bpm_confidence, key, mode, analyzer_version.
    """
    import librosa
    import numpy as np

    # Carrega audio (mono, 22050 Hz, max 240s do TRECHO CENTRAL em faixas longas)
    duracao_maxima = 240.0
    offset = 0.0
    try:
        duracao_total = librosa.get_duration(path=caminho)
        if duracao_total > duracao_maxima:
            offset = (duracao_total - duracao_maxima) / 2.0
    except Exception:
        offset = 0.0
    y, sr = librosa.load(caminho, sr=22050, mono=True, offset=offset, duration=duracao_maxima)

    # --- BPM ---
    # librosa >= 0.10 retorna um array; numpy 2.x nao converte arrays
    # multidimensionales com float() sem aviso/erro.
    tempo, batidas = librosa.beat.beat_track(y=y, sr=sr)
    tempos = np.asarray(tempo).ravel()
    bpm = float(tempos[0]) if tempos.size else 0.0
    bpm = _ajustar_oitava(bpm, corrigir_oitava)
    confianca = _confianca_bpm(y, sr, bpm, batidas)

    # --- Tom ---
    croma = librosa.feature.chroma_cqt(y=y, sr=sr)
    croma_medio = np.mean(croma, axis=1)
    nota, modo = _perfil_tonal(croma_medio)

    # Formato de exibicao: Am, C#m, F (maior sem sufixo)
    if modo == "minor":
        key_display = f"{nota}m"
    else:
        key_display = nota

    return {
        "bpm": bpm,
        "bpm_confidence": round(confianca, 2),
        "key": key_display,
        "mode": modo,
        "analyzer_version": "1",
    }


def main() -> int:
    if len(sys.argv) < 2:
        print(
            json.dumps({"type": "error", "message": "Caminho do arquivo nao informado"}),
            file=sys.stderr,
        )
        return 1

    caminho = sys.argv[1]

    # Verifica se o arquivo existe
    if not os.path.isfile(caminho):
        print(
            json.dumps({"type": "error", "message": f"Arquivo nao encontrado: {caminho}"}),
            file=sys.stderr,
        )
        return 1

    try:
        # Progresso intermediario
        print(json.dumps({"type": "progress", "value": 0.3, "message": "Carregando audio"}))
        sys.stdout.flush()

        resultado = analisar(caminho)

        print(json.dumps({"type": "progress", "value": 0.9, "message": "Finalizando"}))
        sys.stdout.flush()

        print(json.dumps({"type": "result", **resultado}))
        sys.stdout.flush()
        return 0
    except Exception as e:  # pragma: no cover
        print(json.dumps({"type": "error", "message": str(e)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
