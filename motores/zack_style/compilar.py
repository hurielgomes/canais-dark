"""compilar.py - junta spec normalizado + duracoes da voz + tempo das palavras => spec.json do runtime + legendas + cues de audio.

Cada corte dura EXATAMENTE o audio da sua cena. Cada elemento com `gatilho` entra/age no segundo exato da palavra falada.
"""
from __future__ import annotations

import math
import re

from . import spec as S
from motores.fern_3d.compilar import achar_tempo

FRACOS = set("a o as os um uma uns umas de do da dos das em no na nos nas e que para pra por com seu sua seus suas ao aos à às como mas se meu minha "
             "ou ele ela eles elas isso esse essa este esta nem já só mais tão muito sobre entre até sem sob".split())
ENTRADAS_CUE = {"cai": "thud", "desce": "thud", "treme": "rumble", "destaca": "ding", "estoura": "pop", "cresce": "pop", "sobe": "rumble"}


def _hex(v):
    return S.cor_hex(v, None)


def _resolver_cores(e: dict) -> dict:
    e = dict(e)
    for k in ("cor", "cor2", "cor_telhado"):
        if e.get(k):
            e[k] = _hex(e[k]) or None
            if e[k] is None:
                e.pop(k)
    if isinstance(e.get("look"), dict):
        lk = dict(e["look"])
        for k in ("camisa", "calca", "cabelo", "capacete", "chapeu"):
            if lk.get(k):
                lk[k] = _hex(lk[k]) or None
                if lk[k] is None:
                    lk.pop(k)
        e["look"] = lk
    return e


# ------------------------------------------------------------------------------------------------------ legendas
def _txt(part):
    return " ".join(w["p"] for w in part)


def _dividir(frase: list[dict], max_chars: int) -> list[list[dict]]:
    """partes equilibradas; evita terminar em palavra fraca e partes de uma palavra so."""
    from itertools import combinations
    n = len(frase)
    k = max(1, math.ceil(len(_txt(frase)) / max_chars))
    if k == 1 or n < 2 * k:
        return [frase] if k == 1 or n < 4 else [frase[: n // 2], frase[n // 2:]]
    melhor = None
    for cuts in combinations(range(1, n), k - 1):
        partes = [frase[a:b] for a, b in zip((0,) + cuts, cuts + (n,))]
        score = max(len(_txt(p)) for p in partes)
        score += sum(18 for p in partes[:-1] if S.sem_acento(p[-1]["p"]).lower().strip(',.!?"“”') in {S.sem_acento(x) for x in FRACOS})
        score += sum(25 for p in partes if len(p) == 1)
        if melhor is None or score < melhor[0]:
            melhor = (score, partes)
    return melhor[1]


def legendas(palavras: list[dict], max_chars: int = 26, cauda: float = 0.5) -> list[dict]:
    frases, cur = [], []
    for w in palavras:
        cur.append(w)
        if w["p"].rstrip("\"'”’")[-1:] in ",.?!:;…":
            frases.append(cur)
            cur = []
    if cur:
        frases.append(cur)
    out = []
    for fr in frases:
        out += _dividir(fr, max_chars)
    juntos, lead = [], []
    for i, c in enumerate(out):          # palavra de ligacao sozinha ("Então,") gruda na batida seguinte
        c = lead + c
        lead = []
        if len(c) == 1 and c[0]["p"].endswith(",") and i + 1 < len(out):
            lead = c
            continue
        juntos.append(c)
    fund = []
    for c in juntos:                     # palavra solta gruda na anterior quando cabe
        if len(c) == 1 and fund and len(_txt(fund[-1] + c)) <= max_chars + 6 and fund[-1][-1]["p"].rstrip("\"”")[-1:] not in ".?!":
            fund[-1] = fund[-1] + c
        else:
            fund.append(c)
    beats = []
    for k, c in enumerate(fund):
        fim = fund[k + 1][0]["t0"] if k + 1 < len(fund) else c[-1]["t1"] + cauda
        beats.append({"texto": _txt(c), "t0": round(c[0]["t0"], 3), "t1": round(fim, 3)})
    return beats


# ------------------------------------------------------------------------------------------------------ compilacao
def compilar(spec: dict, duracoes: list[float], palavras_cena: list[list[dict]], W: int, H: int, fps: int = 30,
             cta: dict | None = None, cauda_final: float = 0.5) -> tuple[dict, list[dict]]:
    cenas_in = spec["cenas"]
    if len(duracoes) != len(cenas_in):
        raise ValueError("numero de audios diferente do numero de cenas")
    cenas, cues, pal_abs = [], [], []
    t = 0.0
    n = len(cenas_in)
    for i, (c, d) in enumerate(zip(cenas_in, duracoes)):
        extra = cauda_final if i == n - 1 else 0.0
        t0, t1 = t, t + float(d) + extra
        pa = [{"p": w["p"], "t0": round(t0 + w["t0"], 3), "t1": round(t0 + w["t1"], 3)} for w in (palavras_cena[i] if i < len(palavras_cena) else [])]
        pal_abs += pa
        o = {k: v for k, v in c.items() if k != "narracao"}
        o.update({"i": i, "t0": round(t0, 3), "t1": round(t1, 3), "narracao": c["narracao"]})
        els, k_ent = [], 0
        for e in c["elementos"]:
            e = _resolver_cores(e)
            tg = achar_tempo(pa, e.get("gatilho")) if e.get("gatilho") else None
            if tg is None:
                if e.get("anim") in ("aparece", "cai", "desce", "cresce", "sobe", "entra_esq", "entra_dir") and k_ent > 0:
                    tg = t0 + 0.12 + 0.16 * k_ent            # entradas sem gatilho aparecem em sequencia, nao todas juntas
                if e.get("anim") in ("aparece", "cai", "desce", "cresce", "sobe", "entra_esq", "entra_dir"):
                    k_ent += 1
            if tg is not None:
                tg = round(min(max(tg, t0), t1 - 0.2), 3)
            e["t"] = tg
            ts = tg if tg is not None else t0
            cue = ENTRADAS_CUE.get(e.get("anim"))
            if cue == "thud":
                cues.append({"type": "thud", "t": round(ts + (e["dur"] * (0.78 if e["anim"] == "cai" else 0.96)), 3), "gain": 0.5})
            elif cue == "rumble":
                cues.append({"type": "rumble", "t": round(ts, 3), "dur": min(2.2, e["dur"] + 0.4), "gain": 0.4})
            elif cue == "ding":
                cues.append({"type": "ding", "t": round(ts, 3), "gain": 0.3})
            elif cue == "pop":
                cues.append({"type": "pop", "t": round(ts, 3), "gain": 0.32})
            if e.get("tipo") == "raio":
                cues.append({"type": "boom", "t": round(ts, 3), "gain": 0.5})
            if e.get("tipo") == "agua" and e.get("anim") == "enche":
                cues.append({"type": "splash", "t": round(ts, 3), "dur": min(2.6, e["dur"]), "gain": 0.3})
            els.append(e)
        o["elementos"] = els
        if i > 0:
            cues.append({"type": "whoosh", "t": round(t0 - 0.2, 3), "gain": 0.5})     # o chicote de camera de cada corte
        cenas.append(o)
        t = t1
    max_chars = 26 if H > W else 40
    leg = legendas(pal_abs, max_chars=max_chars)
    out = {"W": W, "H": H, "fps": fps, "duracao": round(t, 3), "titulo": spec.get("titulo", ""), "cenas": cenas, "palavras": pal_abs, "legendas": leg}
    if cta and cta.get("texto"):
        out["cta"] = {"texto": str(cta["texto"])[:42], "t0": round(max(0.0, t - float(cta.get("segundos", 3.5))), 3)}
    return out, cues
