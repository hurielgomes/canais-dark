"""spec.py - valida e REPARA localmente o JSON de direcao devolvido pelo MyHub.

Principio (o mesmo que faz o Stickman funcionar): o MyHub so escreve DADOS; o que faltar, vier torto ou fora do
catalogo e consertado aqui, sem nova viagem ao MyHub. Um campo ruim nunca derruba o video: so uma narracao vazia
ou um JSON ilegivel exigem nova tentativa.
"""
from __future__ import annotations

import re
import unicodedata

TIPOS = ["satelite", "pilula", "corte3d", "colagem", "pov", "nos", "estatistica", "foto", "assinatura"]
ALIAS_TIPO = {
    "satellite": "satelite", "mapa": "satelite", "aereo": "satelite", "aerea": "satelite",
    "pill": "pilula", "frase": "pilula", "texto": "pilula", "gancho": "pilula",
    "corte": "corte3d", "cutaway": "corte3d", "3d": "corte3d", "corte_3d": "corte3d",
    "collage": "colagem", "arquivo": "colagem", "dossie": "colagem",
    "photo": "foto", "fotografia": "foto", "imagem": "foto", "foto_arquivo": "foto",
    "pov3d": "pov", "primeira_pessoa": "pov", "corredor": "pov",
    "grafo": "nos", "nodes": "nos", "fluxo": "nos", "passos": "nos",
    "stat": "estatistica", "numero": "estatistica", "blueprint": "estatistica", "revelacao": "estatistica",
}
AMBIENTES = ["cofre", "servidores", "industrial", "museu", "armazem", "prisao", "bunker"]
MECANISMOS = ["disco", "terminal", "nucleo", "vitrine"]
ICONES = ["spray", "tape", "key", "usb", "mail", "doc", "money", "lock", "eye", "phone", "server", "bug",
          "person", "truck", "building", "clock", "drill", "mask"]
ALIAS_ICONE = {"chave": "key", "fita": "tape", "email": "mail", "documento": "doc", "dinheiro": "money", "cadeado": "lock",
               "olho": "eye", "telefone": "phone", "servidor": "server", "virus": "bug", "malware": "bug", "pessoa": "person",
               "caminhao": "truck", "predio": "building", "relogio": "clock", "furadeira": "drill", "mascara": "mask"}
VISUAIS = ["laser", "radar", "campo", "contador"]
PALAVRAS_AMBIENTE = {
    "bunker": ["guerra", "bunker", "nazis", "hitler", "soviet", "batalha", "exercito", "trincheira", "militar", "reich", "berlim", "cerco", "combate", "general", "ditadur", "regime", "golpe", "quartel", "invasao", "stalin", "mussolini"],
    "servidores": ["hack", "cibern", "servidor", "malware", "swift", "criptomoeda", "carteira", "blockchain", "dados", "virus", "stuxnet", "ransomware", "phishing", "rede"],
    "industrial": ["reator", "usina", "nuclear", "chernobyl", "fabrica", "centrifuga", "refinaria", "petroleo", "quimic", "radia", "impressao", "gráfic", "grafic", "mina"],
    "museu": ["museu", "quadro", "pintura", "galeria", "arte", "obra", "gardner", "leilao", "escultura"],
    "armazem": ["carga", "armazem", "deposito", "aeroporto", "porto", "contrabando", "caminh", "trem", "correio", "logistic", "falsific"],
    "prisao": ["prisao", "presidio", "fuga", "alcatraz", "carcere", "detento", "cela", "preso", "penitenciaria"],
}


def sem_acento(t) -> str:
    return unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode()


def chave(t) -> str:
    return re.sub(r"[^a-z0-9]+", "_", sem_acento(t).lower()).strip("_")


def escolher_ambiente(*textos) -> str:
    alvo = sem_acento(" ".join(str(t or "") for t in textos)).lower()
    melhor, pontos = "cofre", 0
    for amb, palavras in PALAVRAS_AMBIENTE.items():
        n = sum(1 for p in palavras if sem_acento(p) in alvo)
        if n > pontos:
            melhor, pontos = amb, n
    return melhor


def curto(t, limite: int) -> str:
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    if len(t) <= limite:
        return t
    cut = t[:limite].rsplit(" ", 1)[0] if " " in t[:limite] else t[:limite]
    return cut.rstrip(",;:- ")


def _pref(t) -> str:
    t = curto(t, 6)
    return (t + " ") if t else ""


def _suf(t) -> str:
    t = curto(t, 16)
    return (" " + t) if t and t[0].isalnum() else t


def clausulas(texto: str) -> list[str]:
    partes = [p.strip(" ,;:.-—") for p in re.split(r"[,;:.!?—]+", str(texto or ""))]
    return [p for p in partes if len(p) > 2]


def _num(v, a, b, d):
    try:
        v = float(v)
        return max(a, min(b, v)) if v == v else d
    except (TypeError, ValueError):
        return d


def _valor(v):
    """aceita 100000000, '100.000.000', '1,5 bilhao' (-> None se nao for numero simples)."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v) if v == v and abs(v) < 1e15 else None
    s = str(v).strip()
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        return float(s.replace(".", ""))
    if re.fullmatch(r"\d+([.,]\d+)?", s):
        return float(s.replace(",", "."))
    return None


def achar_numero(narracao: str):
    """primeiro numero 'grande' da narracao: 100 milhoes, 1,5 bilhao, 2.600.000, 14000000..."""
    n = sem_acento(narracao).lower()
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(mil milhoes|bilhoes|bilhao|milhoes|milhao|mil)\b", n)
    if m:
        base = float(m.group(1).replace(".", "").replace(",", ".")) if re.search(r",", m.group(1)) else float(m.group(1).replace(".", ""))
        mult = {"mil": 1e3, "milhao": 1e6, "milhoes": 1e6, "bilhao": 1e9, "bilhoes": 1e9, "mil milhoes": 1e9}[m.group(2)]
        return base * mult
    m = re.search(r"\b\d{1,3}(?:\.\d{3})+\b|\b\d{3,}\b", n)
    if m:
        return float(m.group(0).replace(".", ""))
    return None


def _local(d, padrao=None):
    if not isinstance(d, dict):
        return padrao
    try:
        lat, lon = float(d.get("lat")), float(d.get("lon"))
    except (TypeError, ValueError):
        return padrao
    if not (-85 <= lat <= 85 and -180 <= lon <= 180) or (abs(lat) < 0.01 and abs(lon) < 0.01):
        return padrao
    return {"nome": curto(d.get("nome"), 60), "lat": lat, "lon": lon, "zoom": int(_num(d.get("zoom"), 10, 16, 13))}


def _tipo(t, i, total):
    k = chave(t)
    k = ALIAS_TIPO.get(k, k)
    if k in TIPOS:
        return k
    return None


def _cena(c: dict, i: int, ctx: dict) -> dict | None:
    if not isinstance(c, dict):
        return None
    narr = re.sub(r"\s+", " ", str(c.get("narracao") or c.get("texto_narracao") or "")).strip()
    if not narr:
        return None
    tipo = _tipo(c.get("tipo"), i, ctx.get("total", 0))
    if tipo is None:  # sem tipo valido: usa a gramatica Fern pela posicao
        tipo = TIPOS[i % len(TIPOS)]
    out = {"tipo": tipo, "narracao": narr}
    amb = chave(c.get("ambiente"))
    out["ambiente"] = amb if amb in AMBIENTES else ctx.get("ambiente") or "cofre"
    mec = chave(c.get("mecanismo"))
    if mec in MECANISMOS:
        out["mecanismo"] = mec
    cl = clausulas(narr)

    if tipo == "satelite":
        out["rotulo"] = curto(c.get("rotulo") or ctx.get("local_nome") or "", 46).upper()
        loc = _local(c.get("local"))
        if loc:
            out["local"] = loc
    elif tipo == "pilula":
        txt = c.get("texto") or c.get("frase") or (cl[-1] if cl else narr)
        out["texto"] = curto(txt, 44)
    elif tipo == "corte3d":
        cams, usados = [], set()
        for k in (c.get("camadas") or [])[:4]:
            if not isinstance(k, dict):
                continue
            vis = chave(k.get("visual") or k.get("tipo"))
            if vis not in VISUAIS or vis in usados:
                vis = next((v for v in VISUAIS if v not in usados), None)
            if not vis:
                continue
            usados.add(vis)
            item = {"visual": vis, "rotulo": curto(k.get("rotulo"), 42).upper(), "gatilho": curto(k.get("gatilho"), 40)}
            if vis == "contador":
                item["valor"] = _valor(k.get("valor"))
                item["prefixo"] = _pref(k.get("prefixo"))
                item["sufixo"] = _suf(k.get("sufixo"))
                if item["valor"] is not None and "{n}" not in item["rotulo"]:
                    item["rotulo"] = (item["rotulo"] + " · {n}").strip(" ·")
            cams.append(item)
        if not cams:  # reparo: 3 camadas a partir das clausulas
            for j, v in enumerate(VISUAIS[:3]):
                cams.append({"visual": v, "rotulo": f"{j + 1:02d} · " + curto(cl[j] if j < len(cl) else "CAMADA", 30).upper(), "gatilho": ""})
        for j, k in enumerate(cams):
            if not k["rotulo"]:
                k["rotulo"] = f"{j + 1:02d} · CAMADA {j + 1}"
        out["camadas"] = cams
    elif tipo == "colagem":
        cards = []
        for k in (c.get("cartoes") or [])[:3]:
            if isinstance(k, dict):
                cards.append({"legenda": curto(k.get("legenda"), 34).upper(), "busca": curto(k.get("busca"), 80), "gatilho": curto(k.get("gatilho"), 40)})
        while len(cards) < 2:
            cards.append({"legenda": curto(cl[len(cards)] if len(cards) < len(cl) else "ARQUIVO", 30).upper(), "busca": "", "gatilho": ""})
        out["cartoes"] = cards
        sj = c.get("sujeito")
        if isinstance(sj, dict) and (sj.get("rotulo") or sj.get("nome")):
            out["sujeito"] = {"rotulo": curto(sj.get("rotulo") or sj.get("nome"), 30).upper(), "codigo": curto(sj.get("codigo"), 28).upper() or "ARQUIVO", "gatilho": curto(sj.get("gatilho"), 40)}
            # foto real SO de figura historica falecida e amplamente documentada (a IA marca "historico": true); senao, silhueta
            if sj.get("historico") in (True, "true", "sim", 1) and str(sj.get("busca") or "").strip():
                out["sujeito"]["busca"] = curto(sj.get("busca"), 80)
                out["sujeito"]["historico"] = True
    elif tipo == "pov":
        pass
    elif tipo == "foto":
        out["busca"] = curto(c.get("busca"), 80)
        out["legenda"] = curto(c.get("legenda") or c.get("rotulo") or (cl[0] if cl else ""), 46).upper()
        out["gatilho"] = curto(c.get("gatilho"), 40)
    elif tipo == "assinatura":
        out["texto"] = curto(c.get("texto") or "descubra o próximo segredo", 44)
    elif tipo == "nos":
        out["sujeito_no"] = curto(c.get("sujeito") or c.get("sujeito_no") or ctx.get("sujeito") or "Sujeito", 18)
        out["titulo_topo"] = curto(c.get("titulo_topo") or c.get("titulo"), 70).upper()
        passos = []
        for k in (c.get("passos") or [])[:4]:
            if isinstance(k, dict):
                ic = chave(k.get("icone"))
                ic = ALIAS_ICONE.get(ic, ic)
                passos.append({"icone": ic if ic in ICONES else "doc", "titulo": curto(k.get("titulo"), 22).upper(),
                               "sub": curto(k.get("sub"), 34), "status": curto(k.get("status") or "BURLADO", 14).upper(), "gatilho": curto(k.get("gatilho"), 40)})
        if len(passos) < 2:  # reparo: 3 clausulas viram 3 passos
            passos = [{"icone": ICONES[(j * 5) % len(ICONES)], "titulo": curto(p, 22).upper(), "sub": "", "status": "REGISTRADO", "gatilho": ""} for j, p in enumerate(cl[:3])] or \
                     [{"icone": "doc", "titulo": "FATO", "sub": "", "status": "REGISTRADO", "gatilho": ""}] * 2
        out["passos"] = passos
    elif tipo == "estatistica":
        val = _valor(c.get("valor"))
        if val is None:
            val = achar_numero(narr)
        out["sobretitulo"] = curto(c.get("sobretitulo"), 60).upper()
        out["legenda"] = curto(c.get("legenda"), 54).upper()
        out["gatilho"] = curto(c.get("gatilho"), 40)
        if val is not None:
            out["valor"] = val
            if float(val).is_integer() and 1000 <= val <= 2100 and not str(c.get("prefixo") or "").strip() and not str(c.get("sufixo") or "").strip():
                out["ano"] = True   # ano: aparece inteiro ("1945"), sem contar e sem separador de milhar
            out["prefixo"] = _pref(c.get("prefixo"))
            out["sufixo"] = _suf(c.get("sufixo"))
        else:
            vt = curto(c.get("valor_texto") or c.get("valor"), 18).upper()
            if not vt:  # sem numero nenhum: vira pilula (nunca quebra)
                out["tipo"] = "pilula"
                out["texto"] = curto(cl[-1] if cl else narr, 44)
            else:
                out["valor_texto"] = vt
    return out


def normalizar(r: dict, tema: str = "", canal: dict | None = None) -> dict:
    """Valida o roteiro+direcao inteiro. Levanta ValueError (-> nova tentativa) so se nao houver cenas aproveitaveis."""
    if not isinstance(r, dict):
        raise ValueError("a resposta nao e um objeto JSON")
    cenas_in = r.get("cenas")
    if not isinstance(cenas_in, list) or not cenas_in:
        raise ValueError("faltou a lista 'cenas'")
    local = _local(r.get("local"))
    amb = chave(r.get("ambiente"))
    if amb not in AMBIENTES:
        amb = escolher_ambiente(tema, r.get("titulo"), " ".join(str(c.get("narracao", "")) for c in cenas_in if isinstance(c, dict)))
    ctx = {"ambiente": amb, "total": len(cenas_in), "local_nome": (local or {}).get("nome", ""), "sujeito": r.get("sujeito")}
    cenas = []
    for i, c in enumerate(cenas_in):
        cc = _cena(c, i, ctx)
        if cc:
            cenas.append(cc)
    if len(cenas) < 3:
        raise ValueError(f"so {len(cenas)} cena(s) valida(s); preciso de pelo menos 3 com 'narracao'")
    for cc in cenas:  # corte 3D/POV precisam existir ao menos uma vez
        pass
    if not any(c["tipo"] in ("corte3d", "pov") for c in cenas):
        cenas[min(2, len(cenas) - 1)]["tipo"] = "corte3d"
        cenas[min(2, len(cenas) - 1)].setdefault("camadas", [{"visual": "laser", "rotulo": "01 · ANALISE", "gatilho": ""}])
    titulo = curto(r.get("titulo") or tema or "Documentario", 95)
    tags = [curto(t, 30) for t in (r.get("tags") or []) if str(t).strip()][:15]
    return {
        "titulo": titulo,
        "descricao": str(r.get("descricao") or "").strip(),
        "tags": tags,
        "titulos_alternativos": [curto(t, 95) for t in (r.get("titulos_alternativos") or [])][:4],
        "gancho_texto": curto(r.get("gancho_texto") or cenas[0]["narracao"], 90),
        "texto_miniatura": curto(r.get("texto_miniatura") or "", 28),
        "prompt_miniatura": str(r.get("prompt_miniatura") or ""),
        "local": local,
        "ambiente": amb,
        "fatos_a_conferir": [curto(f, 160) for f in (r.get("fatos_a_conferir") or []) if str(f).strip()][:12],
        "cenas": cenas,
    }


def para_roteiro_fabrica(spec: dict) -> dict:
    """Forma que o resto da Fabrica espera (cv.validar_roteiro, publicacao, voz): cenas com 'narracao'."""
    r = {k: spec[k] for k in ("titulo", "descricao", "tags", "titulos_alternativos", "gancho_texto", "texto_miniatura", "prompt_miniatura") if k in spec}
    r["cenas"] = [dict(c, imagem=spec["titulo"], busca_stock="", visual="imagem") for c in spec["cenas"]]
    r["fern"] = {"local": spec.get("local"), "ambiente": spec.get("ambiente"), "fatos_a_conferir": spec.get("fatos_a_conferir", [])}
    return r
