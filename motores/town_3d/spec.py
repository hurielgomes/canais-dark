"""spec.py - valida e REPARA localmente o JSON de direcao que o MyHub devolve para o motor Town 3D.

Mesmo principio do Stickman e do Fern 3D (os motores que funcionam): o MyHub so escreve DADOS; o que faltar, vier
torto ou fora do catalogo e consertado aqui, sem nova viagem ao MyHub. Um campo ruim nunca derruba o video: so uma
narracao vazia ou um JSON ilegivel exigem nova tentativa.
"""
from __future__ import annotations

import re
import unicodedata

TIPOS = ["premissa", "missao", "degrau", "chegada", "punchline"]
ALIAS_TIPO = {
    "premise": "premissa", "regra": "premissa", "abertura": "premissa", "gancho": "premissa",
    "errand": "missao", "tarefa": "missao", "objetivo": "missao", "mission": "missao",
    "rung": "degrau", "consequencia": "degrau", "escalada": "degrau", "step": "degrau", "nivel": "degrau",
    "arrival": "chegada", "destino": "chegada",
    "punch": "punchline", "final": "punchline", "virada": "punchline", "desfecho": "punchline",
}
OBJETOS = ["placa", "loja", "barreira", "fila", "arco", "estatua", "cones", "outdoor", "fonte", "multidao", "semaforo"]
ALIAS_OBJETO = {
    "sinal": "placa", "aviso": "placa", "cartaz": "placa", "sign": "placa", "poster": "placa",
    "shop": "loja", "negocio": "loja", "comercio": "loja", "banca": "loja", "barraca": "loja", "mercado": "loja", "quiosque": "loja",
    "bloqueio": "barreira", "cerca": "barreira", "grade": "barreira", "barricada": "barreira",
    "queue": "fila", "pessoas": "fila", "gente": "fila",
    "portico": "arco", "ponte": "arco", "gantry": "arco", "faixa": "arco", "tunel": "arco",
    "monumento": "estatua", "statue": "estatua", "escultura": "estatua",
    "cone": "cones", "obra": "cones", "construcao": "cones",
    "billboard": "outdoor", "painel": "outdoor", "letreiro": "outdoor",
    "praca": "fonte", "fountain": "fonte", "chafariz": "fonte",
    "crowd": "multidao", "protesto": "multidao", "povo": "multidao", "festa": "multidao",
    "traffic_light": "semaforo", "luz": "semaforo",
}
ICONES = ["proibido", "seta_esq", "seta_dir", "seta_cima", "exclamacao", "interrogacao", "dinheiro", "relogio", "estrela", "coracao", "mais", "nenhum"]
ALIAS_ICONE = {"esquerda": "seta_esq", "direita": "seta_dir", "cima": "seta_cima", "proibida": "proibido", "stop": "proibido", "nao": "proibido",
               "money": "dinheiro", "cifrao": "dinheiro", "tempo": "relogio", "clock": "relogio", "star": "estrela", "heart": "coracao", "aviso": "exclamacao",
               "duvida": "interrogacao", "alerta": "exclamacao"}
REACOES = ["nenhuma", "duvida", "susto", "encolher", "olhar", "alegria"]
ALIAS_REACAO = {"surpresa": "susto", "medo": "susto", "choque": "susto", "confuso": "duvida", "confusao": "duvida", "pergunta": "duvida",
                "ombros": "encolher", "shrug": "encolher", "resignado": "encolher", "ver": "olhar", "encarar": "olhar", "feliz": "alegria", "comemorar": "alegria"}
CORES = ["coral", "laranja", "roxo", "magenta", "turquesa"]
ITENS = ["sacola", "carta", "caixa", "nenhum"]
DESTINOS = ["padaria", "mercado", "farmacia", "banco", "escola", "correio", "cafe", "biblioteca", "loja"]
ALIAS_DESTINO = {"padeiro": "padaria", "pao": "padaria", "supermercado": "mercado", "feira": "mercado", "drogaria": "farmacia", "remedio": "farmacia",
                 "cafeteria": "cafe", "lanchonete": "cafe", "agencia": "banco", "colegio": "escola", "livraria": "biblioteca", "correios": "correio"}
VIRADAS = ["autoapelo", "motivo_minusculo", "origem", "loop"]
ALIAS_VIRADA = {"self_own": "autoapelo", "tiny_reason": "motivo_minusculo", "motivo": "motivo_minusculo", "origin": "origem", "ciclo": "loop"}


def sem_acento(t) -> str:
    return unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode()


def chave(t) -> str:
    return re.sub(r"[^a-z0-9]+", "_", sem_acento(t).lower()).strip("_")


def curto(t, limite: int) -> str:
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    if len(t) <= limite:
        return t
    cut = t[:limite].rsplit(" ", 1)[0] if " " in t[:limite] else t[:limite]
    return cut.rstrip(",;:- ")


def _escolha(v, validos, alias, padrao):
    k = chave(v)
    k = alias.get(k, k)
    return k if k in validos else padrao


def _bool(v) -> bool:
    return v in (True, "true", "sim", "1", 1)


def _objeto(o, rot_padrao: str = "") -> dict | None:
    if not isinstance(o, dict):
        return None
    tipo = _escolha(o.get("tipo") or o.get("objeto"), OBJETOS, ALIAS_OBJETO, "placa")
    rotulo = curto(o.get("rotulo") or o.get("texto") or rot_padrao, 26).upper()
    icone = _escolha(o.get("icone"), ICONES, ALIAS_ICONE, "")
    lado = chave(o.get("lado"))
    lado = {"esquerda": "esq", "esq": "esq", "direita": "dir", "dir": "dir"}.get(lado, "auto")
    out = {"tipo": tipo, "rotulo": rotulo, "lado": lado, "gatilho": curto(o.get("gatilho"), 40)}
    if tipo in ("placa", "outdoor"):
        out["icone"] = icone or ("exclamacao" if tipo == "placa" else "estrela")
    elif icone:
        out["icone"] = icone
    return out


def _clausulas(texto: str) -> list[str]:
    partes = [p.strip(" ,;:.-—") for p in re.split(r"[,;:.!?—]+", str(texto or ""))]
    return [p for p in partes if len(p) > 2]


def _tipo_por_posicao(i: int, n: int) -> str:
    if i == 0:
        return "premissa"
    if i == 1:
        return "missao"
    if i == n - 1:
        return "punchline"
    if i == n - 2:
        return "chegada"
    return "degrau"


def _cena(c: dict, i: int, n: int, ctx: dict) -> dict | None:
    if not isinstance(c, dict):
        return None
    narr = re.sub(r"\s+", " ", str(c.get("narracao") or c.get("texto_narracao") or "")).strip()
    if not narr:
        return None
    tipo = _escolha(c.get("tipo"), TIPOS, ALIAS_TIPO, None)
    if tipo is None:
        tipo = _tipo_por_posicao(i, n)
    out = {"tipo": tipo, "narracao": narr}
    cl = _clausulas(narr)
    if tipo == "premissa":
        out["gatilho"] = curto(c.get("gatilho"), 40)
    elif tipo == "degrau":
        try:
            nivel = int(c.get("nivel") or 0)
        except (TypeError, ValueError):
            nivel = 0
        out["nivel"] = max(1, min(4, nivel)) if nivel else 0
        objs = [x for x in (_objeto(o) for o in (c.get("objetos") or [])[:2]) if x]
        if not objs and isinstance(c.get("objeto"), dict):
            objs = [x for x in [_objeto(c["objeto"])] if x]
        if not objs:   # reparo: toda consequencia deixa algo permanente na cidade
            objs = [{"tipo": "placa", "rotulo": curto(cl[0] if cl else "NOVA REGRA", 22).upper(), "lado": "auto", "gatilho": "", "icone": "exclamacao"}]
        out["objetos"] = objs
        out["reacao"] = _escolha(c.get("reacao"), REACOES, ALIAS_REACAO, "nenhuma")
        out["gatilho_reacao"] = curto(c.get("gatilho_reacao"), 40)
        cam = chave(c.get("camera"))
        out["camera"] = "alto" if cam in ("alto", "guindaste", "crane", "mapa", "topo") else ("seguir" if cam in ("seguir", "follow") else "auto")
        if c.get("rotulo_tempo"):
            out["rotulo_tempo"] = curto(c.get("rotulo_tempo"), 26).upper()
        out["quebra"] = _bool(c.get("quebra"))
    elif tipo == "chegada":
        out["reacao"] = _escolha(c.get("reacao"), REACOES, ALIAS_REACAO, "alegria")
    elif tipo == "punchline":
        out["virada"] = _escolha(c.get("virada"), VIRADAS, ALIAS_VIRADA, "autoapelo")
        out["gatilho"] = curto(c.get("gatilho"), 40)
        out["texto_final"] = curto(c.get("texto_final"), 22).upper()
        out["reacao"] = _escolha(c.get("reacao"), REACOES, ALIAS_REACAO, "susto")
        out["objetos"] = [x for x in (_objeto(o) for o in (c.get("objetos") or [])[:1]) if x]
        if c.get("rotulo_tempo"):
            out["rotulo_tempo"] = curto(c.get("rotulo_tempo"), 26).upper()
    return out


def _forcar_estrutura(cenas: list[dict]) -> list[dict]:
    """A gramatica e fixa: premissa -> missao -> degraus -> chegada -> punchline. Conserta pela posicao se faltar."""
    n = len(cenas)
    tipos = [c["tipo"] for c in cenas]
    if tipos[0] != "premissa":
        cenas[0]["tipo"] = "premissa"
    if n > 1 and "missao" not in tipos[:3]:
        cenas[1]["tipo"] = "missao"
    if cenas[-1]["tipo"] != "punchline":
        cenas[-1]["tipo"] = "punchline"
    if n > 3 and not any(c["tipo"] == "chegada" for c in cenas):
        cenas[-2]["tipo"] = "chegada"
    # tipos que so podem aparecer uma vez: premissa/missao ficam na 1a ocorrencia; chegada/punchline na ULTIMA
    for tp, ordem in (("premissa", range(len(cenas))), ("missao", range(len(cenas))),
                      ("chegada", range(len(cenas) - 1, -1, -1)), ("punchline", range(len(cenas) - 1, -1, -1))):
        achou = False
        for i in ordem:
            if cenas[i]["tipo"] == tp:
                if achou:
                    cenas[i]["tipo"] = "degrau"
                achou = True
    return cenas


def _completar(cenas: list[dict]) -> list[dict]:
    """Depois de _forcar_estrutura o tipo pode ter mudado: garante os campos obrigatorios de cada tipo final."""
    for c in cenas:
        t = c["tipo"]
        cl = _clausulas(c["narracao"])
        if t == "degrau":
            if not c.get("objetos"):
                c["objetos"] = [{"tipo": "placa", "rotulo": curto(cl[0] if cl else "NOVA REGRA", 22).upper(), "lado": "auto", "gatilho": "", "icone": "exclamacao"}]
            c.setdefault("nivel", 0)
            c.setdefault("reacao", "nenhuma")
            c.setdefault("gatilho_reacao", "")
            c.setdefault("camera", "auto")
            c.setdefault("quebra", False)
        elif t == "punchline":
            c.setdefault("virada", "autoapelo")
            c.setdefault("gatilho", "")
            c.setdefault("texto_final", "")
            c.setdefault("reacao", "susto")
            c.setdefault("objetos", [])
        elif t == "chegada":
            c.setdefault("reacao", "alegria")
        elif t == "premissa":
            c.setdefault("gatilho", "")
    return cenas


def normalizar(r: dict, tema: str = "", canal: dict | None = None) -> dict:
    """Valida o roteiro+direcao inteiro. Levanta ValueError (-> nova tentativa) so se nao houver cenas aproveitaveis."""
    if not isinstance(r, dict):
        raise ValueError("a resposta nao e um objeto JSON")
    cenas_in = r.get("cenas")
    if not isinstance(cenas_in, list) or not cenas_in:
        raise ValueError("faltou a lista 'cenas'")
    n = len(cenas_in)
    ctx: dict = {}
    cenas = [x for x in (_cena(c, i, n, ctx) for i, c in enumerate(cenas_in)) if x]
    if len(cenas) < 5:
        raise ValueError(f"so {len(cenas)} cena(s) valida(s); preciso de pelo menos 5 com 'narracao' (premissa, missao, 1+ degraus, chegada, punchline)")
    cenas = _completar(_forcar_estrutura(cenas))
    if not any(c["tipo"] == "degrau" for c in cenas):
        cenas[len(cenas) // 2]["tipo"] = "degrau"
        cenas[len(cenas) // 2].update({"nivel": 1, "objetos": [], "reacao": "nenhuma", "camera": "auto", "quebra": False})
        cenas = _completar(cenas)
    # nivel dos degraus: se a IA nao deu, distribui 1..4 na ordem
    degraus = [c for c in cenas if c["tipo"] == "degrau"]
    for k, c in enumerate(degraus):
        if not c.get("nivel"):
            c["nivel"] = max(1, min(4, 1 + int(4 * k / max(1, len(degraus)))))
    reg = r.get("regra") if isinstance(r.get("regra"), dict) else {}
    texto_regra = curto(reg.get("texto") or (r.get("regra") if isinstance(r.get("regra"), str) else "") or cenas[0]["narracao"], 120)
    regra = {
        "texto": texto_regra,
        "curto": curto(reg.get("curto") or reg.get("selo") or texto_regra, 30).upper(),
        "palavra_proibida": curto(reg.get("palavra_proibida") or reg.get("verbo") or "", 20),
    }
    cid = r.get("cidade") if isinstance(r.get("cidade"), dict) else {}
    ruas = [curto(x, 22) for x in (cid.get("ruas") or []) if str(x).strip()][:6]
    cidade = {"nome": curto(cid.get("nome") or "", 40), "ruas": ruas or ["Rua Principal", "Rua do Meio", "Avenida Nova", "Travessa Curta"],
              "seed": int(sum(ord(ch) for ch in (tema or regra["curto"])) % 997) + 3}
    cam = r.get("caminhante") if isinstance(r.get("caminhante"), dict) else {}
    caminhante = {"nome": curto(cam.get("nome") or "Pip", 16), "item": _escolha(cam.get("item"), ITENS, {}, "sacola")}
    des = r.get("destino") if isinstance(r.get("destino"), dict) else {}
    destino = {"tipo": _escolha(des.get("tipo"), DESTINOS, ALIAS_DESTINO, "loja"), "nome": curto(des.get("nome") or "DESTINO", 22).upper()}
    cor = chave(r.get("cor_regra"))
    titulo = curto(r.get("titulo") or tema or "Nesta cidade", 95)
    return {
        "titulo": titulo,
        "descricao": str(r.get("descricao") or "").strip(),
        "tags": [curto(t, 30) for t in (r.get("tags") or []) if str(t).strip()][:15],
        "titulos_alternativos": [curto(t, 95) for t in (r.get("titulos_alternativos") or [])][:4],
        "gancho_texto": curto(r.get("gancho_texto") or cenas[0]["narracao"], 90),
        "texto_miniatura": curto(r.get("texto_miniatura") or regra["curto"], 28),
        "prompt_miniatura": str(r.get("prompt_miniatura") or ""),
        "regra": regra,
        "cidade": cidade,
        "caminhante": caminhante,
        "destino": destino,
        "cor_regra": cor if cor in CORES else "coral",
        "aviso": curto(r.get("aviso") or "uma cidade inventada", 40).lower(),
        "fatos_a_conferir": [curto(f, 160) for f in (r.get("fatos_a_conferir") or []) if str(f).strip()][:12],
        "cenas": cenas,
    }


def para_roteiro_fabrica(spec: dict) -> dict:
    """Forma que o resto da Fabrica espera (cv.validar_roteiro, publicacao, voz): cenas com 'narracao'."""
    r = {k: spec[k] for k in ("titulo", "descricao", "tags", "titulos_alternativos", "gancho_texto", "texto_miniatura", "prompt_miniatura") if k in spec}
    r["cenas"] = [dict(c, imagem=spec["titulo"], busca_stock="", visual="imagem") for c in spec["cenas"]]
    r["town"] = {"regra": spec.get("regra"), "fatos_a_conferir": spec.get("fatos_a_conferir", [])}
    return r
