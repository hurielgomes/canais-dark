"""compilar.py - junta spec normalizado + duracoes da voz + tempo das palavras => spec.json do runtime + cues de audio.

Cada corte dura EXATAMENTE o audio da sua cena (nenhum tempo e chutado): `gatilho` -> palavra -> segundo absoluto.
"""
from __future__ import annotations

import re

from . import spec as S


def _n(p: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", S.sem_acento(p).lower())


def achar_tempo(palavras: list[dict], gatilho: str, fim: bool = False):
    """palavras: [{p,t0,t1}] absolutos. Devolve o t0 (ou t1 se fim) da 1a ocorrencia do gatilho, ou None."""
    toks = [_n(x) for x in str(gatilho or "").split() if _n(x)]
    if not toks or not palavras:
        return None
    ws = [_n(w["p"]) for w in palavras]
    for i in range(len(ws) - len(toks) + 1):
        if ws[i:i + len(toks)] == toks:
            w = palavras[i + len(toks) - 1] if fim else palavras[i]
            return w["t1"] if fim else w["t0"]
    for i, w in enumerate(ws):  # 1a palavra / prefixo de 4 letras (flexao: roubo/roubou)
        if toks[0] and (w == toks[0] or (len(toks[0]) >= 4 and w[:4] == toks[0][:4])):
            return palavras[i]["t1"] if fim else palavras[i]["t0"]
    return None


def _distribuir(itens: list[dict], t0: float, t1: float, a=0.14, b=0.64, campo="gatilho"):
    """define item['t'] por gatilho; os que falharem ficam espalhados em ordem crescente entre a e b da duracao."""
    d = t1 - t0
    n = len(itens)
    ultimo = t0 + a * d - 0.01
    for k, it in enumerate(itens):
        t = it.get("_t")
        padrao = t0 + (a + (b - a) * (k / max(1, n - 1 if n > 1 else 1))) * d if n > 1 else t0 + a * d
        if t is None or t < ultimo + 0.15:
            t = max(padrao, ultimo + 0.2)
        t = min(t, t1 - 0.35)
        it["t"] = round(t, 3)
        ultimo = t
        it.pop("_t", None)


def compilar(spec: dict, duracoes: list[float], palavras_cena: list[list[dict]], W: int, H: int, fps: int = 30,
             legendas: bool = False, cauda_final: float = 0.0) -> tuple[dict, list[dict]]:
    cenas_in = spec["cenas"]
    if len(duracoes) != len(cenas_in):
        raise ValueError("numero de audios diferente do numero de cenas")
    cenas, cues, palavras_abs = [], [], []
    t = 0.0
    ultimo_sat = None   # satelite mais recente: serve de imagem de reserva para cartoes/fotos sem foto
    for i, (c, d) in enumerate(zip(cenas_in, duracoes)):
        extra = cauda_final if (i == len(cenas_in) - 1 and c["tipo"] == "assinatura") else 0.0
        t0, t1 = t, t + float(d) + extra
        pa = [{"p": w["p"], "t0": round(t0 + w["t0"], 3), "t1": round(t0 + w["t1"], 3)} for w in (palavras_cena[i] if i < len(palavras_cena) else [])]
        palavras_abs += pa
        o = {k: v for k, v in c.items() if k != "narracao"}
        o.update({"i": i, "t0": round(t0, 3), "t1": round(t1, 3), "dur": round(t1 - t0, 3), "narracao": c["narracao"]})
        tipo = c["tipo"]
        if tipo == "satelite":
            o["mapa_seed"] = 11 + i * 7
            if c.get("sat"):
                ultimo_sat = c["sat"]
        elif tipo == "pilula":
            cues.append({"type": "boom", "t": round(t0 + 0.02, 3), "gain": 0.36})
        elif tipo == "corte3d":
            cams = [dict(k) for k in c["camadas"]]
            for k in cams:
                k["_t"] = achar_tempo(pa, k.get("gatilho"))
            _distribuir(cams, t0, t1, 0.12, 0.6)
            o["camadas"] = cams
            for k in cams:
                f = {"laser": 1046.5, "radar": 659.25, "campo": 880.0, "contador": 784.0}.get(k["visual"], 880.0)
                cues.append({"type": "ping", "t": k["t"], "freq": f, "gain": 0.11})
                if k["visual"] == "campo":
                    cues.append({"type": "boom", "t": k["t"], "gain": 0.22})
                if k["visual"] == "contador":
                    cues += [{"type": "click", "t": round(k["t"] + j * 0.165, 3), "gain": 0.13} for j in range(11)]
        elif tipo == "colagem":
            cards = [dict(k) for k in c["cartoes"]]
            for k in cards:
                k["_t"] = achar_tempo(pa, k.get("gatilho"))
            _distribuir(cards, t0, t1, 0.05, 0.5)
            for k in cards:
                if not k.get("img") and ultimo_sat:
                    k["fb"] = ultimo_sat
            o["cartoes"] = cards
            cues += [{"type": "paper", "t": k["t"]} for k in cards]
            if c.get("sujeito"):
                sj = dict(c["sujeito"])
                ts = achar_tempo(pa, sj.get("gatilho"))
                sj["t"] = round(min(max(ts if ts is not None else t0 + 0.62 * (t1 - t0), cards[-1]["t"] + 0.3), t1 - 0.5), 3)
                o["sujeito"] = sj
                cues += [{"type": "paper", "t": sj["t"], "gain": 0.25}, {"type": "boom", "t": sj["t"], "gain": 0.26}]
        elif tipo == "foto":
            tg = achar_tempo(pa, c.get("gatilho"))
            o["t_leg"] = round(min(max(tg if tg is not None else t0 + 0.12 * (t1 - t0), t0 + 0.25), t1 - 0.6), 3)
            if not c.get("img") and ultimo_sat:
                o["fb"] = ultimo_sat
            cues.append({"type": "paper", "t": o["t_leg"], "gain": 0.2})
        elif tipo == "assinatura":
            cues += [{"type": "boom", "t": round(t0 + 0.05, 3), "gain": 0.3}, {"type": "ping", "t": round(t0 + 0.9, 3), "freq": 880.0, "gain": 0.1}]
        elif tipo == "pov":
            per = 0.56 if (t1 - t0) < 5 else min(0.8, 0.56 + ((t1 - t0) - 5) * 0.03)
            o["passo"] = round(per, 3)
            k, ts = 0, t0 + 0.25
            while ts < t1 - 0.2:
                cues.append({"type": "step", "t": round(ts, 3), "gain": 0.2})
                ts += per
        elif tipo == "nos":
            passos = [dict(k) for k in c["passos"]]
            for k in passos:
                k["_t"] = achar_tempo(pa, k.get("gatilho"))
            _distribuir(passos, t0, t1, 0.22, 0.72)
            o["passos"] = passos
            for k in passos:
                cues += [{"type": "click", "t": k["t"]}, {"type": "ping", "t": k["t"], "freq": 784.0 + 100 * passos.index(k)}]
        elif tipo == "estatistica":
            tv = achar_tempo(pa, c.get("gatilho"), fim=True)
            o["t_valor"] = round(min(max(tv if tv is not None else t0 + 0.7 * (t1 - t0), t0 + 1.0), t1 - 0.3), 3)
            cues.append({"type": "boom", "t": round(t0 + 0.05, 3), "gain": 0.46})
        cenas.append(o)
        t = t1
    out = {"W": W, "H": H, "fps": fps, "duracao": round(t, 3), "legendas": bool(legendas), "titulo": spec.get("titulo", ""),
           "cenas": cenas, "palavras": palavras_abs}
    return out, cues
