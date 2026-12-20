"""prompt.py - prompts do MyHub para o motor Fern 3D e orquestracao do roteiro (capitulos).

O MyHub devolve UM JSON com roteiro + direcao visual (cortes tipados). Nada de HTML: o runtime e fixo e testado.
Videos curtos saem em 1 chamada; videos longos (>3 capitulos de ~45 s) usam plano + 1 chamada por capitulo.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import spec as S

AQUI = Path(__file__).resolve().parent
SEG_CAPITULO = 45
PALAVRAS_POR_SEG = 2.55

GRAMATICA = """GRAMATICA VISUAL (cada CAPITULO de ~45 s segue estes cortes, nesta ordem; capitulos intermediarios podem omitir
"satelite" ou "pov" para variar, mas todo capitulo precisa de pelo menos 1 corte 3D ("corte3d" ou "pov") e 1 corte 2D):
 1 satelite     (12-20 palavras)  mergulho aereo noturno no local real; "rotulo" curto do local.
 2 pilula       (3-9 palavras)    frase-gancho em caixa CRT brilhante sobre fundo preto. A narracao DESTE corte e a propria frase.
 3 corte3d      (28-42 palavras)  corte arquitetonico 3D com ate 4 camadas animadas na ordem da fala.
 4 colagem      (20-32 palavras)  mural de arquivo: ate 3 cartoes (foto real de arquivo OU folha de dossie) + 1 "sujeito" opcional.
 4b foto        (14-26 palavras)  foto de arquivo em TELA CHEIA com zoom lento + faixa de legenda (data/local). Campos: "busca" (2 a 4 palavras em INGLES,
                                  curta e generica: lugar/evento/objeto, ex.: "Battle of Berlin 1945"), "legenda", "gatilho". Em temas HISTORICOS ou de fatos reais
                                  documentados use 1 a 2 cortes "foto" por capitulo (entre a colagem e o pov, ou antes da estatistica): eles dao peso de documentario.
 5 pov          (10-18 palavras)  caminhada em primeira pessoa ate o ponto-chave.
 6 nos          (22-34 palavras)  grafo: sujeito -> 2 a 4 passos com icone, como o plano foi executado / a cadeia de fatos.
 7 estatistica  (14-24 palavras)  numero gigante que conta ate o valor exatamente quando o narrador o diz.
 + no ULTIMO capitulo, feche com uma "pilula" (frase final de efeito, 3-9 palavras).
 NAO escreva a assinatura/chamada para seguir o canal: o sistema acrescenta o corte final de assinatura sozinho."""

CATALOGO = f"""CATALOGO FECHADO (use somente estes valores; o que estiver fora sera descartado):
 ambiente: {", ".join(S.AMBIENTES)}   (cofre=cofre/banco/joalheria; servidores=ciberataque/dados/cripto; industrial=usina/reator/fabrica/grafica;
           museu=galeria/arte; armazem=carga/aeroporto/porto/correio/trem; prisao=cela/fuga;
           bunker=GUERRA, HISTORIA MILITAR/POLITICA, regimes, bunkers, quarteis, salas de comando, batalhas, golpes)
 mecanismo (opcional): {", ".join(S.MECANISMOS)}
 camadas.visual: laser (varredura vermelha) | radar (aneis ciano no piso) | campo (barras verdes) | contador (numero que sobe + zoom no mecanismo)
 icone: {", ".join(S.ICONES)}"""

EXEMPLO = """{
  "cenas": [
    {"tipo":"satelite","narracao":"Dois andares abaixo das ruas de Antuérpia, existe um cofre projetado para ser impossível de arrombar.","rotulo":"CENTRO DE DIAMANTES · ANTUÉRPIA"},
    {"tipo":"pilula","narracao":"Impossível de roubar.","texto":"impossível de roubar"},
    {"tipo":"corte3d","ambiente":"cofre","narracao":"Sensores infravermelhos, radar, um campo magnético e cem milhões de combinações possíveis.","camadas":[
      {"visual":"laser","rotulo":"01 · SENSORES INFRAVERMELHOS","gatilho":"infravermelhos"},
      {"visual":"radar","rotulo":"02 · RADAR","gatilho":"radar"},
      {"visual":"campo","rotulo":"03 · CAMPO MAGNÉTICO","gatilho":"campo magnético"},
      {"visual":"contador","rotulo":"04 · {n} COMBINAÇÕES","gatilho":"cem milhões","valor":100000000}]},
    {"tipo":"colagem","narracao":"Mas num fim de semana de fevereiro de 2003, um homem, Leonardo Notarbartolo, entrou lá.","cartoes":[
      {"legenda":"FEVEREIRO DE 2003","busca":"Antwerp diamond district street","gatilho":"fevereiro"},
      {"legenda":"COFRE SUBTERRÂNEO","busca":"bank vault steel door","gatilho":"cofre"}],
      "sujeito":{"rotulo":"LEONARDO NOTARBARTOLO","codigo":"ARQUIVO #03-ANT","gatilho":"Leonardo"}},
    {"tipo":"foto","narracao":"A rua dos diamantes, em Antuérpia, funciona há mais de um século.","busca":"Antwerp diamond district","legenda":"ANTUÉRPIA · O BAIRRO DOS DIAMANTES","gatilho":"rua"},
    {"tipo":"pov","narracao":"Ele atravessou cada camada de segurança andando.","ambiente":"cofre"},
    {"tipo":"nos","narracao":"Sem explosivos. Só laquê nos sensores, fita preta sobre os feixes de luz e uma chave roubada.","sujeito":"Notarbartolo","titulo_topo":"SEM EXPLOSIVOS · PURA ENGENHARIA SOCIAL","passos":[
      {"icone":"spray","titulo":"LAQUÊ","sub":"Cegou o infravermelho","status":"BURLADO","gatilho":"laquê"},
      {"icone":"tape","titulo":"FITA PRETA","sub":"Bloqueou os feixes","status":"BURLADO","gatilho":"fita"},
      {"icone":"key","titulo":"CHAVE ROUBADA","sub":"Abriu a fechadura","status":"BURLADO","gatilho":"chave"}]},
    {"tipo":"estatistica","narracao":"Na segunda-feira, cem milhões de dólares em diamantes tinham sumido.","sobretitulo":"CENTRO DE DIAMANTES · FEV 2003","valor":100000000,"prefixo":"US$ ","legenda":"109 DE 160 COFRES ESVAZIADOS","gatilho":"cem milhões"},
    {"tipo":"pilula","narracao":"Sem um único alarme.","texto":"sem um único alarme."}
  ]
}"""

REGRAS_FATO = """REGRAS DE FATO (obrigatorias):
 - Use SO fatos amplamente documentados (fontes jornalisticas, processos, registros publicos). Na duvida, omita ou generalize; nunca invente numero, data, nome ou diálogo.
 - Pessoas: cite nome completo apenas se ha condenacao/confissao ou ampla cobertura oficial; do contrario use "o suspeito", "a gerente", etc. Sem acusar pessoas identificaveis sem condenacao.
 - Valores/datas na narracao em palavras como se falam ("cem milhões de dólares"); o campo "valor" leva o numero (100000000).
 - Liste em "fatos_a_conferir" cada numero, data e nome que o editor deve checar antes de publicar."""

ESTILO_NARRACAO = """NARRACAO: portugues do Brasil, tom de documentario investigativo, deadpan e contido (estilo Fern): frases curtas e declarativas, zero exagero,
numeros concretos, uma virada no fim. Sem emojis, sem hashtags, sem "inscreva-se"."""


def _canal_txt(canal: dict) -> str:
    regras = "\n".join(f" - {r}" for r in (canal.get("regras_globais") or []))
    return (f"CANAL: {canal.get('nome', '')}\nNicho: {canal.get('nicho', '')}\nPublico: {canal.get('publico', '')}\nTom: {canal.get('tom', '')}\n"
            + (f"Regras do canal:\n{regras}\n" if regras else ""))


def _saida_json_aviso() -> str:
    return ("FORMATO DA RESPOSTA: devolva SOMENTE um objeto JSON valido (sem comentarios, sem texto antes ou depois). "
            "Se o chat oferecer arquivo/artefato, entregue um arquivo .json com o mesmo conteudo.")


def prompt_completo(canal: dict, tema: str, duracao: int, n_cap: int, anteriores: list[str], amb_pref: str, formato: str) -> str:
    palavras = int(duracao * PALAVRAS_POR_SEG)
    anteriores_txt = ("Titulos ja usados (nao repita o angulo): " + "; ".join(anteriores[:20]) + "\n") if anteriores else ""
    amb = f"Ambiente 3D preferido pelo usuario: {amb_pref}.\n" if amb_pref and amb_pref != "auto" else "Escolha o ambiente 3D que melhor combina com o tema.\n"
    return f"""Voce e roteirista e diretor de um canal de documentarios 3D investigativos no estilo do canal Fern. Crie o video sobre: "{tema}".
{_canal_txt(canal)}{anteriores_txt}
DURACAO ALVO: {duracao} s (~{palavras} palavras de narracao no total, {n_cap} capitulo(s) de ~{SEG_CAPITULO} s). Formato de entrega: {formato}.
{amb}
{GRAMATICA}

{CATALOGO}

{ESTILO_NARRACAO}

{REGRAS_FATO}

REGRAS DE TELA: textos em portugues, MAIUSCULAS nos rotulos, curtos (cartao/rotulo <= 34 caracteres). "gatilho" = trecho EXATO (1 a 3 palavras) da narracao no instante em que o elemento deve aparecer.
"busca" (cartoes) = consulta em INGLES para o Wikimedia Commons (lugar, objeto ou epoca; nunca o nome de uma pessoa privada). FOTO DE PESSOA: por padrao pessoas aparecem como "sujeito" (silhueta de dossie). SO marque o sujeito com "historico": true e "busca" (nome em ingles, ex.: "Adolf Hitler")
quando for FIGURA HISTORICA FALECIDA e amplamente documentada (chefes de Estado/lideres de guerras e eras passadas, cientistas e artistas historicos). NUNCA para pessoa viva,
vitima, testemunha, suspeito nao condenado, familiar ou menor de idade: nesses casos fica a silhueta.
Cada cena DEVE ter "narracao" (e a unica coisa que sera falada) e "tipo".

Responda com este JSON (o exemplo abaixo mostra a forma de cada corte, em UM capitulo; o seu video tem {n_cap}):
{{
  "titulo": "titulo de YouTube (ate 80 caracteres, sem clickbait falso)",
  "titulos_alternativos": ["alternativa 1", "alternativa 2"],
  "descricao": "2 a 3 frases + fonte dos fatos",
  "tags": ["tag1", "tag2"],
  "gancho_texto": "frase curta do gancho",
  "texto_miniatura": "ate 4 palavras fortes",
  "local": {{"nome": "Cidade, Pais", "lat": 51.2144, "lon": 4.4184, "zoom": 13}},
  "ambiente": "cofre",
  "sujeito": "nome curto do protagonista (ou 'O suspeito')",
  "fatos_a_conferir": ["numero/data/nome a verificar"],
  "cenas": [ ...cortes... ]
}}

EXEMPLO DE CENAS (forma dos 8 cortes; NAO copie o conteudo):
{EXEMPLO}

{_saida_json_aviso()}"""


def prompt_plano(canal: dict, tema: str, duracao: int, n_cap: int, anteriores: list[str], amb_pref: str) -> str:
    anteriores_txt = ("Titulos ja usados (nao repita o angulo): " + "; ".join(anteriores[:20]) + "\n") if anteriores else ""
    return f"""Voce e roteirista de documentarios investigativos 3D (estilo Fern). Planeje um video de {duracao} s em {n_cap} capitulos sobre: "{tema}".
{_canal_txt(canal)}{anteriores_txt}{REGRAS_FATO}
Ambiente preferido: {amb_pref or 'auto'}. Ambientes validos: {", ".join(S.AMBIENTES)}.
Cada capitulo avanca a historia (gancho -> contexto -> o metodo -> consequencias -> reviravolta) e pode ocorrer em outro local/ambiente.
Responda SOMENTE com JSON:
{{"titulo":"","titulos_alternativos":["",""],"descricao":"","tags":[],"gancho_texto":"","texto_miniatura":"","local":{{"nome":"","lat":0.0,"lon":0.0,"zoom":13}},
 "ambiente":"cofre","sujeito":"","fatos_a_conferir":[],
 "capitulos":[{{"titulo":"","resumo":"o que acontece e quais fatos/numeros entram","local":{{"nome":"","lat":0.0,"lon":0.0,"zoom":13}},"ambiente":"cofre"}}]}}
{_saida_json_aviso()}"""


def prompt_capitulo(canal: dict, plano: dict, idx: int, n_cap: int, resumo_anterior: str, palavras: int) -> str:
    cap = plano["capitulos"][idx]
    ultimo = idx == n_cap - 1
    return f"""Continue o documentario "{plano.get('titulo')}". Escreva SOMENTE o CAPITULO {idx + 1} de {n_cap}: "{cap.get('titulo', '')}".
Resumo do capitulo: {cap.get('resumo', '')}
{('Capitulo anterior terminou com: ' + resumo_anterior) if resumo_anterior else 'Este e o primeiro capitulo: abra com gancho forte.'}
Alvo: ~{palavras} palavras de narracao (~{SEG_CAPITULO} s). {'E o ULTIMO capitulo: termine com uma "pilula" de efeito.' if ultimo else 'NAO conclua a historia; deixe gancho para o proximo.'}
{_canal_txt(canal)}
{GRAMATICA}

{CATALOGO}

{ESTILO_NARRACAO}

{REGRAS_FATO}

Cada cena DEVE ter "narracao" e "tipo". "gatilho" = trecho EXATO (1-3 palavras) da narracao. "busca" = consulta em INGLES (Wikimedia Commons), nunca nome de pessoa privada.
Ambiente do capitulo: {cap.get('ambiente') or plano.get('ambiente') or 'cofre'}. Local do capitulo: {json.dumps(cap.get('local') or plano.get('local') or {}, ensure_ascii=False)}.
Forma dos cortes (so a forma; nao copie o conteudo):
{EXEMPLO}
Responda SOMENTE com JSON: {{"cenas":[...], "fatos_a_conferir":[...]}}
{_saida_json_aviso()}"""


def n_capitulos(duracao: int) -> int:
    return max(1, round(duracao / SEG_CAPITULO))


def skill_myhub_path() -> Path:
    return AQUI / "SKILL_MYHUB.md"


def gerar_roteiro(llm, canal: dict, tema: str, duracao: int, anteriores: list[str], amb_pref: str, formato: str,
                  parse, log, simples_ate: int = 3) -> dict:
    """Devolve o spec normalizado (spec.normalizar). llm(prompt, json_mode=True) -> texto."""
    n_cap = n_capitulos(duracao)

    def pedir(prompt, nome, validar):
        erro = ""
        for tent in range(3):
            extra = f"\n\nSUA RESPOSTA ANTERIOR FOI REJEITADA: {erro}. Corrija e devolva o JSON COMPLETO." if erro else ""
            try:
                return validar(parse(llm(prompt + extra, True)))
            except (ValueError, KeyError, TypeError, AttributeError) as e:  # JSONDecodeError e ValueError
                erro = str(e)[:260]
                log(f"   {nome}: resposta invalida ({erro}); tentativa {tent + 1}/3")
        raise RuntimeError(f"O MyHub nao devolveu {nome} valido em 3 tentativas: {erro}")

    if n_cap <= simples_ate:
        log(f"   {n_cap} capitulo(s): roteiro + direcao em uma chamada ao MyHub")
        return pedir(prompt_completo(canal, tema, duracao, n_cap, anteriores, amb_pref, formato), "roteiro",
                     lambda r: S.normalizar(r, tema, canal))

    log(f"   {n_cap} capitulos: plano geral e depois um capitulo por vez")
    plano = pedir(prompt_plano(canal, tema, duracao, n_cap, anteriores, amb_pref), "plano",
                  lambda r: _validar_plano(r, n_cap))
    cenas, fatos, resumo = [], list(plano.get("fatos_a_conferir") or []), ""
    palavras_cap = int(SEG_CAPITULO * PALAVRAS_POR_SEG)
    for i in range(n_cap):
        log(f"   capitulo {i + 1}/{n_cap}: {plano['capitulos'][i].get('titulo', '')}")
        r = pedir(prompt_capitulo(canal, plano, i, n_cap, resumo, palavras_cap), f"capitulo {i + 1}",
                  lambda x, _i=i: _validar_capitulo(x, plano, _i, tema, canal))
        cap = plano["capitulos"][i]
        for c in r["cenas"]:
            if not isinstance(c, dict):
                continue
            c.setdefault("ambiente", cap.get("ambiente") or plano.get("ambiente"))
            if S.ALIAS_TIPO.get(S.chave(c.get("tipo")), S.chave(c.get("tipo"))) == "satelite" and not c.get("local"):
                c["local"] = cap.get("local") or plano.get("local")
        cenas += r["cenas"]
        fatos += r.get("fatos_a_conferir") or []
        resumo = " ".join(c["narracao"] for c in r["cenas"][-2:])[:300]
    bruto = dict(plano, cenas=cenas, fatos_a_conferir=fatos[:14])
    return S.normalizar(bruto, tema, canal)


def _validar_plano(r, n_cap):
    if not isinstance(r, dict) or not isinstance(r.get("capitulos"), list) or len(r["capitulos"]) < 1:
        raise ValueError("faltou a lista 'capitulos'")
    caps = [c for c in r["capitulos"] if isinstance(c, dict)]
    while len(caps) < n_cap:
        caps.append(dict(caps[-1], titulo=f"Parte {len(caps) + 1}"))
    r["capitulos"] = caps[:n_cap]
    return r


def _validar_capitulo(r, plano, i, tema, canal):
    if not isinstance(r, dict) or not isinstance(r.get("cenas"), list):
        raise ValueError("faltou 'cenas'")
    tmp = S.normalizar(dict(r, ambiente=plano["capitulos"][i].get("ambiente") or plano.get("ambiente"), titulo=plano.get("titulo"), local=plano.get("local")), tema, canal)
    return {"cenas": r["cenas"], "fatos_a_conferir": r.get("fatos_a_conferir") or [], "_n": len(tmp["cenas"])}
