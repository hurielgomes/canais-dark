"""Ancoragem: nada flutua. Objetos ganham apoio (mesa, mão, chão), partes de peça (maçaneta, tela) viram foco na peça real,
quem senta ganha cadeira e o personagem pode ir "perto de" uma peça do cenário."""
from __future__ import annotations
import copy, math, re

TOPO = {"mesa": .78, "computador": .78, "balcao": 1.05, "caixote": .57, "barril": .82, "banco": .5, "cadeira": .55, "sofa": .58,
        "cama": .5, "lixeira": .75, "cofre": 1.12, "fonte": .4}
MESAS = ("mesa", "computador", "balcao")        # apoio "natural" de objetos de trabalho; os demais só com "sobre" explícito
PAREDE = {"janela", "porta", "quadro", "relogio"}
PARTE_DE = {"macaneta": "porta", "trinco": "porta", "fechadura": "porta", "puxador": "porta", "monitor": "computador", "teclado": "computador",
            "gaveta": "mesa", "ponteiro": "relogio"}
DETALHE = {"porta": (.32, 1.05), "computador": (0, 1.08), "relogio": (0, 2.45), "janela": (0, 2.0), "mesa": (0, .8)}
NO_AR = ("voar", "cair", "flutuar")
AUTOS = [
    {"id": "cadeira_auto", "partes": [
        {"forma": "caixa", "tam": [.52, .07, .5], "pos": [0, .5, 0], "rot": [0, 0, 0], "cor": "#a8743f", "brilho": False},
        {"forma": "caixa", "tam": [.5, .55, .06], "pos": [0, .83, -.22], "rot": [0, 0, 0], "cor": "#a8743f", "brilho": False}] +
        [{"forma": "caixa", "tam": [.05, .5, .05], "pos": [sx * .21, .25, sz * .2], "rot": [0, 0, 0], "cor": "#4a3020", "brilho": False} for sx in (-1, 1) for sz in (-1, 1)]},
    {"id": "mesinha_auto", "partes": [
        {"forma": "caixa", "tam": [.95, .05, .6], "pos": [0, .76, 0], "rot": [0, 0, 0], "cor": "#8a5a34", "brilho": False}] +
        [{"forma": "caixa", "tam": [.05, .75, .05], "pos": [sx * .42, .375, sz * .25], "rot": [0, 0, 0], "cor": "#4a3020", "brilho": False} for sx in (-1, 1) for sz in (-1, 1)]},
    {"id": "pufe_auto", "partes": [
        {"forma": "cilindro", "tam": [.62, .36, .62], "pos": [0, .18, 0], "rot": [0, 0, 0], "cor": "#8e4a5a", "brilho": False},
        {"forma": "cilindro", "tam": [.5, .05, .5], "pos": [0, .37, 0], "rot": [0, 0, 0], "cor": "#b0637a", "brilho": False}]},
]


def definir_autos(biblia):
    ids = {a["id"] for a in AUTOS}
    biblia["objetos"] = [o for o in biblia["objetos"] if o["id"] not in ids] + copy.deepcopy(AUTOS)


def _norm(v):
    m = re.match(r"peca[:_]([a-z0-9_]+)$", str(v or "").lower())
    return m.group(1) if m else None


def _dist(p, x, z): return math.hypot(p["x"] - x, p["z"] - z)


def _mais_perto(pecas, nome, x, z):
    c = [p for p in pecas if p["peca"] == nome]
    return min(c, key=lambda p: _dist(p, x, z)) if c else None


def _frente(p, d):
    """ponto à frente de uma peça (a 'frente' dela segue o giro)."""
    t = math.radians(p.get("giro") or 0)
    return p["x"] + math.sin(t) * d, p["z"] + math.cos(t) * d


def _tam(biblia, oid):
    o = next((x for x in biblia["objetos"] if x["id"] == oid), None)
    if not o: return .4
    return max(.15, max(max(p["pos"][k] + p["tam"][k] / 2 for p in o["partes"]) - min(p["pos"][k] - p["tam"][k] / 2 for p in o["partes"]) for k in (0, 1)))


def _garante(cen, nome):
    """a peça pedida não existe no cenário: coloca uma, colada na parede, num trecho livre."""
    if nome not in PAREDE: return None
    ocupados = [p["x"] for p in cen["pecas"] if p["peca"] in PAREDE and p["z"] < -4.5]
    x = next((c for c in (3.2, -3.2, 0.0, 1.6, -1.6) if all(abs(c - o) > 1.4 for o in ocupados)), 3.2)
    nova = {"peca": nome, "x": x, "z": -4.94, "escala": 1.0, "cor": None, "giro": 0.0}
    cen["pecas"].append(nova)
    return nova


def preparar(p, cen, biblia):
    """Ajusta UM plano. Devolve o plano novo (cópia)."""
    p = copy.deepcopy(p); pecas = cen["pecas"]; extra = []
    p.setdefault("yaw_base", 0.0)
    # ---- atores: "perto de uma peça" e "anda para uma peça"
    for a in p["atores"]:
        for campo in ("perto", "anda_para"):
            v = a.get(campo)
            nome = _norm(v) if isinstance(v, str) else None
            if not nome: 
                if isinstance(v, str): a[campo] = None
                continue
            pc = _mais_perto(pecas, nome, a["x"], a["z"]) or _garante(cen, nome)
            if not pc: a[campo] = None; continue
            fx, fz = _frente(pc, 1.0 if nome in PAREDE else 1.1)
            lat = .5 * [x["id"] for x in p["atores"]].index(a["id"])
            t = math.radians(pc.get("giro") or 0); fx += math.cos(t) * lat; fz -= math.sin(t) * lat
            fx = max(-4.3, min(4.3, fx)); fz = max(-4.0, min(2.0, fz))
            if campo == "perto": a["x"], a["z"], a["perto"] = round(fx, 3), round(fz, 3), None
            else: a["anda_para"] = [round(fx, 3), round(fz, 3)]
            if nome in PAREDE and abs(pc["x"]) > 4.0 and campo == "perto": p["yaw_base"] = float(pc.get("giro") or 0)
    # ---- partes de peça viram foco na peça real
    ficam, alvo = [], None
    for o in p["objetos"]:
        fichas = set(o["id"].split("_"))                                   # palavra inteira do id: "tela_do_celular" NÃO é parte de computador
        nome = next((v for k, v in PARTE_DE.items() if k in fichas), None)
        pc = None
        if nome and not o.get("segurado_por"):
            pc = _mais_perto(pecas, nome, o["x"], o["z"]) or _garante(cen, nome)
        if pc is None:                                                     # sem a peça real: continua sendo um objeto comum (nunca some)
            ficam.append(o); continue
        if p["foco"] == o["id"] or alvo is None:
            dx, dy = DETALHE.get(nome, (0, 1.0)); t = math.radians(pc.get("giro") or 0)
            alvo = {"x": pc["x"] + dx * pc["escala"] * math.cos(t), "y": dy * pc["escala"], "z": pc["z"] - dx * pc["escala"] * math.sin(t), "giro": float(pc.get("giro") or 0), "nome": nome}
            if p["foco"] == o["id"]: p["foco"] = "peca_" + nome
    p["objetos"] = ficam
    nome_f = _norm(p["foco"])
    if nome_f and alvo is None:
        pc = _mais_perto(pecas, nome_f, 0, 0) or _garante(cen, nome_f)
        if pc:
            dx, dy = DETALHE.get(nome_f, (0, 1.0)); t = math.radians(pc.get("giro") or 0)
            alvo = {"x": pc["x"] + dx * pc["escala"] * math.cos(t), "y": dy * pc["escala"], "z": pc["z"] - dx * pc["escala"] * math.sin(t), "giro": float(pc.get("giro") or 0), "nome": nome_f}
    if alvo:
        p["alvo_peca"] = alvo
        if p["camera"] in ("close", "medio", "seguir", "chicote", "orbita", "subir"): p["camera"] = "macro"
        if abs(alvo["x"]) > 4.0 or alvo["z"] < -4.5: p["yaw_base"] = alvo["giro"]
    elif nome_f: p["foco"] = p["atores"][0]["id"] if p["atores"] else (p["objetos"][0]["id"] if p["objetos"] else p["foco"])
    # ---- objetos: apoio, tamanho e rosto livre
    usados, mesinhas = {}, []
    for o in p["objetos"]:
        if o.get("segurado_por"): continue
        sobre = o.pop("sobre", None); nome = _norm(sobre)
        if o["anim"] in NO_AR and not nome: continue
        if sobre == "chao" or (str(sobre).lower() == "chao"): o["y"] = 0.0; continue
        if o["y"] <= .12 and not nome: continue
        cand = [pc for pc in pecas if pc["peca"] in TOPO and (pc["peca"] == nome if nome else pc["peca"] in MESAS)]
        pc = min(cand, key=lambda q: _dist(q, o["x"], o["z"])) if cand else None
        if pc is not None and _dist(pc, o["x"], o["z"]) > (6.0 if nome else 1.7): pc = None
        if pc is not None:
            k = usados.get(id(pc), 0); usados[id(pc)] = k + 1
            dx, dz = o["x"] - pc["x"], o["z"] - pc["z"]
            o["x"] = round(pc["x"] + [0, -.3, .3, -.6, .6][min(k, 4)], 3); o["z"] = round(pc["z"], 3); o["y"] = round(TOPO[pc["peca"]] * pc["escala"], 3)
            if o["anim"] == "mover" and o.get("para"):                          # desliza sobre a mesma superfície
                o["para"] = [round(pc["x"] + max(-.4, min(.4, o["para"][0] - (pc["x"] + dx))), 3), o["y"], round(pc["z"] + max(-.25, min(.25, o["para"][2] - (pc["z"] + dz))), 3)]
        else:                                                            # sem mesa por perto: uma mesinha atrás dos personagens, longe deles
            cx, cz = o["x"], (-.55 if p["atores"] else max(-1.0, min(.6, o["z"])))
            m = next((q for q in mesinhas if math.hypot(q[0] - cx, q[1] - cz) < 1.0), None)
            if m is None:
                for d in (0, .95, -.95, 1.5, -1.5):
                    if all(abs(cx + d - a["x"]) > .7 for a in p["atores"]): cx += d; break
                m = (round(cx, 3), round(cz, 3)); mesinhas.append(m)
                extra.append({"id": "mesinha_auto", "x": m[0], "y": 0.0, "z": m[1], "escala": 1.0, "anim": "nenhum", "na_palavra": p["palavra"], "para": None, "segurado_por": None})
            k = usados.get(m, 0); usados[m] = k + 1
            o["x"], o["z"], o["y"] = round(m[0] + [0, -.3, .3][min(k, 2)], 3), m[1], .79
            if o["anim"] == "mover" and o.get("para"): o["para"] = [round(o["x"] + max(-.4, min(.4, o["para"][0] - o["x"])), 3), .79, o["z"]]
        tam = _tam(biblia, o["id"]) * o["escala"]
        macro = p["camera"] == "macro" and o["id"] == p["foco"]
        teto = 1.5 if macro else .7
        if tam > teto: o["escala"] = round(o["escala"] * teto / tam, 3)
        pequeno = macro and tam < .3
        if pequeno: o["escala"] = round(min(o["escala"] * .3 / max(tam, .05), o["escala"] * 2.2), 3)           # objeto pequeno em macro precisa ser legível
        o["escala"] = min(o["escala"], 2.2 if pequeno else (1.5 if macro else 1.2))
    for o in p["objetos"]:                                              # objeto no ar não pode tapar rosto
        if o.get("segurado_por") or o["id"] == p["foco"] or p["camera"] == "macro": continue
        tam = _tam(biblia, o["id"]) * o["escala"]
        if tam > .8: o["escala"] = round(o["escala"] * .8 / tam, 3); tam = .8
        cobre = lambda cx: any(abs(cx - x["x"]) < .45 and o["z"] > x["z"] - .15 and o["y"] + tam > .9 and o["y"] < 1.9 for x in p["atores"])
        if cobre(o["x"]):
            livre = next((c for c in [round(o["x"] + d, 3) for d in (.6, -.6, 1.0, -1.0, 1.4, -1.4)] if abs(c) <= 1.7 and not cobre(c)), None)
            if livre is not None: o["x"] = livre
            else: o["y"] = 0.0
    # ---- quem senta ganha assento
    for a in p["atores"]:
        if a.get("sentado") == "chao":
            extra.append({"id": "pufe_auto", "x": a["x"], "y": 0.0, "z": a["z"], "escala": 1.0, "anim": "nenhum", "na_palavra": p["palavra"], "para": None, "segurado_por": None})
        elif a.get("sentado"):
            if not any(pc["peca"] in ("cadeira", "sofa", "banco", "cama") and _dist(pc, a["x"], a["z"]) < .45 for pc in pecas):
                extra.append({"id": "cadeira_auto", "x": a["x"], "y": 0.0, "z": a["z"], "escala": 1.0, "anim": "nenhum", "na_palavra": p["palavra"], "para": None, "segurado_por": None})
    p["objetos"] = [o for o in p["objetos"] if o["id"] not in ("cadeira_auto", "mesinha_auto", "pufe_auto")] + extra
    if not p["atores"] and not [o for o in p["objetos"] if o["id"] not in ("cadeira_auto", "mesinha_auto", "pufe_auto")] and not p.get("alvo_peca") and biblia.get("elenco"):
        p["atores"] = [{"id": biblia["elenco"][0]["id"], "x": 0.0, "z": 0.0, "expr": "neutral", "esq": "hang", "dir": "hang", "na_mao": None,
                        "anda_para": None, "perto": None, "entra": None, "sentado": False}]          # plano vazio: o herói assume a cena
    return p
