"""audio.py - trilha Zack Style: cama leve e curiosa (pluck + pad, tom maior) 22 dB abaixo da voz, chicote (whoosh) em cada corte
e efeitos de cena (baque, tremor, ding, pop, agua). Tudo gerado em NumPy, $0, nada para licenciar.
Porta do sound.py da skill explainer3d-reel para o formato de cues da Fabrica."""
from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 44100


def _hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def _pluck(f, n):
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 18) + 0.15 * np.sin(2 * np.pi * 2 * f * t)
    return x * _env(n, 0.004, 0.28)


def _pad(freqs, n):
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 1.003 * t) for f in freqs)
    a = np.minimum(1, t / 0.6) * np.minimum(1, (n / SR - t) / 0.6)
    return x * a / len(freqs)


def _bed(dur: float, bpm: float = 96, seed: int = 3) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR) + SR
    out = np.zeros(n)
    beat = 60 / bpm
    bar = 4 * beat
    chords = [[53, 57, 60, 64], [50, 53, 57, 60], [46, 50, 53, 57], [48, 52, 55, 58]]     # I - vi - IV - V em Fa maior
    scale = [65, 67, 69, 72, 74, 77, 79, 81]
    for b in range(int(dur / bar) + 2):
        s = int(b * bar * SR)
        ch = chords[b % 4]
        m = min(int(bar * SR), n - s)
        if m <= 0:
            break
        out[s:s + m] += 0.22 * _pad([_hz(x) for x in ch], m)
        out[s:s + m] += 0.10 * _pad([_hz(ch[0] - 12)], m)
        pat = [0, None, 2, 4, None, 3, 2, None] if b % 2 == 0 else [4, None, 3, 2, None, 1, 2, None]
        for k, step in enumerate(pat):
            if step is None or rng.random() < 0.12:
                continue
            p = int((b * bar + k * beat / 2) * SR)
            note = scale[(step + (b % 4)) % len(scale)]
            L = min(int(0.6 * SR), n - p)
            if L > 0:
                out[p:p + L] += 0.18 * _pluck(_hz(note), L)
        for k in range(8):
            p = int((b * bar + k * beat / 2 + beat / 4) * SR)
            L = min(int(0.05 * SR), n - p)
            if L > 0:
                out[p:p + L] += 0.025 * rng.standard_normal(L) * _env(L, 0.002, 0.015)
    return out[:int(dur * SR)]


def _whoosh(n, seed):
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= np.exp(-((np.log(f + 1) - np.log(1800)) ** 2) / 1.2)
    y = np.fft.irfft(X, n)
    t = np.linspace(0, 1, n)
    return y / (np.abs(y).max() + 1e-9) * np.sin(np.pi * t) ** 2 * (0.6 + 0.4 * t)


def _fx(typ, c, rng):
    """devolve (amostras mono) de um efeito."""
    g = c.get("gain")
    if typ == "whoosh":
        return _whoosh(int(0.34 * SR), int(c["t"] * 1000) % 9973) * 0.5 * (g or 0.5)
    if typ == "thud":
        tt = np.arange(int(0.5 * SR)) / SR
        ph = np.cumsum(2 * np.pi * (45 + 85 * np.exp(-tt * 14)) / SR)
        return (np.sin(ph) * np.exp(-tt * 9) + rng.uniform(-1, 1, len(tt)) * np.exp(-tt * 40) * 0.25) * (g or 0.5)
    if typ == "boom":
        tt = np.arange(int(1.2 * SR)) / SR
        ph = np.cumsum(2 * np.pi * (38 + 54 * np.exp(-tt * 4.5)) / SR)
        return np.sin(ph) * np.exp(-tt * 2.8) * np.minimum(1, tt / 0.01) * (g or 0.4)
    if typ == "rumble":
        d = float(c.get("dur", 1.4))
        tt = np.arange(int(d * SR)) / SR
        ns = np.convolve(rng.uniform(-1, 1, len(tt)), np.ones(60) / 60, mode="same")
        return ns * 4 * np.minimum(1, tt / 0.1) * np.minimum(1, (d - tt) / 0.3) * (g or 0.4) * (0.7 + 0.3 * np.sin(tt * 38))
    if typ == "ding":
        tt = np.arange(int(0.7 * SR)) / SR
        return (np.sin(2 * np.pi * 1318.5 * tt) + 0.3 * np.sin(2 * np.pi * 2637 * tt)) * np.exp(-tt * 7) * np.minimum(1, tt / 0.004) * (g or 0.25)
    if typ == "pop":
        tt = np.arange(int(0.18 * SR)) / SR
        return np.sin(2 * np.pi * (260 + 520 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 24) * (g or 0.3)
    if typ == "splash":
        d = float(c.get("dur", 1.6))
        tt = np.arange(int(d * SR)) / SR
        ns = rng.uniform(-1, 1, len(tt))
        ns = ns - np.convolve(ns, np.ones(8) / 8, mode="same")          # passa-altas simples: som de agua
        return ns * np.minimum(1, tt / 0.15) * np.minimum(1, (d - tt) / 0.5) * 0.5 * (g or 0.3)
    return None


def mixar(narracao: Path, duracao: float, cues: list[dict], destino: Path, bed_db: float = -24.0) -> Path:
    destino = Path(destino)
    n = int(duracao * SR)
    rng = np.random.default_rng(11)
    bed = _bed(duracao)
    bed = bed / (np.abs(bed).max() + 1e-9) * (10 ** (bed_db / 20))
    fade = np.minimum(1, np.arange(n) / (0.4 * SR)) * np.minimum(1, (n - np.arange(n)) / (1.2 * SR))
    mix = np.zeros(n)
    mix[:min(n, len(bed))] += (bed * fade[:len(bed)])[:n]
    for c in cues:
        fx = _fx(c.get("type"), c, rng)
        if fx is None:
            continue
        p = int(float(c["t"]) * SR)
        if p < 0 or p >= n:
            continue
        L = min(len(fx), n - p)
        mix[p:p + L] += fx[:L] * 0.35
    fx_path = destino.with_name(destino.stem + "_bed.wav")
    pcm = (np.clip(mix, -1, 1) * 32767).astype("<i2")
    with wave.open(str(fx_path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    fc = (f"[0:a]aresample={SR},volume=1.15,apad=whole_dur={duracao:.2f}[vo];[1:a]aresample={SR}[bed];"
          "[vo][bed]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[out]")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(narracao), "-i", str(fx_path), "-filter_complex", fc,
                        "-map", "[out]", "-ar", str(SR), "-ac", "2", "-t", f"{duracao:.3f}", str(destino)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg falhou na mixagem: " + r.stderr[-400:])
    return destino
