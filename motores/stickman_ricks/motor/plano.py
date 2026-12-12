"""Compila direção + tempos das palavras em estado POR FRAME (câmera, foco, personagens, objetos, efeitos)."""
from __future__ import annotations
import hashlib, json, math

FPS, XF, ASPECTO = 30, 8, 0.5625
ENQ = {"close": (.58, 34), "medio": (.92, 40), "aberto": (1.65, 50), "conjunto": (1.1, 44), "macro": (.5, 32),
       "seguir": (1.0, 42), "revelar": (.95, 40), "orbita": (1.05, 42), "subir": (.75, 38), "chicote": (.9, 40)}


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(t): t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10)
def easeout(t): return 1 - (1 - clamp(t)) ** 3
def lerp(a, b, t): return a + (b - a) * t
def lerp3(a, b, t): return [lerp(x, y, t) for x, y in zip(a, b)]
def q(x, passo=.02): return round(round(x / passo) * passo, 3)
def semente(s): return int(hashlib.sha1(s.encode()).hexdigest()[:6], 16)


def aparencia(e):
    o = {"outfit": e["roupa"], "top": e["cor"], "pants": e["calca"], "shoes": "#29232a", "kid": e["crianca"]}
    if e["chapeu"]: o.update(hat=e["chapeu"], hatCol=e["cor_chapeu"])
    if e["cabelo"]: o.update(hairStyle=e["cabelo"], hair=e["cor_cabelo"])
    for k, n in (("barba", "beard"), ("bigode", "moustache"), ("gravata", "tie"), ("oculos", "glasses")):
        if e[k]: o[n] = e[k]
    return o


def frame_da_palavra(palavras, i):
    return int(round(palavras[min(i, len(palavras) - 1)]["t0"] * FPS))


def dividir(planos, palavras, total):
    """Garante composição nova a cada ~2,2 s: plano longo vira dois enquadramentos da mesma ação."""
    outro = {"aberto": "close", "conjunto": "close", "close": "orbita", "medio": "close", "macro": "revelar",
             "seguir": "close", "revelar": "orbita", "orbita": "macro", "subir": "aberto", "chicote": "close"}
    lista = []
    for p in planos:
        a = 0 if not lista else max(lista[-1]["a"] + 12, frame_da_palavra(palavras, p["palavra"]) - 2)
        if a < total - 12:
            lista.append(dict(p, a=a))
    i = 0
    while i < len(lista):
        b = lista[i + 1]["a"] if i + 1 < len(lista) else total
        if b - lista[i]["a"] > 75:
            m = (lista[i]["a"] + b) // 2
            lista.insert(i + 1, dict(lista[i], a=m, camera=outro[lista[i]["camera"]], continuacao=True))
        else:
            i += 1
    for i, p in enumerate(lista):
        p["b"] = (lista[i + 1]["a"] if i + 1 < len(lista) else total) - 1
        p["sid"] = f"s{i + 1:03d}"
        p.setdefault("base_a", lista[i - 1].get("base_a", p["a"]) if p.get("continuacao") else p["a"])
    for i, p in enumerate(lista):          # fim da ação original (para caminhadas contínuas)
        j = i
        while j + 1 < len(lista) and lista[j + 1].get("continuacao"): j += 1
        p["base_b"] = lista[j]["b"]
    return lista


def separar(atores):
    ordem = sorted(atores, key=lambda a: a["x"])
    for a, b in zip(ordem, ordem[1:]):
        if b["x"] - a["x"] < .55 and abs(a["z"] - b["z"]) < .5:
            b["x"] = a["x"] + .6
    if len(ordem) > 1:
        sobra = (ordem[0]["x"] + ordem[-1]["x"]) / 2
        if abs(sobra) > .3:
            for a in ordem:
                a["x"] -= sobra
                if a.get("anda_para"): a["anda_para"] = [a["anda_para"][0] - sobra, a["anda_para"][1]]


def compilar(direcao, palavras, duracao_s):
    biblia = direcao["biblia"]
    total = int(round(duracao_s * FPS))
    elenco = {e["id"]: e for e in biblia["elenco"]}
    cens = {c["id"]: (i, c) for i, c in enumerate(biblia["cenarios"])}
    planos = dividir(direcao["planos"], palavras, total)
    shots, quadros, objetos, efeitos = [], {}, {}, {}
    for n, p in enumerate(planos):
        sid, a, b = p["sid"], p["a"], p["b"]
        ic, cen = cens[p["cenario"]]
        sx = ic * 60
        atores = [dict(x) for x in p["atores"]]
        separar(atores)
        fw = lambda w: frame_da_palavra(palavras, w)

        def estado_ator(at, f):
            e = elenco[at["id"]]; sem = semente(at["id"])
            x, z, passo = at["x"], at["z"], None
            if at["entra"]:
                t = (f - p["base_a"]) / 24
                x = lerp(at["x"] + (-1.7 if at["entra"] == "esquerda" else 1.7), at["x"], clamp(t))
                if t < 1: passo = q((f / 14) % 1)
            if at["anda_para"]:
                t = clamp((f - p["base_a"]) / max(12, p["base_b"] - p["base_a"]))
                x, z = lerp(at["x"], at["anda_para"][0], t), lerp(at["z"], at["anda_para"][1], t)
                if 0 < t < 1: passo = q((f / 14) % 1)
            expr, esq, dire, pulo = at["expr"], at["esq"], at["dir"], 0.0
            for m in sorted(p["mudancas"], key=lambda m: m["na_palavra"]):
                f0 = fw(m["na_palavra"])
                if m["ator"] != at["id"] or f < f0: continue
                t = q(smooth((f - f0 + 1) / 6))
                if m["expr"]:
                    expr = m["expr"]
                    if expr in ("shock", "laugh") and f - f0 < 9: pulo = .07 * math.sin(math.pi * (f - f0) / 9)
                for lado, novo in (("esq", m["esq"]), ("dir", m["dir"])):
                    if not novo: continue
                    ant = esq if lado == "esq" else dire
                    ant = ant["b"] if isinstance(ant, dict) else ant
                    val = novo if t >= 1 or novo == ant else {"a": ant, "b": novo, "t": t}
                    if lado == "esq": esq = val
                    else: dire = val
            per = 38 + (sem * 17) % 31; ph = (f + sem * 13) % per
            olhar = [0, 0, .5, -.4, 0, .25][((f + sem) // 23) % 6]
            op = {"expr": expr, "L": esq, "R": dire, "look": olhar, "blink": 1 if ph < 4 else 0,
                  "headTilt": q(1.8 * math.sin((f + sem % 90) * .07) + (4 if expr == "think" else 0), .5),
                  "pose": "sit" if at["sentado"] else "stand"}
            if at["na_mao"]: op["propR"] = at["na_mao"]
            if passo is not None: op["walk"] = passo
            if at["falando"]: op["talk"] = [.9, .3, .8, .2][(f // 4) % 4]
            y = (.55 if at["sentado"] else 0) + pulo + .006 * math.sin((f + sem % 50) * .11)
            return {"who": at["id"], "o": aparencia(e), "op": op, "x": round(sx + x, 3), "y": round(y, 3), "z": round(z, 3), "s": 1}

        def altura_rosto(at):
            if at["sentado"]: return 1.4
            return 1.19 if elenco[at["id"]]["crianca"] else 1.59

        # ---- alvo da câmera
        foco_at = next((x for x in atores if x["id"] == p["foco"]), None)
        foco_ob = next((x for x in p["objetos"] if x["id"] == p["foco"]), None)
        cam = p["camera"]
        if cam == "macro" and not foco_ob: foco_ob = p["objetos"][0] if p["objetos"] else None
        if cam == "macro" and not foco_ob: cam = "close"
        if not foco_at and not foco_ob:
            foco_at = atores[0] if atores else None
            foco_ob = None if foco_at else p["objetos"][0]
        hw, fov = ENQ[cam]
        if cam in ("conjunto", "aberto") and atores:
            xs = [x["x"] for x in atores] + [x["x"] for x in p["objetos"]]
            cx = (min(xs) + max(xs)) / 2
            hw = max(hw, (max(xs) - min(xs)) / 2 + .5)
            alvo = [cx, 1.3, sum(x["z"] for x in atores) / len(atores)]
        elif foco_ob and not (foco_at and p["foco"] == foco_at["id"]):
            alvo = [foco_ob["x"], max(.35, foco_ob["y"] + .35 * foco_ob["escala"]), foco_ob["z"]]
            hw = max(hw, .5 * foco_ob["escala"])
        else:
            h = altura_rosto(foco_at)
            alvo = [foco_at["x"], h - (0 if cam == "close" else .22), foco_at["z"]]
            if cam == "medio" and len(atores) > 1:
                alvo[0] = lerp(alvo[0], sum(x["x"] for x in atores) / len(atores), .5); hw = 1.05
        lado = 1 if n % 2 else -1
        dist = hw / (math.tan(math.radians(fov) / 2) * ASPECTO)
        tremores = [fw(e["na_palavra"]) for e in p["efeitos"] if e["tipo"] in ("impacto", "tremor")]

        def camera(f):
            T = max(1, b - a)
            u = (f - a) / T
            entrada = easeout((f - a + XF) / (14 + XF))          # chegada rápida
            yaw = lado * (lerp(16, 4, entrada) - 7 * u)
            d = dist * lerp(1.22, 1.0, entrada) * (1 - .07 * u)
            look = list(alvo)
            if cam == "chicote": yaw = lado * (lerp(48, 3, easeout((f - a + 4) / 11)) - 5 * u)
            if cam == "orbita": yaw = lado * lerp(24, -16, smooth(u))
            if cam == "revelar": d = dist * lerp(.55, 1.12, easeout(u * 1.4)); look[1] = lerp(alvo[1] - .35, alvo[1], easeout(u * 1.4))
            if cam == "subir": look[1] = lerp(alvo[1] - .8, alvo[1], easeout(u * 1.8)); d *= lerp(.85, 1.0, u)
            if cam == "seguir" and foco_at: look[0] = estado_ator(foco_at, int(clamp(f, a, b)))["x"] - sx
            y = look[1] + (.55 if cam in ("aberto", "conjunto") else .12) + (.35 if cam == "macro" else 0)
            pos = [look[0] + d * math.sin(math.radians(yaw)), y, look[2] + d * math.cos(math.radians(yaw))]
            if cen["tipo"] == "interior": pos = [clamp(pos[0], -4.6, 4.6), clamp(pos[1], .35, 4.1), pos[2]]
            pos[0] += .012 * math.sin(f * .31); pos[1] += .01 * math.sin(f * .23 + 1)
            roll = lado * lerp(2.4, -1.2, u)
            for t0 in tremores:
                k = f - t0
                if 0 <= k < 9:
                    s = (-1 if k % 2 else 1) * (1 - k / 9); look[1] += s * .09; roll += s * 2.5
            return ({"pos": [round(pos[0] + sx, 4), round(pos[1], 4), round(pos[2], 4)], "look": [round(look[0] + sx, 4), round(look[1], 4), round(look[2], 4)],
                     "fov": fov, "roll": round(roll, 3)},
                    {"focus": round(math.dist(pos, look), 3), "cinf": 8 if cam in ("close", "macro") else 3})

        shots.append({"id": sid, "a": a, "b": b, "set": sid})
        quadros[sid] = {}
        for f in range(max(0, a - XF), b + 1):
            c, d = camera(f)
            quadros[sid][f] = {"cam": c, "dof": d, "actors": [estado_ator(x, f) for x in atores]}
        objetos[sid] = []
        for o in p["objetos"]:
            dono = next((x for x in atores if x["id"] == o["segurado_por"]), None)
            item = dict(o, f0=fw(o["na_palavra"]), a=p["base_a"], b=p["base_b"])
            if dono:
                item["trilha"] = {f: [estado_ator(dono, f)["x"] - sx + .32, .85, estado_ator(dono, f)["z"] + .16] for f in quadros[sid]}
            objetos[sid].append(item)
        efeitos[sid] = []
        for e in p["efeitos"]:
            at = next((x for x in atores if x["id"] == e["em"]), None)
            ob = next((x for x in p["objetos"] if x["id"] == e["em"]), None)
            em = [at["x"], altura_rosto(at), at["z"]] if at else [ob["x"], ob["y"] + .3, ob["z"]] if ob else [alvo[0], 1.5, alvo[2]]
            efeitos[sid].append({"tipo": e["tipo"], "f0": fw(e["na_palavra"]), "em": em})
    return {"total": total, "xf": XF, "shots": shots, "quadros": quadros, "objetos": objetos, "efeitos": efeitos,
            "cenario_de": {p["sid"]: p["cenario"] for p in planos}, "biblia": biblia}
