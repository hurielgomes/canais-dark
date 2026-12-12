"""Direção feita pelo MyHub: roteiro (fórmula Ricks), elenco/cenários/objetos e planos presos a PALAVRAS da narração.
A IA devolve só dados (JSON); nenhum código vindo dela é executado."""
from __future__ import annotations
import json, re
from . import vocab as V

COR = re.compile(r"^#[0-9a-fA-F]{6}$")


def prompt_roteiro(canal, tema, duracao, anteriores):
    n = max(110, min(250, int(duracao * 3.1)))
    return f"""Escreva o roteiro de UM Short no estilo do canal Ricks Clips, em {canal.get('idioma','português do Brasil')}.
TEMA: {tema}
TOM DO CANAL: {canal.get('tom','')}
TAMANHO: cerca de {n} palavras.

REGRAS OBRIGATÓRIAS (style kit):
- É uma HISTÓRIA, nunca uma aula: uma pessoa específica, um truque ou problema e uma virada.
- Frase 1 = gancho de 8 a 20 palavras: ação + detalhe absurdo (contexto, expectativa e quebra).
- Estrutura: gancho; contexto ("Veja bem,"); o herói é zoado em falas curtas entre aspas; escalada com marcadores de tempo
  ("Semanas depois..."); um momento "Peraí, ...?"; virada; "Veja bem," + uma analogia do dia a dia; imagem física final que volta ao gancho.
- Presente, frases curtas, números específicos, uma piada a cada 10 s.
- CADA oração precisa ser FILMÁVEL: um verbo que o personagem executa ou uma coisa que a câmera mostra.
- SEM CTA, sem pergunta para comentários, sem despedida. A última palavra encerra o vídeo.
- Não apresente ficção como fato real. Não repita: {', '.join(anteriores[-12:]) or 'nenhum'}.

Responda SOMENTE JSON:
{{"titulo":"até 65 caracteres","descricao":"2 frases","tags":["..."],"texto_miniatura":"até 4 palavras",
"cenas":[{{"narracao":"1 ou 2 frases"}}]}}"""


def prompt_biblia(titulo, texto):
    return f"""Você é o diretor de arte de um Short 3D toon (personagens "cabeça redonda" 2D dentro de cenários 3D).
Planeje elenco, cenários e objetos ESPECÍFICOS desta história. Nada genérico.

TÍTULO: {titulo}
NARRAÇÃO: {texto}

ELENCO: elenco NOVO para este vídeo, 2 a 6 personagens (inclua figurantes que reagem). Cores bem diferentes entre si.
 roupa: {V.ROUPAS} | chapeu (opcional): {V.CHAPEUS} | cabelo (opcional): {V.CABELOS} | oculos (opcional): {V.OCULOS}
CENARIOS: um para cada lugar da história (2 a 6). tipo "interior" ou "exterior"; ceu: {V.CEUS}.
 pecas disponíveis: {V.PECAS}
 Coordenadas em metros: x de -4 a 4 (esquerda/direita), z de -5 (fundo) a 2 (perto da câmera). Os atores ficam em z≈0:
 não coloque peça grande entre z=-0.8 e z=1 perto de x=0. Use 10 a 22 peças por cenário: fundo, meio e 2 em primeiro plano (z 1.2 a 2, |x| 1.3 a 2.2).
 placas: 1 ou 2 por cenário, texto curto (piada ou informação). No vídeo todo, 3 a 6 placas.
OBJETOS: cada coisa importante citada na narração que não esteja na lista de peças (ideias abstratas viram objeto com rótulo).
 Monte com 3 a 14 formas {V.FORMAS}. tam=[largura,altura,profundidade] em metros; pos=[x,y,z] relativo à BASE do objeto (y=0 é o chão);
 rot=[graus x,y,z]. Objeto inteiro entre 0.15 e 1.5 m.

Responda SOMENTE JSON:
{{"elenco":[{{"id":"seu_ze","papel":"...","roupa":"apron","cor":"#aa3322","calca":"#334466","chapeu":"flatcap","cor_chapeu":"#6b5a48","cabelo":null,"cor_cabelo":null,"barba":null,"bigode":"#4a3222","oculos":null,"gravata":null,"crianca":false}}],
"cenarios":[{{"id":"padaria","tipo":"interior","ceu":"dia","cor_parede":"#e8c9a0","cor_chao":"#8a5a34",
"pecas":[{{"peca":"balcao","x":1.4,"z":-1.6,"escala":1.0,"cor":"#8a5a34","giro":0}}],"placas":[{{"texto":"PÃO QUENTE","x":0,"y":2.5,"z":-3.5,"cor":"#b8282b"}}]}}],
"objetos":[{{"id":"saco_de_pao","partes":[{{"forma":"caixa","tam":[0.35,0.45,0.22],"pos":[0,0.22,0],"rot":[0,0,0],"cor":"#c99a5a","brilho":false}}]}}]}}"""


def prompt_planos(biblia, palavras, ini, fim, anterior):
    lista = " ".join(f"{i}:{palavras[i]['p']}" for i in range(ini, fim))
    ids = {k: [x["id"] for x in biblia[k]] for k in ("elenco", "cenarios", "objetos")}
    return f"""Você é o animador/câmera. Divida o trecho em PLANOS curtos (3 a 7 palavras cada, nunca mais de 8).
O que a palavra diz TEM que acontecer na tela naquela palavra. Cada substantivo e verbo importante precisa de imagem.

Elenco: {ids['elenco']}
Cenários: {ids['cenarios']}
Objetos: {ids['objetos']}
Último plano anterior: {json.dumps(anterior, ensure_ascii=False) if anterior else 'nenhum (este é o gancho: o frame 0 já mostra a ação)'}
PALAVRAS (índice:palavra): {lista}

camera: {V.CAMERAS}  (alterne macro/aberto/close; nunca dois "medio" seguidos)
expr: {V.EXPR}
braços esq/dir: {V.BRACOS}
na_mao (opcional): {V.NA_MAO}
anim de objeto: {V.ANIMS}
efeitos: {V.EFEITOS}
Posições: atores com x entre -0.75 e 0.75 e z entre -1.2 e 0.5, separados por pelo menos 0.55. anda_para=[x,z] para caminhar;
entra="esquerda"|"direita" para entrar andando. "mudancas" são ações no MEIO do plano, presas à palavra exata.
Primeiro plano começa na palavra {ini}. Todo plano tem ao menos um ator ou um objeto em foco.

Responda SOMENTE JSON:
{{"planos":[{{"palavra":{ini},"cenario":"id","camera":"close","foco":"id de ator ou objeto",
"atores":[{{"id":"..","x":-0.3,"z":0,"expr":"shock","esq":"up","dir":"point","na_mao":null,"anda_para":null,"entra":null,"sentado":false,"falando":false}}],
"objetos":[{{"id":"..","x":0.4,"y":0,"z":0.2,"escala":1,"anim":"cair","na_palavra":{ini},"para":null,"segurado_por":null}}],
"efeitos":[{{"tipo":"exclamacao","na_palavra":{ini},"em":"id"}}],
"mudancas":[{{"na_palavra":{ini + 2},"ator":"..","expr":"laugh","esq":"hip","dir":"up"}}]}}]}}"""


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
    return re.sub(r"[^a-z0-9_]+", "_", str(v).lower()).strip("_")[:40]


def validar_biblia(b):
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
    cenarios = []
    for c in b["cenarios"][:8]:
        pecas = [{"peca": p["peca"], "x": _num(p.get("x"), -7, 7), "z": _num(p.get("z"), -12, 2.5), "escala": _num(p.get("escala"), .3, 2.5, 1),
                  "cor": _cor(p.get("cor"), None), "giro": _num(p.get("giro"), -180, 180)}
                 for p in c.get("pecas", [])[:30] if p.get("peca") in V.PECAS]
        if len(pecas) < 5:
            raise ValueError(f"cenário {c.get('id')} precisa de pelo menos 5 peças da lista")
        cenarios.append({"id": _id(c["id"]), "tipo": _um(c.get("tipo"), ["interior", "exterior"], "exterior"), "ceu": _um(c.get("ceu"), V.CEUS, "dia"),
                         "cor_parede": _cor(c.get("cor_parede"), "#d7bfa2"), "cor_chao": _cor(c.get("cor_chao"), "#8a7a64"), "pecas": pecas,
                         "placas": [{"texto": str(p.get("texto", ""))[:36], "x": _num(p.get("x"), -3, 3), "y": _num(p.get("y"), 1, 3.8, 2.6),
                                     "z": _num(p.get("z"), -4.8, -1, -3), "cor": _cor(p.get("cor"), "#b8282b")}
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
            A.append({"id": i, "x": _num(a.get("x"), -1.1, 1.1), "z": _num(a.get("z"), -2, .8), "expr": _um(a.get("expr"), V.EXPR, "neutral"),
                      "esq": _um(a.get("esq"), V.BRACOS, "hang"), "dir": _um(a.get("dir"), V.BRACOS, "hang"), "na_mao": _um(a.get("na_mao"), V.NA_MAO, None),
                      "anda_para": [_num(alvo[0], -1.1, 1.1), _num(alvo[1], -2, .8)] if isinstance(alvo, list) and len(alvo) == 2 else None,
                      "entra": _um(a.get("entra"), ["esquerda", "direita"], None), "sentado": bool(a.get("sentado")), "falando": bool(a.get("falando"))})
        for o in p.get("objetos") or []:
            i = _id(o.get("id"))
            if i not in objs:
                lacunas.append(f"objeto desconhecido: {i}")
                continue
            para = o.get("para")
            O.append({"id": i, "x": _num(o.get("x"), -2, 2, .4), "y": _num(o.get("y"), 0, 3.5), "z": _num(o.get("z"), -2.5, 1.2), "escala": _num(o.get("escala"), .3, 3, 1),
                      "anim": _um(o.get("anim"), V.ANIMS, "nenhum"), "na_palavra": int(_num(o.get("na_palavra"), ini, fim - 1, w)),
                      "para": [_num(v, -4, 4) for v in para[:3]] if isinstance(para, list) and len(para) >= 3 else None,
                      "segurado_por": _id(o["segurado_por"]) if _id(o.get("segurado_por")) in atores else None})
        for e in p.get("efeitos") or []:
            if e.get("tipo") in V.EFEITOS:
                E.append({"tipo": e["tipo"], "na_palavra": int(_num(e.get("na_palavra"), ini, fim - 1, w)), "em": _id(e.get("em"))})
        for m in p.get("mudancas") or []:
            if _id(m.get("ator")) in atores:
                M.append({"na_palavra": int(_num(m.get("na_palavra"), ini, fim - 1, w)), "ator": _id(m["ator"]),
                          "expr": _um(m.get("expr"), V.EXPR, None), "esq": _um(m.get("esq"), V.BRACOS, None), "dir": _um(m.get("dir"), V.BRACOS, None)})
        if not A and not O:
            raise ValueError(f"plano na palavra {w} sem ator nem objeto")
        out.append({"palavra": w, "cenario": cen, "camera": _um(p.get("camera"), V.CAMERAS, "medio"), "foco": _id(p.get("foco")),
                    "atores": A, "objetos": O, "efeitos": E, "mudancas": M})
    out[0]["palavra"] = ini
    gaps = [b["palavra"] - a["palavra"] for a, b in zip(out, out[1:])] + [fim - out[-1]["palavra"]]
    if max(gaps) > 14:
        raise ValueError(f"há plano com {max(gaps)} palavras; o máximo é 8 e todo o trecho {ini}-{fim - 1} deve ser coberto")
    return out


def dirigir(llm, titulo, palavras, parse, log):
    texto = " ".join(p["p"] for p in palavras)
    log("   diretor de arte: elenco, cenários e objetos desta história...")
    biblia = _json(llm, prompt_biblia(titulo, texto), validar_biblia, parse, log, "elenco/cenários")
    planos, lacunas, ini = [], [], 0
    while ini < len(palavras):
        fim = min(len(palavras), ini + 45)
        while fim < len(palavras) and fim - ini < 60 and not palavras[fim - 1]["p"].endswith((".", "!", "?")):
            fim += 1
        if len(palavras) - fim < 12:
            fim = len(palavras)
        log(f"   animador: planos das palavras {ini}-{fim - 1} de {len(palavras)}...")
        planos += _json(llm, prompt_planos(biblia, palavras, ini, fim, planos[-1] if planos else None),
                        lambda r: validar_planos(r, biblia, ini, fim, lacunas), parse, log, "planos")
        ini = fim
    return {"biblia": biblia, "planos": planos, "lacunas": lacunas}
