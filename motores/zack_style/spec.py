"""spec.py - catalogo fechado + validacao/REPARO local do JSON de direcao do motor Zack Style 3D.

Mesmo principio do Fern 3D e do Stickman: o MyHub so escreve DADOS (historia + cenas tipadas com elementos de um
catalogo fechado). O que vier torto, faltando ou fora do catalogo e consertado aqui, sem nova viagem ao MyHub.
Nunca ha HTML gerado por IA, entao nunca ha QA que recusa. So narracao vazia ou JSON ilegivel exigem nova tentativa.
"""
from __future__ import annotations

import re
import unicodedata

# ----------------------------------------------------------------------------------------------- catalogo fechado
BATIDAS = ["gancho", "faz", "vizinho", "mas", "voce_ve", "entao", "por_isso", "virada"]
ALIAS_BATIDA = {"hook": "gancho", "abertura": "gancho", "plano": "faz", "acao": "faz", "foil": "vizinho", "riso": "vizinho",
                "problema": "mas", "but": "mas", "ciencia": "voce_ve", "explicacao": "voce_ve", "porque": "voce_ve",
                "solucao": "entao", "conserto": "entao", "so": "entao", "thatswhy": "por_isso", "fato": "por_isso",
                "twist": "virada", "final": "virada", "fim": "virada"}

CENARIOS = ["quintal", "rua", "campo", "cidade", "praia", "interior"]
ALIAS_CENARIO = {"jardim": "quintal", "casa": "quintal", "quintal_casa": "quintal", "bairro": "rua", "estrada": "rua",
                 "fazenda": "campo", "natureza": "campo", "montanha": "campo", "urbano": "cidade", "centro": "cidade",
                 "mar": "praia", "oceano": "praia", "costa": "praia", "porto": "praia", "sala": "interior", "quarto": "interior",
                 "garagem": "interior", "fabrica": "interior", "porao": "interior", "escritorio": "interior"}
CLIMAS = ["dia", "nublado", "chuva", "tempestade", "noite", "entardecer"]
ALIAS_CLIMA = {"sol": "dia", "ensolarado": "dia", "claro": "dia", "tempo_bom": "dia", "cinza": "nublado", "chuvoso": "chuva",
               "temporal": "tempestade", "tornado": "tempestade", "tormenta": "tempestade", "escuro": "noite", "madrugada": "noite",
               "por_do_sol": "entardecer", "tarde": "entardecer"}
CAMERAS = ["empurra", "afasta", "desliza_esq", "desliza_dir", "desce", "sobe", "fixa"]
ALIAS_CAMERA = {"push": "empurra", "zoom_in": "empurra", "aproxima": "empurra", "pull": "afasta", "zoom_out": "afasta",
                "esq": "desliza_esq", "esquerda": "desliza_esq", "dir": "desliza_dir", "direita": "desliza_dir",
                "baixo": "desce", "cima": "sobe", "parada": "fixa", "estatica": "fixa"}
POS = ["esq", "centro_esq", "centro", "centro_dir", "dir"]
ALIAS_POS = {"esquerda": "esq", "esquerdo": "esq", "left": "esq", "direita": "dir", "direito": "dir", "right": "dir", "meio": "centro",
             "center": "centro", "centro_esquerda": "centro_esq", "centro_direita": "centro_dir", "esq_centro": "centro_esq",
             "dir_centro": "centro_dir", "meio_esq": "centro_esq", "meio_dir": "centro_dir"}
NIVEIS = ["ceu", "alto", "solo", "raso", "medio", "fundo"]
ALIAS_NIVEL = {"ar": "ceu", "topo": "alto", "telhado": "alto", "chao": "solo", "superficie": "solo", "gramado": "solo",
               "embaixo": "medio", "subsolo": "medio", "enterrado": "medio", "profundo": "fundo", "fundo_do_buraco": "fundo",
               "subsolo_raso": "raso", "subsolo_fundo": "fundo"}
PALETA = {"vermelho": "#d93a3a", "azul": "#2f6fd6", "azul_claro": "#7fb8e8", "verde": "#3fa34d", "verde_escuro": "#2f6b3a",
          "amarelo": "#f2c230", "laranja": "#f08a24", "roxo": "#8450c4", "rosa": "#ee8fb5", "branco": "#f1f1ee",
          "preto": "#26262b", "cinza": "#8d9299", "cinza_escuro": "#4d5258", "marrom": "#7a5232", "bege": "#d9c29a",
          "ciano": "#35b7c9", "castanho": "#5a3a22", "loiro": "#e0b85a", "ruivo": "#b5502a", "grisalho": "#b9b9bd"}
ALIAS_COR = {"red": "vermelho", "blue": "azul", "green": "verde", "yellow": "amarelo", "orange": "laranja", "purple": "roxo",
             "pink": "rosa", "white": "branco", "black": "preto", "gray": "cinza", "grey": "cinza", "brown": "marrom",
             "dark_green": "verde_escuro", "light_blue": "azul_claro", "azul_claro": "azul_claro", "cinzento": "cinza",
             "violeta": "roxo", "dourado": "amarelo", "ouro": "amarelo", "careca": "", "calvo": ""}
TIPOS = ["pessoa", "casa", "predio", "carro", "caminhao", "container", "piscina", "agua", "buraco", "monte_terra", "bloco", "laje",
         "tubo", "tanque", "guindaste", "escavadeira", "arvore", "rocha", "cerca", "poste", "escotilha", "escada", "bola", "barco",
         "navio", "aviao", "seta", "nuvem", "sol", "raio", "caixa", "lampada", "balao", "gelo", "coluna", "chuva", "movel",
         "poco", "camada", "sonda", "bomba", "fonte"]
ALIAS_TIPO = {"person": "pessoa", "homem": "pessoa", "mulher": "pessoa", "personagem": "pessoa", "heroi": "pessoa", "vizinho": "pessoa",
              "crianca": "pessoa", "trabalhador": "pessoa", "house": "casa", "residencia": "casa", "mansao": "casa", "building": "predio",
              "edificio": "predio", "arranha_ceu": "predio", "torre": "predio", "car": "carro", "automovel": "carro", "onibus": "caminhao",
              "truck": "caminhao", "conteiner": "container", "contêiner": "container", "pool": "piscina", "lago": "agua", "water": "agua",
              "mar": "agua", "oceano": "agua", "rio": "agua", "enchente": "agua", "inundacao": "agua", "hole": "buraco", "cova": "buraco",
              "escavacao": "buraco", "fossa": "buraco", "terra": "monte_terra", "terra_solta": "monte_terra",
              "aterro": "monte_terra", "monte": "monte_terra", "concreto": "bloco", "bloco_de_concreto": "bloco", "block": "bloco",
              "slab": "laje", "fundacao": "laje", "radier": "laje", "base": "laje", "cano": "tubo", "pipe": "tubo", "tubulacao": "tubo",
              "duto": "tubo", "tank": "tanque", "reservatorio": "tanque", "caixa_dagua": "tanque", "silo": "tanque", "crane": "guindaste",
              "grua": "guindaste", "excavator": "escavadeira", "retroescavadeira": "escavadeira", "trator": "escavadeira", "tree": "arvore",
              "planta": "arvore", "rock": "rocha", "pedra": "rocha", "fence": "cerca", "muro": "cerca", "pole": "poste",
              "luz_poste": "poste", "hatch": "escotilha", "porta": "escotilha", "alcapao": "escotilha", "stairs": "escada", "degrau": "escada",
              "ball": "bola", "bola_de_praia": "bola", "boat": "barco", "ship": "navio", "cargueiro": "navio", "plane": "aviao",
              "aeronave": "aviao", "arrow": "seta", "flecha": "seta", "cloud": "nuvem", "sun": "sol", "lightning": "raio",
              "relampago": "raio", "box": "caixa", "caixote": "caixa", "caixa_papelao": "caixa", "lamp": "lampada", "luz": "lampada",
              "balloon": "balao", "ice": "gelo", "iceberg": "gelo", "pillar": "coluna", "pilar": "coluna", "viga": "coluna",
              "estaca": "coluna", "rain": "chuva", "furniture": "movel", "cama": "movel", "mesa": "movel", "sofa": "movel",
              "estante": "movel", "geladeira": "movel",
              "poco_artesiano": "poco", "revestimento": "poco", "furo": "poco", "cano_vertical": "poco", "tubo_vertical": "poco", "poco_tubular": "poco",
              "perfuratriz": "sonda", "haste": "sonda", "broca": "sonda", "drill": "sonda", "sonda_de_perfuracao": "sonda", "torre_de_perfuracao": "sonda",
              "motobomba": "bomba", "pump": "bomba", "bomba_dagua": "bomba", "bomba_submersa": "bomba",
              "jorro": "fonte", "chafariz": "fonte", "geiser": "fonte", "jato": "fonte", "agua_jorrando": "fonte", "esguicho": "fonte",
              "estrato": "camada", "layer": "camada", "lencol_freatico": "camada", "lencol": "camada", "camada_do_solo": "camada",
              "aquifero": "camada", "argila": "camada", "areia": "camada", "cascalho": "camada", "rocha_dura": "camada", "substrato": "camada"}
MATERIAIS = ["areia", "argila", "rocha", "cascalho", "aquifero", "terra"]
ALIAS_MATERIAL = {"sand": "areia", "arenoso": "areia", "clay": "argila", "argiloso": "argila", "pedra": "rocha", "rock": "rocha", "basalto": "rocha",
                  "granito": "rocha", "gravel": "cascalho", "brita": "cascalho", "agua": "aquifero", "aquifera": "aquifero", "lencol": "aquifero",
                  "saturada": "aquifero", "saturado": "aquifero", "solo": "terra", "dirt": "terra", "impermeavel": "argila", "permeavel": "areia"}
PAPEIS_PESSOA = {"heroi": "heroi", "voce": "heroi", "protagonista": "heroi", "hero": "heroi", "vizinho": "vizinho", "neighbor": "vizinho",
                 "rival": "vizinho", "trabalhador": "trabalhador", "operario": "trabalhador", "worker": "trabalhador", "crianca": "crianca",
                 "kid": "crianca", "figurante": "figurante", "extra": "figurante", "engenheiro": "trabalhador", "mulher": "figurante",
                 "multidao": "figurante"}
ANIMS_ENTRADA = ["aparece", "entra_esq", "entra_dir", "cai", "sobe", "desce", "cresce", "enche"]
ANIMS_ACAO = ["treme", "balanca", "flutua", "gira", "racha", "cede", "afunda", "destaca", "esvazia", "ri", "aponta", "acena",
              "assusta", "trabalha", "anda", "comemora", "pula", "estoura"]
ANIMS = ANIMS_ENTRADA + ANIMS_ACAO
ALIAS_ANIM = {"surge": "aparece", "pop": "aparece", "entra": "entra_esq", "chega": "entra_esq", "entra_esquerda": "entra_esq",
              "entra_direita": "entra_dir", "queda": "cai", "cair": "cai", "drop": "cai", "emerge": "sobe", "levanta": "sobe", "subir": "sobe",
              "levitar": "flutua", "boia": "flutua", "baixar": "desce", "descer": "desce", "lowering": "desce", "crescer": "cresce",
              "encher": "enche", "inunda": "enche", "enchendo": "enche", "tremer": "treme", "chacoalha": "treme", "vibra": "treme",
              "sacode": "treme", "balancar": "balanca", "oscila": "balanca", "girar": "gira", "rodar": "gira", "rachar": "racha",
              "trinca": "racha", "quebra": "racha", "ceder": "cede", "afundar": "afunda", "afunda_no_chao": "afunda", "desmorona": "cede",
              "deforma": "cede", "colapsa": "cede", "destacar": "destaca", "brilha": "destaca", "pisca": "destaca", "secar": "esvazia",
              "drena": "esvazia", "esvaziar": "esvazia", "rir": "ri", "gargalha": "ri", "risada": "ri", "laugh": "ri", "apontar": "aponta",
              "acenar": "acena", "tchau": "acena", "espanto": "assusta", "susto": "assusta", "choque": "assusta", "surpreso": "assusta",
              "trabalhar": "trabalha", "martela": "trabalha", "cava": "trabalha", "caminha": "anda", "anda_para_frente": "anda",
              "celebra": "comemora", "vibrando": "comemora", "salta": "pula", "pulo": "pula", "explode": "estoura", "estourar": "estoura",
              "": ""}
DUR_PADRAO = {"aparece": 0.5, "entra_esq": 1.1, "entra_dir": 1.1, "cai": 0.8, "sobe": 1.6, "desce": 1.8, "cresce": 0.9, "enche": 2.4,
              "treme": 1.6, "balanca": 1.8, "flutua": 1.6, "gira": 1.6, "racha": 1.4, "cede": 1.6, "afunda": 1.6, "destaca": 1.4,
              "esvazia": 2.2, "ri": 1.8, "aponta": 1.6, "acena": 1.6, "assusta": 1.0, "trabalha": 2.0, "anda": 1.6, "comemora": 1.8,
              "pula": 0.9, "estoura": 0.7}
# animacao padrao quando o MyHub omite/erra
ANIM_PADRAO_TIPO = {"pessoa": "aparece", "agua": "enche", "buraco": "aparece", "chuva": "aparece"}
# nivel padrao por tipo (onde o objeto "mora" quando o MyHub nao diz)
NIVEL_PADRAO = {"nuvem": "ceu", "sol": "ceu", "aviao": "ceu", "balao": "ceu", "raio": "ceu", "lampada": "medio", "escotilha": "solo"}
LIMITE_ELEMENTOS = 11
PAPEL_PADRAO_CENA = ["heroi"]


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


def _num(v, a, b, d):
    try:
        v = float(v)
        return max(a, min(b, v)) if v == v else d
    except (TypeError, ValueError):
        return d


def _bool(v, d=False):
    if isinstance(v, bool):
        return v
    if v is None:
        return d
    return str(v).strip().lower() in ("1", "true", "sim", "yes", "s", "y", "verdadeiro")


def _enum(v, validos, alias, padrao=None):
    k = chave(v)
    k = alias.get(k, k)
    return k if k in validos else padrao


def cor_hex(v, padrao=None):
    """aceita nome da paleta, alias em ingles ou #rrggbb. Devolve '#rrggbb' ou padrao."""
    if v is None or v == "":
        return padrao
    s = str(v).strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", s):
        return s.lower()
    k = chave(s)
    k = ALIAS_COR.get(k, k)
    return PALETA.get(k, padrao)


def cor_nome(v, padrao=None):
    k = chave(v)
    k = ALIAS_COR.get(k, k)
    return k if k in PALETA else padrao


# ------------------------------------------------------------------------------------------------- elenco / objetos
ELENCO_PADRAO = {
    "heroi": {"camisa": "vermelho", "calca": "cinza_escuro", "cabelo": "castanho", "pele": "#e8b48c", "barba": True},
    "vizinho": {"camisa": "azul_claro", "calca": "bege", "cabelo": "grisalho", "pele": "#e0a982", "bigode": True, "gordo": True, "careca": True},
    "trabalhador": {"camisa": "laranja", "calca": "azul", "cabelo": "preto", "pele": "#c98f66", "capacete": "amarelo"},
    "crianca": {"camisa": "verde", "calca": "azul", "cabelo": "loiro", "pele": "#f0c0a0", "pequeno": True},
    "figurante": {"camisa": "roxo", "calca": "preto", "cabelo": "marrom", "pele": "#d9a07a"},
}


def _pessoa_cfg(d, base):
    d = d if isinstance(d, dict) else {}
    out = dict(base)
    for k_in, k_out in (("camisa", "camisa"), ("calca", "calca"), ("cabelo", "cabelo"), ("capacete", "capacete"), ("chapeu", "chapeu")):
        if d.get(k_in) not in (None, "", False):
            c = cor_hex(d.get(k_in), None)
            if c:
                out[k_out] = d.get(k_in) if cor_nome(d.get(k_in)) else c
    pele = cor_hex(d.get("pele"), None)
    if pele:
        out["pele"] = pele
    for k in ("barba", "bigode", "gordo", "careca", "pequeno", "oculos"):
        if k in d:
            out[k] = _bool(d.get(k))
    if str(d.get("cabelo", "")).strip().lower() in ("careca", "calvo", "sem", "nenhum"):
        out["careca"] = True
    return out


def normalizar_elenco(r_elenco) -> dict:
    out = {k: dict(v) for k, v in ELENCO_PADRAO.items()}
    if isinstance(r_elenco, dict):
        for nome, d in r_elenco.items():
            papel = PAPEIS_PESSOA.get(chave(nome), chave(nome)) or "figurante"
            out[papel] = _pessoa_cfg(d, out.get(papel, out["figurante"]))
    return out


def normalizar_objetos(r_obj) -> dict:
    """objetos recorrentes (a casa do heroi, o container, uma camada de solo...). Cada um vira um 'molde' de elemento reaproveitado por 'ref'.
    Todos os campos do molde sao herdados (nivel, material, profundidade, tela...), o elemento que usa 'ref' so sobrescreve o que informar."""
    out = {}
    if isinstance(r_obj, dict):
        for nome, d in r_obj.items():
            if isinstance(d, dict):
                tipo_raw = chave(d.get("tipo"))
                tipo = _enum(d.get("tipo"), TIPOS, ALIAS_TIPO)
                if tipo and tipo != "pessoa":
                    molde = {k: v for k, v in d.items() if k not in ("ref", "objeto", "pos", "posicao", "gatilho") and v not in (None, "")}
                    molde["tipo"] = tipo_raw if tipo_raw in ALIAS_TIPO and ALIAS_TIPO[tipo_raw] == tipo else tipo
                    out[chave(nome)] = molde
    return out


# ----------------------------------------------------------------------------------------------------- elementos
def _elemento(e, ctx):
    if not isinstance(e, dict):
        return None
    e = dict(e)
    ref = chave(e.get("ref") or e.get("objeto"))
    if ref and ref in ctx["objetos"]:
        base = dict(ctx["objetos"][ref])
        base.update({k: v for k, v in e.items() if v not in (None, "")})
        e = base
    tipo = _enum(e.get("tipo"), TIPOS, ALIAS_TIPO)
    papel_raw = e.get("papel") or e.get("personagem") or ""
    if tipo is None and chave(e.get("tipo")) in PAPEIS_PESSOA:     # "tipo":"vizinho" -> pessoa/vizinho
        papel_raw, tipo = e.get("tipo"), "pessoa"
    if tipo is None and chave(papel_raw) in PAPEIS_PESSOA:
        tipo = "pessoa"
    if tipo is None and ref:
        return None
    if tipo is None:
        return None
    out = {"tipo": tipo}
    out["pos"] = _enum(e.get("pos") or e.get("posicao"), POS, ALIAS_POS, None)
    out["nivel"] = _enum(e.get("nivel") or e.get("camada"), NIVEIS, ALIAS_NIVEL, NIVEL_PADRAO.get(tipo, "solo"))
    out["escala"] = round(_num(e.get("escala"), 0.35, 3.0, 1.0), 2)
    for k_in in ("cor", "cor2", "cor_telhado"):
        n = cor_nome(e.get(k_in))
        c = cor_hex(e.get(k_in))
        if c:
            out[k_in] = n or c
    anim = _enum(e.get("anim") or e.get("animacao") or e.get("acao"), ANIMS, ALIAS_ANIM, None)
    out["anim"] = anim or ANIM_PADRAO_TIPO.get(tipo, "")
    out["gatilho"] = curto(e.get("gatilho"), 40)
    out["dur"] = round(_num(e.get("dur") or e.get("duracao"), 0.3, 6.0, DUR_PADRAO.get(out["anim"], 1.2)), 2)
    lado = chave(e.get("lado") or e.get("olha"))
    out["lado"] = "esq" if lado in ("esq", "esquerda", "left") else ("dir" if lado in ("dir", "direita", "right") else "")
    out["n"] = int(_num(e.get("n") or e.get("quantidade"), 1, 12, 1))
    out["largura"] = round(_num(e.get("largura"), 0.5, 20, 0), 2)
    out["profundidade"] = round(_num(e.get("profundidade") or e.get("altura"), 0.5, 14, 0), 2)
    out["andares"] = int(_num(e.get("andares"), 1, 12, 0))
    out["corte"] = _bool(e.get("corte"), False)
    out["cheio"] = round(_num(e.get("cheio") if e.get("cheio") is not None else e.get("nivel_agua"), 0, 1, -1), 2)
    out["dir"] = _enum(e.get("dir") or e.get("direcao"), ["cima", "baixo", "esq", "dir"], {"up": "cima", "down": "baixo", "left": "esq", "right": "dir", "esquerda": "esq", "direita": "dir"}, "baixo")
    mat_raw = chave(e.get("material")) or ("" if chave(e.get("tipo")) in TIPOS else chave(e.get("tipo")))
    out["material"] = _enum(mat_raw, MATERIAIS, ALIAS_MATERIAL, "")
    if tipo == "camada" and not out["material"]:
        out["material"] = {"azul": "aquifero", "azul_claro": "aquifero", "marrom": "argila", "bege": "areia", "cinza": "rocha"}.get(cor_nome(e.get("cor")) or "", "areia")
    ori = chave(e.get("orient") or e.get("orientacao") or e.get("direcao_tubo"))
    ori = {"vertical": "vertical", "v": "vertical", "em_pe": "vertical", "horizontal": "horizontal", "h": "horizontal", "deitado": "horizontal"}.get(ori, "")
    if tipo == "tubo":      # reparo: tubo sem comprimento, enterrado ou com altura, e quase sempre um cano VERTICAL (poco, coluna d'agua)
        if not ori:
            ori = "vertical" if (not _num(e.get("largura"), 0, 99, 0) and (out["nivel"] in ("raso", "medio", "fundo") or _num(e.get("profundidade") or e.get("altura"), 0, 99, 0))) else "horizontal"
        out["orient"] = ori
        if ori == "vertical":      # cano vertical = revestimento de poco: vira 'poco' (translucido, com coluna d'agua, tela e selo)
            antigo = out["nivel"]
            tipo = out["tipo"] = "poco"
            out["nivel"] = "solo"
            if not out["profundidade"]:
                out["profundidade"] = {"raso": 3.4, "medio": 4.9, "fundo": 6.4}.get(antigo, 6.2)
            ctx["avisos"].append(f"cena {ctx['cena_n']}: 'tubo' vertical virou 'poco'")
    out["tela"] = _bool(e.get("tela"), False)
    out["vedacao"] = _bool(e.get("vedacao") if e.get("vedacao") is not None else e.get("selo"), False)
    out["furo"] = _bool(e.get("furo") if e.get("furo") is not None else e.get("sem_revestimento"), False)
    carga = _enum(e.get("carga"), ["container", "bloco", "caixa", "laje", "carro", "tanque", "coluna", "caminhao"], {"conteiner": "container", "contêiner": "container"}, "")
    out["carga"] = carga if tipo == "guindaste" else ""
    out["estado"] = _enum(e.get("estado"), ["aberto", "fechado"], {"cavado": "aberto", "tampado": "fechado", "coberto": "fechado", "cheio": "fechado"}, "aberto")
    if tipo == "pessoa":
        papel = PAPEIS_PESSOA.get(chave(papel_raw), None)
        if papel is None:
            papel = "heroi" if ctx.get("pessoas_cena", 0) == 0 else "figurante"
        out["papel"] = papel
        cfg = _pessoa_cfg(e, ctx["elenco"].get(papel, ctx["elenco"]["figurante"]))
        out["look"] = cfg
        ctx["pessoas_cena"] = ctx.get("pessoas_cena", 0) + 1
        if out["anim"] in ("treme", "balanca", "flutua", "gira", "racha", "cede", "afunda", "esvazia", "enche", "sobe", "desce", "cai"):
            out["anim"] = out["anim"] if out["anim"] in ("cai", "afunda", "flutua", "sobe", "desce", "treme") else "aparece"
    else:
        # anims de pessoa em objeto nao fazem sentido
        if out["anim"] in ("ri", "aponta", "acena", "assusta", "trabalha", "anda", "comemora"):
            out["anim"] = "aparece"
    if tipo == "agua":
        if out["anim"] in ("sobe", "flutua", "cresce"):
            out["anim"] = "enche"
            ctx["avisos"].append(f"cena {ctx['cena_n']}: agua com '{e.get('anim')}' virou 'enche'")
        elif out["anim"] in ("desce", "afunda"):
            out["anim"] = "esvazia"
        elif out["anim"] not in ("enche", "esvazia", "aparece", ""):
            out["anim"] = "aparece"
    if tipo in ("poco", "fonte", "bomba") and not e.get("pos") and not e.get("posicao"):
        out["pos"] = None     # fica alinhado com a haste da sonda / o poco da cena (resolvido no runtime)
    if tipo == "poco" and out["anim"] in ("", "aparece") and out["cheio"] < 0:
        out["cheio"] = 0.0
    if tipo == "agua" and out["cheio"] < 0:
        out["cheio"] = 1.0
    if tipo == "seta" and out["anim"] == "":
        out["anim"] = "destaca"
    if tipo == "bola" and out["anim"] in ("", "aparece"):
        out["anim"] = "flutua"
    return out


def _cena(c, i, ctx):
    if not isinstance(c, dict):
        return None
    narr = re.sub(r"\s+", " ", str(c.get("narracao") or c.get("fala") or c.get("texto_narracao") or "")).strip()
    if not narr:
        return None
    out = {"narracao": narr}
    out["batida"] = _enum(c.get("batida") or c.get("beat"), BATIDAS, ALIAS_BATIDA, "")
    cen = _enum(c.get("cenario"), CENARIOS, ALIAS_CENARIO, None)
    out["cenario"] = cen or ctx["cenario"]
    ctx["cenario"] = out["cenario"]
    clima = _enum(c.get("clima"), CLIMAS, ALIAS_CLIMA, None)
    out["clima"] = clima or ctx["clima"]
    ctx["clima"] = out["clima"] if clima else ctx["clima"]
    out["corte"] = _bool(c.get("corte"), out["cenario"] != "interior")
    out["camera"] = _enum(c.get("camera"), CAMERAS, ALIAS_CAMERA, None) or CAMERAS[i % 4]
    out["foco_pos"] = _enum(c.get("foco") or c.get("foco_pos"), POS, ALIAS_POS, None) or ""
    ctx["pessoas_cena"] = 0
    ctx["cena_n"] = i + 1
    els = []
    for e in (c.get("elementos") or c.get("itens") or [])[:LIMITE_ELEMENTOS + 4]:
        ee = _elemento(e, ctx)
        if ee:
            els.append(ee)
    els = els[:LIMITE_ELEMENTOS]
    if not els:     # reparo: cena sem elementos validos vira o heroi em cena
        ctx["pessoas_cena"] = 1
        els = [{"tipo": "pessoa", "pos": "centro", "nivel": "solo", "escala": 1.2, "anim": "aparece", "gatilho": "", "dur": 0.5,
                "lado": "", "n": 1, "largura": 0, "profundidade": 0, "andares": 0, "corte": False, "cheio": -1, "dir": "baixo",
                "estado": "aberto", "papel": "heroi", "look": dict(ctx["elenco"]["heroi"])}]
    out["elementos"] = els
    if any(x["tipo"] in ("camada", "poco", "buraco") for x in els) and out["cenario"] != "interior" and not out["corte"]:
        out["corte"] = True
        ctx["avisos"].append(f"cena {i + 1}: 'corte' ligado (tem poco/camada/buraco, que so aparecem no corte do solo)")
    return out


def normalizar(r: dict, tema: str = "", canal: dict | None = None) -> dict:
    """Valida a historia+direcao inteira. Levanta ValueError (-> nova tentativa) so se nao houver cenas aproveitaveis."""
    if not isinstance(r, dict):
        raise ValueError("a resposta nao e um objeto JSON")
    cenas_in = r.get("cenas")
    if not isinstance(cenas_in, list) or not cenas_in:
        raise ValueError("faltou a lista 'cenas'")
    ctx = {"elenco": normalizar_elenco(r.get("elenco")), "objetos": normalizar_objetos(r.get("objetos")),
           "cenario": _enum(r.get("cenario"), CENARIOS, ALIAS_CENARIO, "quintal"), "clima": "dia", "pessoas_cena": 0, "avisos": [], "cena_n": 0}
    cenas = []
    for i, c in enumerate(cenas_in):
        cc = _cena(c, len(cenas), ctx)
        if cc:
            cenas.append(cc)
    if len(cenas) < 5:
        raise ValueError(f"so {len(cenas)} cena(s) valida(s); preciso de pelo menos 5 com 'narracao' (o formato pede 12 a 20)")
    cenas[0]["batida"] = cenas[0]["batida"] or "gancho"
    cenas[-1]["batida"] = cenas[-1]["batida"] or "virada"
    titulo = curto(r.get("titulo") or tema or "Como funciona", 95)
    return {
        "titulo": titulo,
        "descricao": str(r.get("descricao") or "").strip(),
        "tags": [curto(t, 30) for t in (r.get("tags") or []) if str(t).strip()][:15],
        "titulos_alternativos": [curto(t, 95) for t in (r.get("titulos_alternativos") or [])][:4],
        "gancho_texto": curto(r.get("gancho_texto") or cenas[0]["narracao"], 90),
        "texto_miniatura": curto(r.get("texto_miniatura") or "", 28),
        "prompt_miniatura": str(r.get("prompt_miniatura") or ""),
        "fato_real": curto(r.get("fato_real") or "", 200),
        "fatos_a_conferir": [curto(f, 160) for f in (r.get("fatos_a_conferir") or []) if str(f).strip()][:12],
        "elenco": ctx["elenco"],
        "cenas": cenas,
        "avisos": ctx["avisos"][:30],
    }


def para_roteiro_fabrica(spec: dict) -> dict:
    """Forma que o resto da Fabrica espera (cv.validar_roteiro, publicacao, voz): cenas com 'narracao'."""
    r = {k: spec[k] for k in ("titulo", "descricao", "tags", "titulos_alternativos", "gancho_texto", "texto_miniatura", "prompt_miniatura") if k in spec}
    r["cenas"] = [dict(narracao=c["narracao"], imagem=spec["titulo"], busca_stock="", visual="imagem") for c in spec["cenas"]]
    r["zack"] = {"fato_real": spec.get("fato_real", ""), "fatos_a_conferir": spec.get("fatos_a_conferir", [])}
    return r
