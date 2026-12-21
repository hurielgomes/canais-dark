"""audio.py - efeitos do Town 3D (passos, pops, batidas de placa, sting) mixados sob a narracao. Sem cama musical (formato do Zeshan:
os efeitos seguram as piadas). NumPy: rapido mesmo em 90 s."""
from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 44100


def _fx(dur: float, cues: list[dict], passos: list[float]) -> np.ndarray:
    n = int(SR * dur) + SR
    buf = np.zeros((n, 2))
    rng = np.random.default_rng(4711)

    def add(t0, mono, pan=0.0):
        i0 = int(t0 * SR)
        if i0 < 0 or i0 >= n:
            return
        j = min(n, i0 + len(mono))
        buf[i0:j, 0] += mono[: j - i0] * (1 - pan) * 0.5 + mono[: j - i0] * 0.5
        buf[i0:j, 1] += mono[: j - i0] * (1 + pan) * 0.5 + mono[: j - i0] * 0.5

    def tt(sec):
        return np.arange(int(sec * SR)) / SR

    for k, t0 in enumerate(passos):   # passo: baque curto + ruido
        t = tt(0.11)
        ns = np.convolve(rng.uniform(-1, 1, len(t)), np.ones(6) / 6, mode="same")
        add(t0, (ns * 0.6 + np.sin(2 * np.pi * (95 if k % 2 else 82) * t) * 0.7) * np.exp(-t * 34) * np.minimum(1, t / 0.004) * 0.2, -0.15 if k % 2 else 0.15)
    for c in cues:
        typ, t0, g = c["type"], float(c["t"]), float(c.get("gain") or 0.4)
        if typ == "pop":
            t = tt(0.22); f = 300 + 700 * np.exp(-t * 28)
            add(t0, np.sin(np.cumsum(2 * np.pi * f / SR)) * np.exp(-t * 20) * np.minimum(1, t / 0.003) * g)
        elif typ == "thud":
            t = tt(0.5); f = 160 * np.exp(-t * 7) + 48
            ns = np.convolve(rng.uniform(-1, 1, len(t)), np.ones(5) / 5, mode="same")
            add(t0, (np.sin(np.cumsum(2 * np.pi * f / SR)) + ns * 0.25 * np.exp(-t * 40)) * np.exp(-t * 9) * g)
        elif typ == "stamp":
            t = tt(0.4); f = 120 * np.exp(-t * 9) + 55
            add(t0, np.sin(np.cumsum(2 * np.pi * f / SR)) * np.exp(-t * 9) * g)
        elif typ == "sting":
            t = tt(0.9)
            v = (np.sin(2 * np.pi * 220 * t) + np.sin(2 * np.pi * 233.1 * t) * 0.9 + np.sin(2 * np.pi * 330 * t) * 0.5) * np.exp(-t * 4.2) * np.minimum(1, t / 0.006)
            add(t0, v * g * 0.5)
        elif typ == "boing":
            t = tt(0.35); f = 380 + 220 * np.sin(2 * np.pi * 7 * t) * np.exp(-t * 5) + 260 * np.exp(-t * 9)
            add(t0, np.sin(np.cumsum(2 * np.pi * f / SR)) * np.exp(-t * 7) * g)
        elif typ == "huh":
            t = tt(0.3); f = 300 + 260 * t / 0.3
            add(t0, np.sin(np.cumsum(2 * np.pi * f / SR)) * np.exp(-t * 6) * np.minimum(1, t / 0.01) * g * 0.7)
        elif typ == "whoosh":
            t = tt(0.6); ns = rng.uniform(-1, 1, len(t)); ns = np.convolve(ns, np.ones(20) / 20, mode="same")
            add(t0, ns * np.sin(np.pi * np.minimum(1, t / 0.6)) ** 2 * g * 1.4)
    return buf


def mixar(narracao: Path, duracao: float, cues: list[dict], passos: list[float], destino: Path, vol_fx: float = 0.32) -> Path:
    destino = Path(destino)
    fx = destino.with_name(destino.stem + "_fx.wav")
    buf = _fx(duracao, cues, passos)
    pico = float(np.max(np.abs(buf))) or 1e-6
    pcm = (np.clip(buf * (0.85 / pico), -1, 1) * 32767).astype("<i2")
    with wave.open(str(fx), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    fc = (f"[0:a]aresample={SR},volume=1.18,apad=whole_dur={duracao:.2f}[vo];"
          f"[1:a]volume={vol_fx}[fx];"
          "[vo][fx]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[out]")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(narracao), "-i", str(fx), "-filter_complex", fc,
                        "-map", "[out]", "-ar", str(SR), "-ac", "2", "-t", f"{duracao:.3f}", str(destino)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg falhou na mixagem: " + r.stderr[-400:])
    return destino
