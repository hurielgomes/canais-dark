"""compilar.py - junta spec normalizado + duracoes da voz + tempo das palavras => spec.json do runtime + cues de audio.

Cada cena dura EXATAMENTE o audio da sua frase (nenhum tempo e chutado): `gatilho` -> palavra -> segundo absoluto.
Regra de ouro herdada do material do Zeshan: as palavras sao o relogio.
"""
from __future__ import annotations

import re

from . import spec as S


def _n(p: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", S.sem_acento(p).lower())


def achar_tempo(palavras: list[dict], gatilho: str, fim: bool = False):
    """palavras: [{p,t0,t1}] absolutos. Devolve t0 (ou t1 se fim) da 1a ocorrencia do gatilho, ou None."""
    toks = [_n(x) for x in str(gatilho or "").split() if _n(x)]
    if not toks or not palavras:
        return None
    ws = [_n(w["p"]) for w in palavras]
    for i in range(len(ws) - len(toks) + 1):
        if ws[i:i + len(toks)] == toks:
            w = palavras[i + len(toks) - 1] if fim else palavras[i]
            return w["t1"] if fim else w["t0"]
    for i, w in enumerate(ws):  # 1a palavra / prefixo de 4 letras (flexao: esquerda/esquerdas)
        if toks[0] and (w == toks[0] or (len(toks[0]) >= 4 and w[:4] == toks[0][:4])):
            return palavras[i]["t1"] if fim else palavras[i]["t0"]
    return None


def _distribuir(itens: list[dict], t0: float, t1: float, a: float, b: float):
    """define item['t'] por gatilho; os que falharem ficam espalhados em ordem crescente entre a e b da duracao."""
    d = t1 - t0
    n = len(itens)
    ultimo = t0 + a * d - 0.01
    for k, it in enumerate(itens):
        t = it.pop("_t", None)
        padrao = t0 + (a + (b - a) * (k / max(1, n - 1))) * d if n > 1 else t0 + a * d
        if t is None or t < ultimo + 0.2:
            t = max(padrao, ultimo + 0.35)
        t = min(t, t1 - 0.45)
        it["t"] = round(t, 3)
        ultimo = t


def compilar(spec: dict, duracoes: list[float], palavras_cena: list[list[dict]], W: int, H: int, fps: int = 30,
             legendas: bool = False, cauda_final: float = 1.4) -> tuple[dict, list[dict]]:
    cenas_in = spec["cenas"]
    if len(duracoes) != len(cenas_in):
        raise ValueError("numero de audios diferente do numero de cenas")
    cenas, cues, palavras_abs = [], [], []
    t = 0.0
    for i, (c, d) in enumerate(zip(cenas_in, duracoes)):
        extra = cauda_final if i == len(cenas_in) - 1 else 0.0
        t0, t1 = t, t + float(d) + extra
        voz1 = t + float(d)
        pa = [{"p": w["p"], "t0": round(t0 + w["t0"], 3), "t1": round(t0 + w["t1"], 3)} for w in (palavras_cena[i] if i < len(palavras_cena) else [])]
        palavras_abs += pa
        o = {k: v for k, v in c.items() if k != "narracao"}
        o.update({"i": i, "t0": round(t0, 3), "t1": round(t1, 3), "dur": round(t1 - t0, 3), "narracao": c["narracao"]})
        tipo = c["tipo"]
        if tipo == "premissa":
            tg = achar_tempo(pa, c.get("gatilho") or "") or achar_tempo(pa, "cidade")
            o["t_regra"] = round(min(max(tg if tg is not None else t0 + 0.7, t0 + 0.3), t0 + 1.6), 3)
            cues.append({"type": "stamp", "t": o["t_regra"], "gain": 0.5})
        elif tipo == "missao":
            cues.append({"type": "pop", "t": round(t0 + 0.35, 3), "gain": 0.3})
        elif tipo == "degrau":
            objs = [dict(x) for x in (c.get("objetos") or [])]
            for x in objs:
                x["_t"] = achar_tempo(pa, x.get("gatilho"))
            _distribuir(objs, t0, voz1, 0.16, 0.58)
            o["objetos"] = objs
            for x in objs:
                if x["tipo"] in ("placa", "arco", "outdoor", "semaforo"):
                    cues.append({"type": "thud", "t": round(x["t"] + 0.42, 3), "gain": 0.5})
                else:
                    cues.append({"type": "pop", "t": round(x["t"] + 0.02, 3), "gain": 0.55})
            ult = objs[-1]["t"] if objs else t0 + 0.3
            if c.get("reacao") and c["reacao"] != "nenhuma":
                tr = achar_tempo(pa, c.get("gatilho_reacao"))
                o["t_reacao"] = round(min(max(tr if tr is not None else ult + 0.35, t0 + 0.25), t1 - 0.6), 3)
                cues.append({"type": "boing" if c["reacao"] in ("susto", "alegria") else "huh", "t": o["t_reacao"], "gain": 0.3})
            if c.get("quebra"):
                o["t_quebra"] = round(ult + 0.4, 3)
                cues.append({"type": "sting", "t": o["t_quebra"], "gain": 0.28})
            if c.get("rotulo_tempo"):
                o["t_tempo"] = round(t0 + 0.12, 3)
                cues.append({"type": "whoosh", "t": o["t_tempo"], "gain": 0.4})
        elif tipo == "chegada":
            cues.append({"type": "pop", "t": round(t0 + 0.6 * float(d), 3), "gain": 0.4})
        elif tipo == "punchline":
            tv = achar_tempo(pa, c.get("gatilho"), fim=True)
            o["t_virada"] = round(min(max(tv if tv is not None else t0 + 0.55 * float(d), t0 + 0.5), voz1 - 0.2), 3)
            o["t_final"] = round(min(o["t_virada"] + 0.55, t1 - 0.5), 3)
            objs = [dict(x) for x in c.get("objetos") or []]
            for x in objs:
                x["_t"] = achar_tempo(pa, x.get("gatilho"))
            if objs:
                _distribuir(objs, t0, voz1, 0.1, 0.4)
            o["objetos"] = objs
            cues.append({"type": "sting", "t": o["t_virada"], "gain": 0.7})
            if c.get("rotulo_tempo"):
                o["t_tempo"] = round(t0 + 0.12, 3)
        cenas.append(o)
        t = t1
    out = {"W": W, "H": H, "fps": fps, "duracao": round(t, 3), "legendas": bool(legendas), "titulo": spec.get("titulo", ""),
           "regra": spec["regra"], "cidade": spec["cidade"], "caminhante": spec["caminhante"], "destino": spec["destino"],
           "cor_regra": spec.get("cor_regra", "coral"), "aviso": spec.get("aviso", "uma cidade inventada"),
           "cenas": cenas, "palavras": palavras_abs}
    return out, cues
