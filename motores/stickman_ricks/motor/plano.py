"""Compila direção + tempos das palavras em estado POR FRAME (câmera, foco, personagens, objetos, efeitos)."""
from __future__ import annotations
import hashlib, json, math

FPS, XF, ASPECTO = 30, 8, 0.5625
ENQ = {"close": (.58, 34), "medio": (.92, 40), "aberto": (1.65, 50), "conjunto": (1.1, 44), "macro": (.5, 32),
       "seguir": (1.0, 42), "revelar": (.95, 40), "orbita": (1.05, 42), "subir": (.75, 38), "chicote": (.9, 40)}


# Intensidade da câmera. "dinamica" = comportamento da v1 (mexe o tempo todo); "suave" = padrão; "calma" = quase parada.
#   z: zoom de entrada (1.22 = começa 22% mais longe)  yaw0/yaw1: ângulo de entrada -> repouso  ent: frames da entrada
#   dy: deriva de ângulo no plano  dd: deriva de distância  r0/r1: inclinação (roll) início/fim  mao: tremor de mão
#   chic/orb0/orb1: chicote e órbita  rev0/rev1: início/fim do "revelar"  tr: força do tremor de impacto
PERFIS = {
    "dinamica": dict(z=.22, yaw0=16, yaw1=4, ent=14, dy=7, dd=.07, r0=2.4, r1=-1.2, mao=.012, chic=48, orb0=24, orb1=-16, rev0=.55, rev1=1.12, tr=1.0),
    "suave":    dict(z=.09, yaw0=9, yaw1=4, ent=20, dy=2.5, dd=.03, r0=1.0, r1=-.4, mao=.005, chic=28, orb0=13, orb1=-7, rev0=.8, rev1=1.05, tr=.55),
    "calma":    dict(z=.04, yaw0=5, yaw1=3, ent=24, dy=1.0, dd=.012, r0=.4, r1=-.2, mao=.002, chic=16, orb0=7, orb1=-4, rev0=.9, rev1=1.02, tr=.3),
}


ACOES = {"pular_cima": (18, 0), "pular_esq": (20, -1), "pular_dir": (20, 1), "mergulho_esq": (26, -1), "mergulho_dir": (26, 1), "cair": (18, 0)}   # (quadros, sentido)


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(t): t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10)
def easeout(t): return 1 - (1 - clamp(t)) ** 3
def lerp(a, b, t): return a + (b - a) * t
def lerp3(a, b, t): return [lerp(x, y, t) for x, y in zip(a, b)]
def q(x, passo=.02): return round(round(x / passo) * passo, 3)
def semente(s): return int(hashlib.sha1(s.encode()).hexdigest()[:6], 16)


def objeto_tam(biblia, oid):
    o = next((x for x in biblia["objetos"] if x["id"] == oid), None)
    if not o: return .4
    ext = max(max(p["pos"][k] + p["tam"][k] / 2 for p in o["partes"]) - min(p["pos"][k] - p["tam"][k] / 2 for p in o["partes"]) for k in (0, 1))
    return max(.15, ext)


def aparencia(e):
    o = {"outfit": e["roupa"], "top": e["cor"], "pants": e["calca"], "shoes": "#29232a", "kid": e["crianca"]}
    if e["chapeu"]: o.update(hat=e["chapeu"], hatCol=e["cor_chapeu"])
    if e["cabelo"]: o.update(hairStyle=e["cabelo"], hair=e["cor_cabelo"])
    for k, n in (("barba", "beard"), ("bigode", "moustache"), ("gravata", "tie"), ("oculos", "glasses")):
        if e[k]: o[n] = e[k]
    return o


def frame_da_palavra(palavras, i):
    return int(round(palavras[min(i, len(palavras) - 1)]["t0"] * FPS))


import copy, re
from . import ancora as ANC

def ajustar_falas(planos, palavras, trechos, total):
    """O falante precisa estar na tela e em foco durante a própria fala (só ele mexe a boca)."""
    planos = [dict(p) for p in planos]
    falas = [t for t in trechos if t["tipo"] in ("fala", "pensamento") and t.get("quem")]
    cortes = falas + [t for t in trechos if t["tipo"] == "assinatura"]
    fw = lambda i: frame_da_palavra(palavras, i)
    for t in cortes:
        f0, f1 = int(t["t0"] * FPS), int(t["t1"] * FPS)
        j = max((k for k, p in enumerate(planos) if fw(p["palavra"]) <= f0), default=0)
        if f0 - fw(planos[j]["palavra"]) > 6 and t["i0"] > planos[j]["palavra"]:         # corte novo no início da fala
            c = copy.deepcopy(planos[j]); c.update(palavra=t["i0"], efeitos=[], mudancas=[], rotulo=None)
            for o in c["objetos"]: o["anim"] = "nenhum"
            for a in c["atores"]: a["entra"] = a["anda_para"] = None
            planos.insert(j + 1, c); j += 1
            resto = copy.deepcopy(planos[j - 1]); resto.update(palavra=min(t["i1"] + 1, len(palavras) - 1), efeitos=[], mudancas=[], rotulo=None)
            for o in resto["objetos"]: o["anim"] = "nenhum"
            for a in resto["atores"]: a["entra"] = a["anda_para"] = None
            prox = planos[j + 1]["palavra"] if j + 1 < len(planos) else 10 ** 9
            if resto["palavra"] < prox and fw(resto["palavra"]) - f1 < 40 and fw(resto["palavra"]) - f0 >= 0 and resto["palavra"] > t["i0"]:
                planos.insert(j + 1, resto)
    planos.sort(key=lambda p: p["palavra"])
    ded = []
    for p in planos:
        if not ded or p["palavra"] > ded[-1]["palavra"]: ded.append(p)
    planos = ded
    for k, p in enumerate(planos):
        a = fw(p["palavra"]); b = fw(planos[k + 1]["palavra"]) if k + 1 < len(planos) else total
        for t in falas:
            f0, f1 = int(t["t0"] * FPS), int(t["t1"] * FPS)
            ov = max(0, min(b, f1) - max(a, f0))
            if ov * 2 < max(1, f1 - f0) and not (ov > 12): continue
            if not any(x["id"] == t["quem"] for x in p["atores"]):
                livre = next((x for x in (-.45, .45, -.9, .9) if all(abs(x - o["x"]) > .5 for o in p["atores"])), .0)
                p["atores"] = p["atores"] + [{"id": t["quem"], "x": livre, "z": 0.0, "expr": "neutral", "esq": "hang", "dir": "hang", "na_mao": None,
                                            "anda_para": None, "entra": None, "sentado": False}]
            if p["camera"] in ("aberto", "conjunto", "macro", "revelar", "orbita", "subir", "chicote", "seguir"): p["camera"] = "medio"
            p["foco"] = t["quem"]
    return planos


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


def compilar(direcao, palavras, duracao_s, camera_perfil="suave", trechos=None):
    K = PERFIS.get(camera_perfil, PERFIS["suave"])
    biblia = direcao["biblia"]
    total = int(round(duracao_s * FPS))
    elenco = {e["id"]: e for e in biblia["elenco"]}
    cens = {c["id"]: (i, c) for i, c in enumerate(biblia["cenarios"])}
    trechos = trechos or []
    plan_in = ajustar_falas(direcao["planos"], palavras, trechos, total) if trechos else direcao["planos"]
    planos = dividir(plan_in, palavras, total)
    ANC.definir_autos(biblia)                                                  # cadeira, mesinha e pufe automáticos (nada flutua)
    ass_tr = next((t for t in trechos if t["tipo"] == "assinatura"), None)
    ass_f0 = int(ass_tr["t0"] * FPS) if ass_tr else None
    falas_por_ator = {}
    for t in trechos:
        if t.get("env") and t.get("quem"): falas_por_ator.setdefault(t["quem"], []).append(t)
    shots, quadros, objetos, efeitos = [], {}, {}, {}
    for n, p in enumerate(planos):
        sid, a, b = p["sid"], p["a"], p["b"]
        ic, cen = cens[p["cenario"]]
        p = ANC.preparar(p, cen, biblia)
        if cen.get("amplo") and not (ass_f0 is not None and p["a"] >= ass_f0 - 3):
            fala_ov = any(max(0, min(p["b"], int(t["t1"] * FPS)) - max(p["a"], int(t["t0"] * FPS))) > 12 for t in trechos if t["tipo"] in ("fala", "pensamento"))
            if not fala_ov and p["camera"] in ("close", "medio"): p["camera"] = {"close": "medio", "medio": "aberto"}[p["camera"]]
            p["largo"] = not fala_ov                                                # fala: a câmera pode se aproximar
        if ass_f0 is not None and p["a"] >= ass_f0 - 3:
            p["camera"] = "conjunto" if len(p["atores"]) > 1 else "aberto"; p["baixo"] = True
            if p["atores"]: p["foco"] = p["atores"][0]["id"]
            p["alvo_peca"] = None
        planos[n] = p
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
            dx_a = dy_a = rot_a = 0.0
            for m in p["mudancas"]:
                if m.get("acao") and m["ator"] == at["id"] and f >= fw(m["na_palavra"]):
                    dur, sentido = ACOES[m["acao"]]; sentido = sentido or (1 if sem % 2 else -1)
                    u = (f - fw(m["na_palavra"])) / dur; uc = min(1.0, u); arco = 4 * uc * (1 - uc) if u < 1 else 0.0
                    tipo = m["acao"].split("_")[0]
                    if tipo == "pular": dx_a, dy_a = sentido * (1.1 * smooth(uc) if m["acao"] != "pular_cima" else 0), .75 * arco
                    elif tipo == "mergulho": dx_a, dy_a, rot_a = sentido * 1.7 * smooth(uc), 1.0 * arco + (.04 if u >= 1 else 0), sentido * 82 * smooth(min(1, uc * 1.3))
                    else: dx_a, dy_a, rot_a = sentido * .35 * smooth(uc), 0.0, sentido * 85 * smooth(uc)
                    if u < 1 and tipo != "cair": esq, dire = "up", "up"
            per = 38 + (sem * 17) % 31; ph = (f + sem * 13) % per
            olhar = [0, 0, .5, -.4, 0, .25][((f + sem) // 23) % 6]
            op = {"expr": expr, "L": esq, "R": dire, "look": olhar, "blink": 1 if ph < 4 else 0,
                  "headTilt": q(1.8 * math.sin((f + sem % 90) * .07) + (4 if expr == "think" else 0), .5),
                  "pose": "sit" if at["sentado"] else "stand"}
            if at["na_mao"]: op["propR"] = at["na_mao"]
            if passo is not None: op["walk"] = passo
            for t in falas_por_ator.get(at["id"], ()):                  # boca só durante a PRÓPRIA fala, pelo volume real da voz
                k = f - t["f0"]
                if 0 <= k < len(t["env"]): op["talk"] = [0, .3, .65, 1][t["env"][k]]; break
            y = (.36 if at["sentado"] == "chao" else .55 if at["sentado"] else 0) + pulo + .006 * math.sin((f + sem % 50) * .11)
            op["L"], op["R"] = esq, dire
            return {"who": at["id"], "o": aparencia(e), "op": op, "x": round(sx + x + dx_a, 3), "y": round(y + dy_a, 3), "z": round(z, 3), "s": 1,
                    **({"rot": round(rot_a / 3) * 3} if rot_a else {})}

        def altura_rosto(at):
            if at["sentado"]: return 1.2 if at["sentado"] == "chao" else 1.4
            return 1.19 if elenco[at["id"]]["crianca"] else 1.59

        # ---- alvo da câmera
        foco_at = next((x for x in atores if x["id"] == p["foco"]), None)
        foco_ob = next((x for x in p["objetos"] if x["id"] == p["foco"]), None)
        cam = p["camera"]; alvo_peca = p.get("alvo_peca"); yb = p.get("yaw_base", 0.0)
        if cam == "macro" and not foco_ob and not alvo_peca: foco_ob = p["objetos"][0] if p["objetos"] else None
        if cam == "macro" and not foco_ob and not alvo_peca: cam = "close"
        if not foco_at and not foco_ob and not alvo_peca:
            foco_at = atores[0] if atores else None
            foco_ob = None if foco_at else (p["objetos"][0] if p["objetos"] else None)
        hw, fov = ENQ[cam]
        if not foco_at and not foco_ob and not alvo_peca:                      # nada em foco (plano vazio): enquadra o centro do cenário
            alvo = [0.0, 1.3, 0.0]; hw = max(hw, 1.65)
        elif alvo_peca and not foco_at:
            alvo = [alvo_peca["x"], alvo_peca["y"], alvo_peca["z"]]; hw = max(hw, .6)
        elif cam in ("conjunto", "aberto") and atores:
            xs = [x["x"] for x in atores] + [x["x"] for x in p["objetos"]]
            cx = (min(xs) + max(xs)) / 2
            hw = max(hw, (max(xs) - min(xs)) / 2 + .5)
            alvo = [cx, 1.3, sum(x["z"] for x in atores) / len(atores)]
        elif foco_ob and not (foco_at and p["foco"] == foco_at["id"]):
            tam_o = objeto_tam(biblia, foco_ob["id"]) * foco_ob["escala"]
            alvo = [foco_ob["x"], max(.2, foco_ob["y"] + (tam_o / 2 if cam == "macro" else .35 * foco_ob["escala"])), foco_ob["z"]]
            hw = max(.28, min(1.2, 1.7 * tam_o)) if cam == "macro" else max(hw, .5 * foco_ob["escala"])
        else:
            h = altura_rosto(foco_at)
            alvo = [foco_at["x"], h - (0 if cam == "close" else .22), foco_at["z"]]
            if cam == "medio" and len(atores) > 1:
                alvo[0] = lerp(alvo[0], sum(x["x"] for x in atores) / len(atores), .5); hw = 1.05
        if p.get("baixo"): alvo[1] += .9; hw = max(hw, 1.5)
        if p.get("largo") and cam != "macro": hw = max(hw, {"close": 1.3, "medio": 1.7}.get(cam, 2.4))
        lado = 1 if n % 2 else -1
        dist = hw / (math.tan(math.radians(fov) / 2) * ASPECTO)
        tremores = [fw(e["na_palavra"]) for e in p["efeitos"] if e["tipo"] in ("impacto", "tremor")]

        def camera(f):
            T = max(1, b - a)
            u = (f - a) / T
            entrada = easeout((f - a + XF) / (K["ent"] + XF))     # chegada
            yaw = lado * (lerp(K["yaw0"], K["yaw1"], entrada) - K["dy"] * u)
            d = dist * lerp(1 + K["z"], 1.0, entrada) * (1 - K["dd"] * u)
            look = list(alvo)
            if cam == "chicote": yaw = lado * (lerp(K["chic"], 3, easeout((f - a + 4) / (11 + 4 * (K["ent"] - 14) / 6))) - K["dy"] * .7 * u)
            if cam == "orbita": yaw = lado * lerp(K["orb0"], K["orb1"], smooth(u))
            if cam == "revelar": d = dist * lerp(K["rev0"], K["rev1"], easeout(u * 1.4)); look[1] = lerp(alvo[1] - .35, alvo[1], easeout(u * 1.4))
            if cam == "subir": look[1] = lerp(alvo[1] - .8, alvo[1], easeout(u * 1.8)); d *= lerp(.85, 1.0, u)
            if cam == "seguir" and foco_at: look[0] = estado_ator(foco_at, int(clamp(f, a, b)))["x"] - sx
            yaw += yb
            y = look[1] + (.55 if cam in ("aberto", "conjunto") else .12) + (.35 if cam == "macro" else 0)
            pos = [look[0] + d * math.sin(math.radians(yaw)), y, look[2] + d * math.cos(math.radians(yaw))]
            if cen["tipo"] == "interior": pos = [clamp(pos[0], -4.6, 4.6), clamp(pos[1], .35, 4.1), pos[2]]
            pos[0] += K["mao"] * math.sin(f * .31); pos[1] += K["mao"] * .85 * math.sin(f * .23 + 1)
            roll = lado * lerp(K["r0"], K["r1"], u)
            for t0 in tremores:
                k = f - t0
                if 0 <= k < 9:
                    sh = (-1 if k % 2 else 1) * (1 - k / 9); look[1] += sh * .09 * K["tr"]; roll += sh * 2.5 * K["tr"]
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
    acoes = []
    for p in planos:
        for m in p.get("mudancas", []):
            if m.get("acao") and not p.get("continuacao"): acoes.append({"t0": round(palavras[min(m["na_palavra"], len(palavras) - 1)]["t0"], 2), "tipo": m["acao"]})
    rotulos = []
    for p in planos:
        r = p.get("rotulo")
        if r and not p.get("continuacao"):
            t0 = palavras[min(r["na_palavra"], len(palavras) - 1)]["t0"]
            if not rotulos or t0 - rotulos[-1]["t0"] > 3.5: rotulos.append({"texto": r["texto"], "estilo": r["estilo"], "t0": round(t0, 2), "t1": round(t0 + 1.5, 2)})
    for t in trechos:                                                      # LIKE / HYPE na hora exata da palavra
        eng = t.get("engaja") or ""
        if not eng: continue
        fim_like = -9.0
        for nome, rx, estilo in (("LIKE", r"like|curti", "certo"), ("HYPE", r"hyp", "regra")):
            if nome.lower() not in eng: continue
            idx = next((i for i in range(t["i0"], t["i1"] + 1) if re.search(rx, palavras[i]["p"], re.I)), t["i0"])
            t0 = max(palavras[idx]["t0"], fim_like)
            rotulos = [r for r in rotulos if abs(r["t0"] - t0) > 1.8] + [{"texto": nome, "estilo": estilo, "t0": round(t0, 2), "t1": round(t0 + 1.3, 2)}]
            fim_like = t0 + 1.3
    rotulos.sort(key=lambda r: r["t0"])
    return {"total": total, "xf": XF, "rotulos": rotulos, "acoes": acoes, "shots": shots, "quadros": quadros, "objetos": objetos, "efeitos": efeitos,
            "cenario_de": {p["sid"]: p["cenario"] for p in planos}, "biblia": biblia}
