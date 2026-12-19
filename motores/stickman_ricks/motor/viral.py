"""Temas e roteiros virais (curto e longo) para o Stickman. Tudo é prompt para o MyHub + validação local.
O 'DNA' abaixo foi extraído de 6 shorts e 2 vídeos longos de referência (ver LEIA-MOTOR-STICKMAN.md)."""
from __future__ import annotations
import re

TIPOS = {
    "e_se": "'E se...?': premissa impossível vivida por 'você' ou por um personagem com UM traço marcante (ex.: medo de tudo). O poder tem custo e uma regra escondida.",
    "situacao": "Situação de tensão ou comédia do dia a dia com contagem, regras ou escalada (ex.: 'Faltam 5 portas'; 'Sete dias cuidando de uma planta').",
    "explicativo": "Paradoxo/ciência contada como história com personagens (ex.: o chefe de trânsito e o espeto no volante) e UMA ideia central dita em uma frase.",
    "mito": "Mitos corrigidos: cada conselho errado vem de um parente (amigo, tio, vó), o certo vem em passos imperativos, depois o porquê.",
    "lista": "Níveis/ranking que escala até o absurdo (Nível 1...8), com números exatos e uma piada curta por nível.",
    "terror": "Terror em segunda pessoa com regras numeradas, relógio/contagem e uma virada que reinterpreta tudo.",
}

DNA = """DNA DOS VÍDEOS VIRAIS (o que todas as referências têm em comum):
1. GANCHO NA 1ª FRASE, sem apresentação: resultado primeiro ("Ontem você não conseguia nem sentar no trono. Hoje levantou a mesa da sua mãe com uma mão só"),
   paradoxo concreto ("Se todo carro tivesse um espeto no volante, menos gente morreria") ou emergência com ordem ("Uma jararaca acabou de te picar. Não corre.").
2. Imersão: fale com "você" ou siga UM personagem com nome e UM traço (o Gui tinha medo de mosquito). Nunca "hoje vamos falar sobre".
3. MOTOR DE RITMO visível: tentativas que falham em três (cinto, freio, espeto), regras numeradas, níveis 1-8, dias, contagem regressiva (cinco portas...uma),
   ou mitos entregues por parentes. A estrutura é o que segura a atenção.
4. Frases curtas (5 a 11 palavras, no máximo 18) e algo NOVO a cada 5-8 segundos: um problema, uma reação, um número, um personagem entrando.
5. Números exatos e fatos reais como piada ou virada (15 minutos, 3 minutos sem respirar, 5 litros de sangue, 33 dias, 1,28 segundo). Nada de "muitos" ou "vários".
6. Personagens-arquétipo com papel imediato (chefe de trânsito, tio, vó, síndico, Dona Cida) e um coadjuvante que reage. Fala curta, no máximo 12 palavras.
7. VIRADA entre 70% e 85% do vídeo que reinterpreta o que veio antes (Dona Cida é mãe do assassino; o poder não pode ser copiado; o rival também é vítima).
8. PLANTAR E COBRAR: um detalhe mostrado cedo volta no final (a placa de dias sem acidente, o "Leve um lanche", a mão inchada, "menos de 1 segundo" -> "Agora, pensa rápido").
9. Educativo: erro comum -> jeito certo em passos imperativos -> POR QUE funciona -> aviso de segurança. Termina em fato-surpresa (o soro vem do sangue de um cavalo).
10. FINAL: uma imagem física ou ideia que fecha o gancho. Sem pedir like/inscrição no meio do vídeo."""

REGRAS_ESTRUTURA = """FORMATO DO ROTEIRO (JSON): o texto é dividido em TRECHOS, e cada trecho é de um tipo:
- "narracao": voz do narrador (descreve, explica, conta). O personagem principal NÃO fala nesses trechos: só faz expressões.
- "fala": algo que um personagem diz em voz alta para outro (diálogo). Precisa de "quem" (id). Só a boca desse personagem mexe.
- "pensamento": o herói fala sozinho/pergunta retórica ("Eu não estou cuidando nem de mim."). Precisa de "quem". A boca dele mexe.
Nunca escreva aspas dentro de "texto": a fala é o próprio trecho. Nunca coloque o nome de quem fala dentro do texto ("disse a mãe"): isso vai em outro trecho de narração, curto, ou nem é preciso.
"pausa": "nenhuma" (padrão), "curta" ou "comica" (0,3 s de silêncio depois de uma piada ou virada, usado no máximo 4 vezes).
"personagens": todos que falam ou aparecem, com id (minúsculo, sem acento, ex.: "mae"), nome, genero ("mulher" ou "homem") e idade ("crianca", "adulto" ou "idoso").
O herói sempre existe (id "heroi", ou o nome do personagem). "narrador": {"pessoa":"primeira"|"segunda"|"terceira","heroi":"id"}.
  primeira = o herói é quem conta ("eu"); segunda = o herói é "você"; terceira = narrador observa um personagem (o herói então tem voz própria nas falas)."""


def _perfil_canal(canal):
    return (f"CANAL: {canal.get('nome', '')}\nTOM: {canal.get('tom', '')}\nNICHO/PÚBLICO: {canal.get('nicho', canal.get('descricao', ''))}\nIDIOMA: {canal.get('idioma', 'português do Brasil')}")


def prompt_temas(canal, n, tipo, longo, anteriores, foco=""):
    mix = tipo in TIPOS
    t = TIPOS[tipo] if mix else "MISTURE os tipos abaixo:\n" + "\n".join(f"  - {k}: {v}" for k, v in TIPOS.items())
    div = ("DIVERSIDADE (será conferida por código; lista homogênea é rejeitada):\n"
           f"- use pelo menos {min(4, max(2, n // 3))} tipos diferentes e no máximo 2 temas do mesmo tipo;\n"
           "- no máximo 2 títulos começando pela mesma palavra e no máximo 2 sobre situações domésticas (casa, vizinho, família, mercado);\n"
           "- misture ambientes: rua, trabalho, espaço, corpo humano, história, natureza, internet, esporte, ciência, trânsito.\n") if not mix else \
          "- no máximo 2 títulos começando pela mesma palavra; varie o ambiente e o motor de ritmo.\n"
    return f"""Você é o roteirista-chefe de um canal de animação stickman que vive de Shorts e vídeos virais.
{_perfil_canal(canal)}
{('FOCO EDITORIAL: ' + foco) if foco else ''}
FORMATO: {'vídeo longo de 8 a 15 minutos' if longo else 'Short de 50 a 85 segundos'}.
TIPO: {t}

{DNA}

Crie {n} TEMAS. Cada tema precisa ter, já pronto, o gancho (1ª frase falada) e a virada. Um tema fraco é o que só dá para explicar ("a história de X"). Um tema forte dá para FILMAR no primeiro segundo.
O título é uma promessa específica em até 65 caracteres. Modelos de título (varie, não copie): "E se sua recuperação fosse 100x mais rápida?", "Um assassino está batendo de porta em porta",
"Picada de cobra: NÃO faça isso!", "Imagina se alguém partir pra cima de você", "Quanto tempo leva para chegar à Lua?", "O efeito do espeto".
{div}Não repita nem pareça com: {', '.join(anteriores[-25:]) or 'nenhum'}.
Dê nota de 1 a 10 para o potencial de reter (seja crítico: só 2 ou 3 temas acima de 8). Ordene da maior para a menor nota.

Responda SOMENTE JSON:
{{"temas":[{{"titulo":"...","tipo":"e_se","gancho":"primeira frase falada","motor":"regra de três falhas | regras numeradas | níveis | contagem | mitos por parentes | dias","virada":"o que reinterpreta tudo, em 1 frase","final":"imagem final que fecha o gancho","nota":9,"por_que":"1 frase"}}]}}"""


def _final_instr(pergunta):
    return ("Termine com a imagem final e, DEPOIS dela, UMA pergunta curta (até 10 palavras) ligada ao dilema da história, para os comentários."
            if pergunta else "Termine na imagem ou fato final. Sem pergunta, sem pedido de like ou inscrição.")


def _campo_assinatura(on):
    return ('\n"assinatura":{"pergunta":"pergunta falada de ESCOLHA entre duas opções, ligada ao dilema do vídeo, até 20 palavras","pergunta_card":"até 30 caracteres","opcoes":["Meu tio","Minha vó"]},'
            if on else "")


def _blocos_novos(canal, longo, pergunta, assinatura, gancho_like, final_tese):
    nome = canal.get("nome", "o canal")
    b = []
    if final_tese:
        b.append('- FRASE-TESE: a ÚLTIMA frase da história (antes da assinatura) é um "pensamento" ou "fala" do herói que revela a verdade humana por trás do absurdo, em tom de piada, '
                 'no formato "O problema de X é que agora Y" ou parecido, específica ao que aconteceu. NUNCA escreva "moral da história" nem faça o narrador explicar a lição. '
                 'Modelo de FORMATO (escreva uma frase NOVA para este tema; não copie): "O problema de não dormir é que agora tenho tempo até para as coisas que eu não gosto de fazer."')
    if gancho_like:
        extra = (' Peça também o Hype (recurso do YouTube que impulsiona vídeos de canais pequenos) na mesma piada: "dou um like e um Hype nesse vídeo".' if longo else "")
        b.append('- GANCHO DE ENGAJAMENTO (uma única vez, entre 35% e 65% do vídeo): o próprio personagem pede o like DENTRO da história, como piada ligada ao tema. '
                 'Nunca com cara de anúncio, nunca "deixa o like" nem "se inscreve". Modelo de FORMATO (escreva uma piada NOVA ligada ao tema; não copie): "Dia 5: aproveito para dar um like nesse vídeo pelo celular. '
                 'Se você também está acordado, faz igual."' + extra + ' Ligue o like à MECÂNICA do vídeo, não ao celular em geral (modelo de formato: "um like é igual defesa no meio: pouca gente faz, e funciona" num vídeo sobre goleiro). Use a palavra "like" literalmente.')
    if assinatura:
        b.append('- ASSINATURA: depois da frase-tese, preencha o campo "assinatura" com uma pergunta de ESCOLHA ligada ao dilema do vídeo e DUAS opções claras (1 a 3 palavras cada, escritas como o espectador vai comentar, '
                 'ex.: "Meu tio" / "Minha vó" ou "Escolher um Lado" / "Ficar no Meio"). NÃO use "Team". '
                 f'O sistema monta a fala final ("<pergunta> Comenta <A> ou <B>. E aproveita para seguir o Canal {nome}."): NÃO escreva a assinatura nas cenas. '
                 'Opcional: "chamada" com a frase de comentar no seu jeito (ex.: "Comente se você prefere A ou B"), contendo as duas opções.')
    else:
        b.append("- " + _final_instr(pergunta))
    return "\n".join(b)


def prompt_roteiro(canal, tema, duracao, longo, tipo, anteriores, pergunta, notas="", assinatura=False, gancho_like=False, final_tese=False):
    tipo_txt = TIPOS.get(tipo, "escolha o tipo que melhor serve ao tema")
    if longo:
        palavras = int(duracao * 2.7)
        tam = (f"TAMANHO: cerca de {palavras} palavras (~{duracao // 60} min). Divida em 5 a 8 CAPÍTULOS em cenas de 25 a 45 palavras cada. Cada capítulo "
               "termina num gancho para o próximo, e o herói tem uma emoção que muda ao longo do vídeo. Insira um pico emocional no meio e uma virada nos últimos 20%.")
        cenas = "30 a 90 cenas"
    else:
        palavras = max(140, min(230, int(duracao * 2.9)))
        tam = f"TAMANHO: cerca de {palavras} palavras (entre {palavras - 25} e {palavras + 25}), 6 a 9 cenas de 1 a 3 trechos. Frases de 5 a 11 palavras."
        cenas = "6 a 9 cenas"
    return f"""Escreva o roteiro de UM {'vídeo longo' if longo else 'Short'} viral em {canal.get('idioma', 'português do Brasil')}.
{_perfil_canal(canal)}
TEMA: {tema}
TIPO: {tipo_txt}
{tam}
{notas}

{DNA}

{REGRAS_ESTRUTURA}

REGRAS DE ESCRITA:
- CADA frase precisa ser FILMÁVEL: um verbo que o personagem executa ou uma coisa que a câmera mostra. Sem abstração solta.
- Presente. Humor observacional e específico (marcas, valores, horários), não piada genérica.
- CLAREZA: toda piada, fato e final precisa ser entendido NA HORA por alguém de 12 anos, sem pesquisar e sem explicação. PROIBIDO: curiosidade solta que não ajuda a história
  (origem do nome, da planta, do ingrediente), referência obscura e final que exige inferência (um silêncio, "o som de uma gaveta"). Teste: se você precisaria explicar a piada, troque por uma mais simples.
- FINAL SIMPLES E DIRETO: uma consequência clara da virada, em uma ou duas frases. Modelo de FORMATO (não copie): "Vizinho, pode comemorar: aquele chiclete já saiu faz tempo."
- Plante, na primeira metade, 1 ou 2 objetos/detalhes (um alarme, uma placa, um bicho) que VOLTAM no final com sentido novo.
- O final NÃO pode repetir o início nem introduzir um objeto novo. Ele cobra algo plantado, inverte a situação ou escala o absurdo. Pense em 3 finais e escolha o mais forte.
{_blocos_novos(canal, longo, pergunta, assinatura, gancho_like, final_tese)}
- Não apresente ficção como fato real. Nada de violência gráfica. Não repita: {', '.join(anteriores[-12:]) or 'nenhum'}.

Responda SOMENTE JSON:
{{"titulo":"até 65 caracteres","descricao":"2 frases","tags":["..."],"texto_miniatura":"até 4 palavras","tipo":"e_se",
"narrador":{{"pessoa":"segunda","heroi":"heroi"}},
"personagens":[{{"id":"heroi","nome":"Você","genero":"homem","idade":"adulto"}},{{"id":"mae","nome":"Mãe","genero":"mulher","idade":"adulto"}}],{_campo_assinatura(assinatura)}
"cenas":[{{"trechos":[{{"t":"narracao","texto":"..."}},{{"t":"fala","quem":"mae","texto":"..."}},{{"t":"pensamento","quem":"heroi","texto":"...","pausa":"comica"}}]}}]}}
({cenas}.)"""


def prompt_refinar(rascunho_json, longo):
    return f"""Você é o editor-chefe. Abaixo está um rascunho de roteiro (JSON). Avalie com rigor e REESCREVA o que falhar.

CHECKLIST (dê nota 0-2 em cada, some):
1. A 1ª frase prende em 3 segundos (resultado primeiro, paradoxo ou emergência)?
2. Há um motor de ritmo visível (tentativas que falham, regras, níveis, contagem, dias)?
3. Algo novo acontece a cada 5-8 segundos? Corte frases moles.
4. Há números exatos e pelo menos uma piada ou fato por cena?
5. A virada reinterpreta o que veio antes (não só adiciona)?
6. O final cobra algo plantado, inverte ou escala, sem objeto novo e sem repetir o início?
7. Toda frase é filmável (verbo executável ou imagem)? Sem frase explicativa solta.
8. As falas são curtas (até 12 palavras), naturais e dão para entender sem o nome de quem fala?
9. A última frase da história é um pensamento/fala do herói em formato de frase-tese ("O problema de X é que agora Y"), sem o narrador explicar a lição?
10. Existe UM gancho de like no meio (35%-65%), dito pelo personagem como piada do tema, sem cara de anúncio?
11. Toda piada e todo fato é entendido na hora por alguém de 12 anos, sem explicação? Corte curiosidade solta e final que exija inferência; o final é simples e direto.
Se o final tiver menos de 2 pontos, escreva 3 finais diferentes, escolha o mais forte e aplique.
Preserve o campo "assinatura" (pode melhorar a pergunta). Mantenha o formato JSON exato do rascunho (trechos narracao/fala/pensamento, personagens, narrador), o tamanho aproximado{' e os capítulos' if longo else ''}, e não adicione pedido de like/inscrição.

RASCUNHO:
{rascunho_json}

Responda SOMENTE JSON: {{"notas":[1,2,...],"problemas":["..."],"roteiro":{{...mesmo formato do rascunho...}}}}"""


# ---------------------------------------------------------------- validação
PEDIDO = re.compile(r"\b(se inscreve|inscreva-?se|deixa o like|deixe o like|curta o v[ií]deo|ativa o sino)\b", re.I)
SLOTS_GENERO = ("mulher", "homem")


def _slug(v):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(v).lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9_]+", "_", t).strip("_")[:30]


RE_LIKE = re.compile(r"\blike\b|\bcurti(r|da)?\b", re.I)
RE_HYPE = re.compile(r"\bhyp", re.I)
SEGUIR_PADRAO = "E aproveita para seguir o Canal {canal}."


def _tag(opcao):
    return "#" + "".join(w.capitalize() for w in re.findall(r"\w+", str(opcao), re.U))


def _sem_acento(t):
    import unicodedata
    return unicodedata.normalize("NFKD", str(t).lower()).encode("ascii", "ignore").decode()


def _compor_assinatura(ass, nome_canal, seguir):
    pergunta = re.sub(r"\s+", " ", str(ass.get("pergunta", ""))).strip().rstrip("?.! ")
    ops = [re.sub(r"\s+", " ", str(o)).strip()[:26] for o in (ass.get("opcoes") or []) if str(o).strip()][:2]
    if len(pergunta.split()) < 3 or len(ops) != 2 or ops[0].lower() == ops[1].lower():
        raise ValueError('o campo "assinatura" precisa de "pergunta" (3 a 25 palavras) e "opcoes" com 2 escolhas diferentes e curtas (ex.: "Meu tio" / "Minha vó")')
    chamada = re.sub(r"\s+", " ", str(ass.get("chamada") or "")).strip()
    if not chamada or not all(_sem_acento(o) in _sem_acento(chamada) for o in ops):
        chamada = f"Comenta {ops[0]} ou {ops[1]}."
    if chamada[-1] not in ".!?": chamada += "."
    falado = f"{pergunta}? {chamada} " + (seguir or SEGUIR_PADRAO).format(canal=nome_canal or "do canal")
    card = re.sub(r"\s+", " ", str(ass.get("pergunta_card") or f"{ops[0]} ou {ops[1]}?")).strip()[:34]
    return {"pergunta": pergunta + "?", "pergunta_card": card, "opcoes": ops, "chamada": chamada, "hashtags": [_tag(o) for o in ops], "falado": falado}


def normalizar(r, longo, pergunta_ok=True, canal_nome="", assinatura=False, gancho_like=False, final_tese=False, seguir=None):
    """Valida o roteiro estruturado e devolve no formato da Fábrica (cenas[].narracao) mais 'trechos'.
    assinatura: o código monta a fala final (pergunta + Team A/B + seguir o Canal X). gancho_like: like (e Hype no longo) no meio, dito pelo personagem.
    final_tese: a última frase da história é pensamento/fala do herói."""
    if not isinstance(r, dict) or not r.get("cenas"):
        raise ValueError("faltam 'cenas'")
    pers = {}
    for p in r.get("personagens") or []:
        i = _slug(p.get("id") or p.get("nome"))
        if i:
            pers[i] = {"id": i, "nome": str(p.get("nome") or i)[:30], "genero": p.get("genero") if p.get("genero") in SLOTS_GENERO else "homem",
                       "idade": p.get("idade") if p.get("idade") in ("crianca", "adulto", "idoso") else "adulto"}
    nar = r.get("narrador") or {}
    pessoa = nar.get("pessoa") if nar.get("pessoa") in ("primeira", "segunda", "terceira") else "terceira"
    heroi = _slug(nar.get("heroi") or "heroi")
    if heroi not in pers:
        pers[heroi] = {"id": heroi, "nome": "Herói", "genero": "homem", "idade": "adulto"}
    cenas, total, falas, avisos = [], 0, 0, []
    for c in r["cenas"]:
        trechos = []
        for t in c.get("trechos") or ([{"t": "narracao", "texto": c["narracao"]}] if c.get("narracao") else []):
            texto = re.sub(r"\s+", " ", str(t.get("texto", "")).replace('"', "").replace("“", "").replace("”", "")).strip()
            if not texto or t.get("t") == "assinatura" or re.search(r"seguir o canal", texto, re.I):
                continue                                                       # a assinatura é sempre recomposta abaixo
            tipo = t.get("t") if t.get("t") in ("narracao", "fala", "pensamento") else "narracao"
            quem = _slug(t.get("quem")) if t.get("quem") else None
            if tipo != "narracao" and (not quem or quem not in pers):
                if quem:
                    pers[quem] = {"id": quem, "nome": quem.capitalize(), "genero": "homem", "idade": "adulto"}
                    avisos.append(f"personagem '{quem}' não estava na lista; criado")
                else:
                    tipo = "narracao"
            if tipo == "narracao":
                quem = None
            if tipo == "fala" and len(texto.split()) > 22:
                avisos.append("fala longa: " + texto[:40])
            if PEDIDO.search(texto) and not longo:
                raise ValueError("não peça like/inscrição de forma direta: o pedido de like é uma piada do personagem dentro da história")
            trechos.append({"t": tipo, "quem": quem, "texto": texto, "pausa": t.get("pausa") if t.get("pausa") in ("nenhuma", "curta", "comica") else "nenhuma"})
            total += len(texto.split())
            falas += tipo != "narracao"
        if trechos:
            cenas.append({"trechos": trechos})
    lo, hi = (700, 3600) if longo else (110, 290)
    if not lo <= total <= hi:
        raise ValueError(f"o roteiro tem {total} palavras; precisa ter entre {lo} e {hi}")
    if not falas:
        raise ValueError("o roteiro não tem nenhuma fala/pensamento: inclua diálogo curto de pelo menos 2 personagens")
    if not longo and not 5 <= len(cenas) <= 12:
        raise ValueError(f"{len(cenas)} cenas; use 6 a 9")
    if final_tese:
        ult = cenas[-1]["trechos"][-1]
        if ult["t"] not in ("pensamento", "fala") or ult["quem"] != heroi:
            raise ValueError('a ÚLTIMA frase da história precisa ser um "pensamento" do herói com a frase-tese ("O problema de X é que agora Y"), sem o narrador explicar a lição')
    if gancho_like:                                                            # like (e hype no longo) no meio do vídeo, dentro da história
        acum, achou_like, achou_hype = 0, False, not longo
        for c in cenas:
            for t in c["trechos"]:
                n = len(t["texto"].split()); meio = (acum + n / 2) / max(1, total); acum += n
                if .30 <= meio <= .70:
                    if RE_LIKE.search(t["texto"]): achou_like = True; t["engaja"] = "like"
                    if longo and RE_HYPE.search(t["texto"]): achou_hype = True; t["engaja"] = "hype" if t.get("engaja") != "like" else "like+hype"
        if not achou_like:
            raise ValueError('falta o gancho de like no MEIO do vídeo (entre 35% e 65%): uma piada do personagem usando a palavra "like", ligada ao tema')
        if not achou_hype:
            raise ValueError('no vídeo longo o gancho do meio também precisa pedir o Hype (recurso do YouTube), na mesma piada')
    comicas = sum(x["pausa"] == "comica" for c in cenas for x in c["trechos"])
    if comicas > 6:
        for c in cenas:
            for x in c["trechos"]:
                if x["pausa"] == "comica" and comicas > 6: x["pausa"] = "curta"; comicas -= 1
    ass = None
    if assinatura:
        ass = _compor_assinatura(r.get("assinatura") or {}, canal_nome, seguir)
        cenas.append({"trechos": [{"t": "assinatura", "quem": None, "texto": ass["falado"], "pausa": "nenhuma"}]})
    for c in cenas:
        c["narracao"] = " ".join(f"“{x['texto']}”" if x["t"] == "fala" else x["texto"] for x in c["trechos"])
    out = dict(r)
    out.update(cenas=cenas, personagens=list(pers.values()), narrador={"pessoa": pessoa, "heroi": heroi}, palavras=total, avisos=avisos)
    if ass: out["assinatura"] = ass
    out["titulo"] = str(r.get("titulo") or "Sem título")[:90]
    out.setdefault("descricao", ""); out.setdefault("tags", []); out.setdefault("texto_miniatura", "")
    return out


def converter_antigo(r):
    """Roteiro sem trechos (feito à mão ou antigo): tudo vira narração, sem boca animada."""
    cenas = [{"trechos": [{"t": "narracao", "quem": None, "texto": re.sub(r"\s+", " ", c["narracao"].replace('"', "").replace("“", "").replace("”", "")).strip(), "pausa": "nenhuma"}],
              "narracao": c["narracao"]} for c in r["cenas"]]
    out = dict(r); out.update(cenas=cenas, personagens=[{"id": "heroi", "nome": "Herói", "genero": "homem", "idade": "adulto"}],
                              narrador={"pessoa": "terceira", "heroi": "heroi"})
    return out
