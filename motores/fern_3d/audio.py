"""audio.py - trilha Fern (drone dark em do menor + pulso de relogio + foley) mixada sob a narracao. NumPy: rapido mesmo em 10 min."""
from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 44100


def _bed(dur: float, cues: list[dict]) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n) / SR
    env = np.minimum(1.0, t / 1.4) * np.minimum(1.0, np.maximum(0.0, (dur - t) / 1.8))
    tension = 1.0 + 0.25 * np.sin(t * 0.22)
    lfo = 0.65 + 0.35 * np.sin(2 * np.pi * 0.11 * t)
    s1 = np.sin(2 * np.pi * 65.41 * t) * 0.24
    s2 = np.sin(2 * np.pi * 65.72 * t + 0.4) * 0.14
    s3 = np.sin(2 * np.pi * 98.0 * t) * 0.11 * lfo
    s4 = np.sin(2 * np.pi * 155.56 * t) * 0.065 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t))
    shim = np.sin(2 * np.pi * np.where(t < dur * 0.78, 196.0, 146.83) * t) * 0.032 * (0.4 + 0.6 * np.sin(t * 0.5))
    L = (s1 + s3 * 0.9 + s4 * 1.1 + shim) * env * tension
    R = (s1 + s2 + s3 * 1.1 + s4 * 0.85 - shim * 0.8) * env * tension
    buf = np.stack([L, R], axis=1)
    rng = np.random.default_rng(133791)

    def add(t0, mono=None, stereo=None):
        i0 = int(t0 * SR)
        if i0 >= n or i0 < 0:
            return
        if stereo is None:
            stereo = np.stack([mono, mono], axis=1)
        j = min(n, i0 + len(stereo))
        buf[i0:j] += stereo[: j - i0]

    notes = [261.63, 196.0, 311.13, 293.66, 261.63, 233.08, 196.0, 293.66]  # pulso de relogio menor
    ts, k = 4.0, 0
    while ts < dur - 3.4:
        tt = np.arange(int(0.45 * SR)) / SR
        f = notes[k % len(notes)]
        e = np.exp(-tt * 7.5) * np.minimum(1.0, tt / 0.008)
        v = (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * f * 2 * tt) * np.exp(-tt * 14)) * e * (0.095 if ts < dur * 0.78 else 0.125)
        pan = -0.25 if k % 2 == 0 else 0.25
        add(ts, stereo=np.stack([v * (1 - pan), v * (1 + pan)], axis=1))
        ts += 0.60
        k += 1

    for c in cues:
        typ, t0, g = c["type"], float(c["t"]), c.get("gain")
        if typ == "boom":
            tt = np.arange(int(1.4 * SR)) / SR
            ph = np.cumsum(2 * np.pi * (38 + (92 - 38) * np.exp(-tt * 4.5)) / SR)
            add(t0, np.sin(ph) * np.exp(-tt * 2.6) * np.minimum(1, tt / 0.012) * (g or 0.38))
        elif typ == "ping":
            tt = np.arange(int(0.5 * SR)) / SR
            add(t0, np.sin(2 * np.pi * c.get("freq", 880) * tt) * np.exp(-tt * 6.5) * np.minimum(1, tt / 0.004) * (g or 0.11))
        elif typ == "click":
            tt = np.arange(int(0.032 * SR)) / SR
            add(t0, (rng.uniform(-1, 1, len(tt)) * 0.6 + np.sin(2 * np.pi * 1650 * tt) * 0.4) * np.exp(-tt * 140) * (g or 0.14))
        elif typ == "paper":
            tt = np.arange(int(0.11 * SR)) / SR
            ns = np.convolve(rng.uniform(-1, 1, len(tt)), np.ones(4) / 4, mode="same")
            add(t0, (ns * 0.9 + np.sin(2 * np.pi * 135 * tt) * np.exp(-tt * 48) * 0.5) * np.exp(-tt * 34) * np.minimum(1, tt / 0.003) * (g or 0.21))
        elif typ == "step":
            tt = np.arange(int(0.14 * SR)) / SR
            ns = np.convolve(rng.uniform(-1, 1, len(tt)), np.ones(7) / 7, mode="same")
            add(t0, (ns * 0.7 + np.sin(2 * np.pi * 88 * tt) * 0.6) * np.exp(-tt * 28) * np.minimum(1, tt / 0.005) * (g or 0.22))
    pico = float(np.max(np.abs(buf))) or 1e-6
    return buf * (0.85 / pico)


def mixar(narracao: Path, duracao: float, cues: list[dict], destino: Path, vol_bed: float = 0.36) -> Path:
    destino = Path(destino)
    bed = destino.with_name(destino.stem + "_bed.wav")
    pcm = (np.clip(_bed(duracao, cues), -1, 1) * 32767).astype("<i2")
    with wave.open(str(bed), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    fc = (f"[0:a]aresample={SR},volume=1.18,apad=whole_dur={duracao:.2f}[vo];"
          f"[1:a]highpass=f=32,lowpass=f=9500,volume={vol_bed}[bed];"
          "[vo][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[out]")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(narracao), "-i", str(bed), "-filter_complex", fc,
                        "-map", "[out]", "-ar", str(SR), "-ac", "2", "-t", f"{duracao:.3f}", str(destino)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg falhou na mixagem: " + r.stderr[-400:])
    return destino
