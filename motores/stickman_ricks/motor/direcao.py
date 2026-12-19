"""Direção feita pelo MyHub: roteiro (fórmula Ricks), elenco/cenários/objetos e planos presos a PALAVRAS da narração.
A IA devolve só dados (JSON); nenhum código vindo dela é executado."""
from __future__ import annotations
import json, re
from . import vocab as V

COR = re.compile(r"^#[0-9a-fA-F]{6}$")


def prompt_biblia(titulo, texto, personagens=None, tipo=""):
    elenco_fixo = ""
    if personagens:
        linhas = "\n".join(f"  - id \"{p['id']}\" ({p['nome']}, {p['genero']}, {p['idade']})" for p in personagens)
        elenco_fixo = (f"\nELENCO OBRIGATÓRIO (use EXATAMENTE estes ids; o gênero e a idade já estão definidos, e a voz é escolhida por eles):\n{linhas}\n"
                       "Mulher: cabelo (bun, long, pigtails ou curly) e/ou vestido. Idoso: cabelo/bigode cinza (#c9c9c9), óculos ou chapéu. Criança: crianca=true. "
                       "Você pode acrescentar 1 ou 2 figurantes que só reagem (sem fala), com outros ids.\n")
    return f"""Você é o diretor de arte de um Short 3D toon (personagens "cabeça redonda" 2D dentro de cenários 3D).
Planeje elenco, cenários e objetos ESPECÍFICOS desta história. Nada genérico.

TÍTULO: {titulo}
NARRAÇÃO: {texto}
{elenco_fixo}
ELENCO: cada personagem com silhueta inconfundível (roupa + cor + chapéu/cabelo diferentes). Cores bem diferentes entre si.
 roupa: {V.ROUPAS} | chapeu (opcional): {V.CHAPEUS} | cabelo (opcional): {V.CABELOS} | oculos (opcional): {V.OCULOS}
CENARIOS: um para cada lugar da história (2 a 6). tipo "interior" ou "exterior"; ceu: {V.CEUS}.
 Futebol/pênalti/estádio: use "terreno":"campo" (gramado listrado com linhas, gol com rede e torcida na arquibancada aparecem sozinhos; NÃO coloque prédio, casa nem montanha).
 Cenário de esporte, ação ou espaço grande pode ter "enquadramento":"amplo" (a câmera fica mais aberta; só se aproxima nas falas).
 Use a luz como emoção: "dia" = seguro/comum, "entardecer" = tensão leve, "noite" = perigo ou intimidade.
 pecas disponíveis: {V.PECAS}
 Porta, janela, quadro e relógio ficam na parede (o motor cola na parede mais próxima). Cada cenário precisa ter as peças que a história usa (uma porta se alguém vai até a porta; uma mesa se há notebook ou papéis).
 Coordenadas em metros: x de -4 a 4 (esquerda/direita), z de -5 (fundo) a 2 (perto da câmera). Os atores ficam em z≈0:
 não coloque peça grande entre z=-0.8 e z=1 perto de x=0. Use 10 a 22 peças por cenário: fundo, meio e 2 em primeiro plano (z 1.2 a 2, |x| 1.3 a 2.2).
 placas: 1 ou 2 por cenário, texto curto (piada ou informação). No vídeo todo, 3 a 6 placas.
OBJETOS: cada coisa importante citada na narração que não esteja na lista de peças (ideias abstratas viram objeto com rótulo).
 Monte com 3 a 14 formas {V.FORMAS}. tam=[largura,altura,profundidade] em metros; pos=[x,y,z] relativo à BASE do objeto (y=0 é o chão);
 rot=[graus x,y,z]. Objeto inteiro entre 0.15 e 0.9 m (objetos grandes tapam o rosto dos personagens).

Responda SOMENTE JSON:
{{"elenco":[{{"id":"seu_ze","papel":"...","roupa":"apron","cor":"#aa3322","calca":"#334466","chapeu":"flatcap","cor_chapeu":"#6b5a48","cabelo":null,"cor_cabelo":null,"barba":null,"bigode":"#4a3222","oculos":null,"gravata":null,"crianca":false}}],
"cenarios":[{{"id":"padaria","tipo":"interior","ceu":"dia","cor_parede":"#e8c9a0","cor_chao":"#8a5a34",
"pecas":[{{"peca":"balcao","x":1.4,"z":-1.6,"escala":1.0,"cor":"#8a5a34","giro":0}}],"placas":[{{"texto":"PÃO QUENTE","x":0,"y":2.5,"z":-3.5,"cor":"#b8282b"}}]}}],
"objetos":[{{"id":"saco_de_pao","partes":[{{"forma":"caixa","tam":[0.35,0.45,0.22],"pos":[0,0.22,0],"rot":[0,0,0],"cor":"#c99a5a","brilho":false}}]}}]}}"""


def _lista_palavras(palavras, ini, fim, trechos):
    marc_ini = {t["i0"]: t for t in trechos if t["tipo"] in ("fala", "pensamento", "assinatura")}
    marc_fim = {t["i1"] for t in trechos if t["tipo"] in ("fala", "pensamento", "assinatura")}
    out = []
    for i in range(ini, fim):
        if i in marc_ini: out.append("<<ASSINATURA>>" if marc_ini[i]["tipo"] == "assinatura" else f"<<{marc_ini[i]['tipo'].upper()} de {marc_ini[i]['quem']}>>")
        out.append(f"{i}:{palavras[i]['p']}")
        if i in marc_fim: out.append("<<fim>>")
    return " ".join(out)


def prompt_planos(biblia, palavras, ini, fim, anterior, trechos=None, rotulos=True, ultimo=False):
    trechos = trechos or []
    ids = {k: [x["id"] for x in biblia[k]] for k in ("elenco", "cenarios", "objetos")}
    falas = [t for t in trechos if t["tipo"] in ("fala", "pensamento") and t["i0"] < fim and t["i1"] >= ini]
    engaja = [t for t in trechos if t.get("engaja") and t["i0"] < fim and t["i1"] >= ini]
    assin = [t for t in trechos if t["tipo"] == "assinatura" and t["i0"] < fim and t["i1"] >= ini]
    bloco_falas = ("\nFALAS neste trecho (só quem fala mexe a boca; isso é automático, NÃO existe campo 'falando'):\n" +
                   "\n".join(f"  - palavras {t['i0']}-{t['i1']}: {t['tipo']} de {t['quem']}: \"{t['texto'][:70]}\"" for t in falas) +
                   "\n  Durante cada fala o FALANTE aparece em cena e é o foco da câmera (close ou medio). Alguém reage em outro plano.\n") if falas else \
        "\nNeste trecho só há narração: os personagens não falam, apenas atuam e reagem com expressões.\n"
    rot = (f'\nrotulo (opcional, no máximo 1 a cada ~6 s, só para número, dia, regra, nível ou veredito): {{"texto":"80 KG","na_palavra":{ini},"estilo":"numero|regra|errado|certo"}}\n') if rotulos else ""
    fim_regra = "\nESTE trecho termina o vídeo: o ÚLTIMO plano é 'aberto' ou 'conjunto' e mostra juntos todos os elementos do conflito final (quem senta no chão usa sentado:\"chao\").\n" if ultimo else ""
    extra_txt = ""
    if engaja:
        extra_txt += (f"\nGANCHO DE LIKE nas palavras {engaja[0]['i0']}-{engaja[0]['i1']}: o herói aparece em close/medio com o celular na mão (na_mao: phone) e uma reação de quem acabou de fazer a piada. "
                      "O rótulo LIKE na tela é automático.\n")
    if assin:
        extra_txt += (f"\nASSINATURA nas palavras {assin[0]['i0']}-{assin[0]['i1']}: plano 'aberto' ou 'conjunto', herói e coadjuvantes voltados para a câmera, parte de CIMA do quadro livre "
                      "(o cartão de comentário aparece ali), sem objetos altos nem placas no meio da tela.\n")
    return f"""Você é o animador/câmera. Divida o trecho em PLANOS curtos (3 a 7 palavras cada, nunca mais de 8).
O que a palavra diz TEM que acontecer na tela naquela palavra. Cada substantivo e verbo importante precisa de imagem.

Elenco: {ids['elenco']}
Cenários: {ids['cenarios']}
Objetos: {ids['objetos']}
Último plano anterior: {json.dumps(anterior, ensure_ascii=False) if anterior else 'nenhum (este é o gancho: o frame 0 já mostra a ação)'}
PALAVRAS (índice:palavra): {_lista_palavras(palavras, ini, fim, trechos)}
{bloco_falas}{extra_txt}{fim_regra}
camera: {V.CAMERAS}  (alterne macro/aberto/close; nunca dois "medio" seguidos; mude de ambiente a cada 2 ou 3 planos quando a história permitir)
expr: {V.EXPR}
braços esq/dir: {V.BRACOS}
na_mao (opcional): {V.NA_MAO}
anim de objeto: {V.ANIMS}
efeitos: {V.EFEITOS}
AÇÕES DE CORPO ("acao" dentro de "mudancas", na palavra exata): {V.ACOES}. Goleiro que pula = mergulho_esq / mergulho_dir (esq/dir como o espectador vê); susto ou comemoração = pular_cima; tombo = cair.
Pênalti/campo: o goleiro fica perto do gol (z de -3.5 a -2.5), o cobrador perto da câmera (z de 0.3 a 1.2) e a bola é um objeto no chão perto dele; use planos abertos e só aproxime a câmera nas falas.
ATUAÇÃO: em plano close/medio dê 2 ou 3 "mudancas" de expressão (a cara muda a cada 0,3 a 0,8 s conforme o sentido). Piada ou virada => plano de reação de outro personagem.
LUGAR (o cenário é 3D de verdade; nada flutua):
- Todo objeto é APOIADO: em uma peça do cenário ("sobre":"peca:mesa"), na mão ("segurado_por") ou no chão ("sobre":"chao"). O motor encosta o objeto na peça mais próxima, então diga qual.
  Só use anim "flutuar" quando o objeto deve pairar DE PROPÓSITO (magia, tempo parado, ideia abstrata).
- PARTES de uma peça (maçaneta, trinco, tela, teclado, gaveta, ponteiro) NÃO são objetos. Para mostrar a maçaneta use camera "macro" com foco "peca:porta"; para a tela, foco "peca:computador".
- Para o personagem ir a um lugar use "perto":"peca:porta" (ele aparece ao lado da peça, de frente) ou "anda_para":"peca:porta". Nunca invente coordenadas para chegar numa peça.
- "sentado":true já coloca uma cadeira embaixo dele (não crie objeto de cadeira); "chao" usa um pufe baixo.
- Objetos pequenos que o personagem usa vão em "segurado_por" ou na_mao; nunca ponha objeto na frente do rosto de alguém.
Posições: atores com x entre -0.75 e 0.75 e z entre -1.2 e 0.5, separados por pelo menos 0.55. anda_para=[x,z] para caminhar;
entra="esquerda"|"direita" para entrar andando. "sentado": false | true (cadeira/sofá) | "chao". "mudancas" são ações no MEIO do plano, presas à palavra exata.{rot}
Primeiro plano começa na palavra {ini}. Todo plano tem ao menos um ator ou um objeto em foco.

Responda SOMENTE JSON:
{{"planos":[{{"palavra":{ini},"cenario":"id","camera":"close","foco":"id de ator ou objeto",
"atores":[{{"id":"..","x":-0.3,"z":0,"expr":"shock","esq":"up","dir":"point","na_mao":null,"anda_para":null,"perto":null,"entra":null,"sentado":false}}],
"objetos":[{{"id":"..","x":0.4,"y":0,"z":0.2,"escala":1,"anim":"cair","na_palavra":{ini},"para":null,"segurado_por":null,"sobre":"peca:mesa"}}],
"efeitos":[{{"tipo":"exclamacao","na_palavra":{ini},"em":"id"}}],
"mudancas":[{{"na_palavra":{ini + 2},"ator":"..","expr":"laugh","esq":"hip","dir":"up","acao":null}}]}}]}}"""


def _json(llm, prompt, validar, parse, log, nome):
    erro = ""
    for t in range(3):
        extra = f"\n\nSUA RESPOSTA ANTERIOR FOI REJEITADA: {erro}. Corrija e devolva o JSON completo." if erro else ""
        try:
            return validar(parse(llm(prompt + extra, True)))
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            erro = str(e)[:300]
            log(f"   {nome}: resposta inválida ({erro}); tentativa {t + 1}/3")
    raise RuntimeError(f"O MyHub não devolveu {nome} válido em 3 tentativas: {erro}")


def _num(v, a, b, d=0.0):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return d
    return max(a, min(b, v)) if v == v else d


def _cor(v, d):
    return v if isinstance(v, str) and COR.match(v) else d


def _um(v, lista, d):
    return v if v in lista else d


def _id(v):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(v).lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9_]+", "_", t).strip("_")[:40]


def _curto(texto, limite=44):
    """corta em fim de palavra (nunca no meio dela)."""
    t = re.sub(r"\s+", " ", str(texto)).strip()
    if len(t) <= limite: return t
    return t[:limite].rsplit(" ", 1)[0] if " " in t[:limite] else t[:limite]


def _peca_ref(v):
    """'peca:porta' / 'peca_porta' -> 'peca:porta' (se a peça existir no catálogo)."""
    m = re.match(r"peca[:_]([a-z0-9_]+)$", _id(v)) if v else None
    return f"peca:{m.group(1)}" if m and m.group(1) in V.PECAS else None


def validar_biblia(b, obrigatorios=None):
    if not b.get("elenco") or not b.get("cenarios"):
        raise ValueError("faltam 'elenco' ou 'cenarios'")
    elenco = []
    for i, e in enumerate(b["elenco"][:8]):
        elenco.append({"id": _id(e["id"]), "roupa": _um(e.get("roupa"), V.ROUPAS, "tee"),
                       "cor": _cor(e.get("cor"), ["#397e72", "#c45b48", "#2d3f64", "#e3a52d"][i % 4]), "calca": _cor(e.get("calca"), "#3b3f52"),
                       "chapeu": _um(e.get("chapeu"), V.CHAPEUS, None), "cor_chapeu": _cor(e.get("cor_chapeu"), "#6b5a48"),
                       "cabelo": _um(e.get("cabelo"), V.CABELOS, None), "cor_cabelo": _cor(e.get("cor_cabelo"), "#3a2a22"),
                       "barba": _cor(e.get("barba"), None), "bigode": _cor(e.get("bigode"), None), "gravata": _cor(e.get("gravata"), None),
                       "oculos": _um(e.get("oculos"), V.OCULOS, None), "crianca": bool(e.get("crianca"))})
    ja = {e["id"] for e in elenco}
    for p in obrigatorios or []:                 # personagem do roteiro que o MyHub esqueceu: desenho padrão por gênero/idade
        if p["id"] in ja: continue
        mulher, velho = p["genero"] == "mulher", p["idade"] == "idoso"
        elenco.append({"id": p["id"], "roupa": "dress" if mulher else "tee", "cor": "#8e44ad" if mulher else "#c45b48", "calca": "#3b3f52",
                       "chapeu": None if mulher else ("flatcap" if velho else None), "cor_chapeu": "#6b5a48", "cabelo": "long" if mulher else None,
                       "cor_cabelo": "#c9c9c9" if velho else "#3a2a22", "barba": None, "bigode": "#c9c9c9" if velho and not mulher else None,
                       "gravata": None, "oculos": "round" if velho else None, "crianca": p["idade"] == "crianca"})
    cenarios = []
    for c in b["cenarios"][:8]:
        pecas = [{"peca": p["peca"], "x": _num(p.get("x"), -7, 7), "z": _num(p.get("z"), -12, 2.5), "escala": _num(p.get("escala"), .3, 2.5, 1),
                  "cor": _cor(p.get("cor"), None), "giro": _num(p.get("giro"), -180, 180)}
                 for p in c.get("pecas", [])[:30] if p.get("peca") in V.PECAS]
        if c.get("tipo") == "interior":                                   # porta, janela, quadro e relógio nunca ficam no meio da sala
            for p in pecas:
                if p["peca"] in ("porta", "janela", "quadro", "relogio"):
                    d = {"fundo": abs(p["z"] + 4.94), "esq": abs(p["x"] + 4.94), "dir": abs(p["x"] - 4.94)}
                    w = min(d, key=d.get)
                    if w == "fundo": p["z"], p["giro"] = -4.94, 0.0
                    elif w == "esq": p["x"], p["giro"], p["z"] = -4.94, 90.0, max(-4.0, min(2.0, p["z"]))
                    else: p["x"], p["giro"], p["z"] = 4.94, 270.0, max(-4.0, min(2.0, p["z"]))
        campo = c.get("terreno") == "campo" or any(p["peca"] == "gol" for p in pecas)
        if len(pecas) < (3 if campo else 5):
            raise ValueError(f"cenário {c.get('id')} precisa de pelo menos {3 if campo else 5} peças da lista")
        if campo:                                                                # estádio: gol e torcida sempre; nada de prédio/casa/montanha
            pecas = [p for p in pecas if p["peca"] not in ("predio", "casa", "montanha", "carro")]
            if not any(p["peca"] == "gol" for p in pecas): pecas.append({"peca": "gol", "x": 0.0, "z": -5.3, "escala": 1.0, "cor": None, "giro": 0.0})
            if not any(p["peca"] == "arquibancada" for p in pecas): pecas.append({"peca": "arquibancada", "x": 0.0, "z": -9.5, "escala": 1.0, "cor": None, "giro": 0.0})
        cenarios.append({"id": _id(c["id"]), "terreno": "campo" if campo else None, "amplo": bool(campo or c.get("enquadramento") == "amplo"),
                         "tipo": _um(c.get("tipo"), ["interior", "exterior"], "exterior"), "ceu": _um(c.get("ceu"), V.CEUS, "dia"),
                         "cor_parede": _cor(c.get("cor_parede"), "#d7bfa2"), "cor_chao": _cor(c.get("cor_chao"), "#8a7a64"), "pecas": pecas,
                         "placas": [{"texto": _curto(p.get("texto", "")), "x": _num(p.get("x"), -3, 3), "y": _num(p.get("y"), 1, 3.8, 2.6),
                                     "z": -4.85 if _num(p.get("z"), -4.8, -2.6, -3) < -3.8 else _num(p.get("z"), -4.8, -2.6, -3), "cor": _cor(p.get("cor"), "#b8282b")}
                                    for p in c.get("placas", [])[:3] if p.get("texto")]})
    objetos = []
    for o in b.get("objetos", [])[:30]:
        partes = [{"forma": _um(p.get("forma"), V.FORMAS, "caixa"), "tam": [_num(v, .01, 2.5, .2) for v in (list(p.get("tam", [])) + [.2] * 3)[:3]],
                   "pos": [_num(v, -2, 3) for v in (list(p.get("pos", [])) + [0] * 3)[:3]],
                   "rot": [_num(v, -360, 360) for v in (list(p.get("rot", [])) + [0] * 3)[:3]],
                   "cor": _cor(p.get("cor"), "#c99a5a"), "brilho": bool(p.get("brilho"))} for p in o.get("partes", [])[:20]]
        if partes:
            objetos.append({"id": _id(o["id"]), "partes": partes})
    return {"elenco": elenco, "cenarios": cenarios, "objetos": objetos}


def validar_planos(r, biblia, ini, fim, lacunas):
    atores = {e["id"] for e in biblia["elenco"]}
    objs = {o["id"] for o in biblia["objetos"]}
    cens = [c["id"] for c in biblia["cenarios"]]
    planos = sorted((r.get("planos") or []), key=lambda p: int(p["palavra"]))
    if not planos:
        raise ValueError("lista 'planos' vazia")
    out = []
    for p in planos:
        w = max(ini, min(fim - 1, int(p["palavra"])))
        if out and w <= out[-1]["palavra"]:
            continue
        cen = _id(p.get("cenario"))
        if cen not in cens:
            lacunas.append(f"cenário desconhecido: {cen}")
            cen = out[-1]["cenario"] if out else cens[0]
        A, O, E, M = [], [], [], []
        for a in p.get("atores") or []:
            i = _id(a.get("id"))
            if i not in atores:
                lacunas.append(f"ator desconhecido: {i}")
                continue
            alvo = a.get("anda_para")
            ref = _peca_ref(alvo) if isinstance(alvo, str) else None
            A.append({"id": i, "perto": _peca_ref(a.get("perto")), "x": _num(a.get("x"), -1.8, 1.8), "z": _num(a.get("z"), -4.0, 1.5), "expr": _um(a.get("expr"), V.EXPR, "neutral"),
                      "esq": _um(a.get("esq"), V.BRACOS, "hang"), "dir": _um(a.get("dir"), V.BRACOS, "hang"), "na_mao": _um(a.get("na_mao"), V.NA_MAO, None),
                      "anda_para": ref or ([_num(alvo[0], -1.8, 1.8), _num(alvo[1], -4.0, 1.5)] if isinstance(alvo, list) and len(alvo) == 2 else None),
                      "entra": _um(a.get("entra"), ["esquerda", "direita"], None), "sentado": ("chao" if a.get("sentado") == "chao" else bool(a.get("sentado")))})
        for o in p.get("objetos") or []:
            i = _id(o.get("id"))
            if i not in objs:
                lacunas.append(f"objeto desconhecido: {i}")
                continue
            para = o.get("para")
            O.append({"id": i, "x": _num(o.get("x"), -2, 2, .4), "y": _num(o.get("y"), 0, 3.5), "z": _num(o.get("z"), -2.5, 1.2), "escala": _num(o.get("escala"), .3, 3, 1),
                      "anim": _um(o.get("anim"), V.ANIMS, "nenhum"), "na_palavra": int(_num(o.get("na_palavra"), ini, fim - 1, w)),
                      "para": [_num(v, -4, 4) for v in para[:3]] if isinstance(para, list) and len(para) >= 3 else None,
                      "segurado_por": _id(o["segurado_por"]) if _id(o.get("segurado_por")) in atores else None,
                      "sobre": _peca_ref(o.get("sobre")) or ("chao" if _id(o.get("sobre")) == "chao" else None)})
        for e in p.get("efeitos") or []:
            if e.get("tipo") in V.EFEITOS:
                E.append({"tipo": e["tipo"], "na_palavra": int(_num(e.get("na_palavra"), ini, fim - 1, w)), "em": _id(e.get("em"))})
        for m in p.get("mudancas") or []:
            if _id(m.get("ator")) in atores:
                M.append({"na_palavra": int(_num(m.get("na_palavra"), ini, fim - 1, w)), "ator": _id(m["ator"]),
                          "expr": _um(m.get("expr"), V.EXPR, None), "esq": _um(m.get("esq"), V.BRACOS, None), "dir": _um(m.get("dir"), V.BRACOS, None),
                          "acao": _um(m.get("acao"), V.ACOES, None)})
        rot = p.get("rotulo")
        R = {"texto": str(rot.get("texto", ""))[:22], "na_palavra": int(_num(rot.get("na_palavra"), ini, fim - 1, w)),
             "estilo": _um(rot.get("estilo"), ["numero", "regra", "errado", "certo"], "numero")} if isinstance(rot, dict) and rot.get("texto") else None
        if not A and not O:
            raise ValueError(f"plano na palavra {w} sem ator nem objeto")
        out.append({"palavra": w, "cenario": cen, "camera": _um(p.get("camera"), V.CAMERAS, "medio"), "foco": _id(p.get("foco")),
                    "atores": A, "objetos": O, "efeitos": E, "mudancas": M, "rotulo": R})
    out[0]["palavra"] = ini
    gaps = [b["palavra"] - a["palavra"] for a, b in zip(out, out[1:])] + [fim - out[-1]["palavra"]]
    if max(gaps) > 14:
        raise ValueError(f"há plano com {max(gaps)} palavras; use planos de 3 a 7 palavras (máximo 14) e cubra todo o trecho {ini}-{fim - 1}")
    return out


def dirigir(llm, titulo, palavras, parse, log, parcial=None, personagens=None, trechos=None, rotulos=True):
    """Salva o progresso em `parcial` a cada resposta do MyHub: se o MyHub cair (login expirado, timeout),
    rodar de novo continua do último lote em vez de recomeçar."""
    import json as _j
    from pathlib import Path as _P
    texto = " ".join(p["p"] for p in palavras)
    trechos = trechos or []
    estado = None
    if parcial and _P(parcial).is_file():
        try:
            estado = _j.loads(_P(parcial).read_text(encoding="utf-8"))
            if estado.get("n_palavras") != len(palavras): estado = None
        except (ValueError, OSError):
            estado = None
    def salva():
        if parcial: _P(parcial).write_text(_j.dumps(estado, ensure_ascii=False), encoding="utf-8")
    if estado:
        log(f"   retomando a direção salva: {len(estado['planos'])} planos prontos, continua da palavra {estado['proximo']}.")
    else:
        log("   diretor de arte: elenco, cenários e objetos desta história...")
        biblia = _json(llm, prompt_biblia(titulo, texto, personagens), lambda r: validar_biblia(r, personagens), parse, log, "elenco/cenários")
        estado = {"n_palavras": len(palavras), "biblia": biblia, "planos": [], "lacunas": [], "proximo": 0}
        salva()
    biblia, planos, lacunas = estado["biblia"], estado["planos"], estado["lacunas"]
    ini = estado["proximo"]
    while ini < len(palavras):
        fim = min(len(palavras), ini + 45)
        while fim < len(palavras) and fim - ini < 60 and not palavras[fim - 1]["p"].endswith((".", "!", "?")):
            fim += 1
        if len(palavras) - fim < 12:
            fim = len(palavras)
        log(f"   animador: planos das palavras {ini}-{fim - 1} de {len(palavras)}...")
        planos += _json(llm, prompt_planos(biblia, palavras, ini, fim, planos[-1] if planos else None, trechos, rotulos, ultimo=(fim >= len(palavras))),
                        lambda r: validar_planos(r, biblia, ini, fim, lacunas), parse, log, "planos")
        ini = estado["proximo"] = fim
        salva()
    return {"biblia": biblia, "planos": planos, "lacunas": lacunas}
