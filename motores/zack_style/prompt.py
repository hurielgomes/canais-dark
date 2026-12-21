"""prompt.py - prompt do MyHub para o motor Zack Style 3D.

O MyHub devolve UM JSON: a historia na estrutura de batidas do formato (gancho, plano, vizinho, "Mas...", "Veja,", "Entao...",
"Por isso...", virada) + a direcao 3D de cada cena com elementos de um CATALOGO FECHADO. Nada de HTML: o runtime e fixo e testado.
"""
from __future__ import annotations

from pathlib import Path

from . import spec as S
from motores.fern_3d.prompt import _canal_txt, _saida_json_aviso

AQUI = Path(__file__).resolve().parent
PALAVRAS_POR_SEG = 2.9

BATIDAS_TXT = """ESTRUTURA DA HISTORIA (siga NESTA ordem; e o que faz o formato viralizar):
 1 gancho     O video inteiro em UMA frase: "Se voce [faz a coisa estranha], voce [resultado surpreendente]."
 2 faz        1 a 2 frases: o plano segue em frente. Segunda pessoa, presente ("voce cava", "voce despeja").
 3 vizinho    alguem ri do plano, com UMA fala curta entre aspas (o mesmo personagem do inicio ao fim).
 4 mas        "Mas..." o primeiro problema, como algo que se VE (uma rachadura, o teto cedendo, a agua subindo).
 5 voce_ve    "Veja," a explicacao fisica, com uma comparacao do dia a dia ("como um caminhao parado", "como uma bola de praia na piscina").
              A comparacao vira uma cena propria, mostrada de forma literal (dez carros empilhados no gramado).
 6 entao      "Entao voce..." o conserto. Depois um segundo "Mas..." (problema maior) e um segundo "Entao..." (conserto real).
 7 por_isso   "Por isso..." o fato do mundo real que a historia explica. TEM QUE SER VERDADE (confira). E o que faz comentarem "eu nao sabia".
 8 virada     A ultima fala paga o vizinho ou o gancho. Termina na fala. Sem moral, sem pergunta ao espectador, sem "siga para mais".
MARCADORES DE TEMPO ajudam: "Pela manha", "Ate a noite", "Uma semana depois". NAO invente numero: use so o que e fato conhecido."""

REGRAS_TEXTO = f"""REGRAS DA NARRACAO (portugues do Brasil, voz calma de narrador):
 - {int(55 * PALAVRAS_POR_SEG)} a {int(65 * PALAVRAS_POR_SEG)} palavras para 55-65 s (a voz le ~{PALAVRAS_POR_SEG} palavras por segundo). Ajuste ao tempo pedido.
 - Frases curtas, palavras simples, UMA ideia por frase. Numeros por extenso ("nove de altura", "dez carros").
 - Cada frase tem que ser uma imagem: se nao da para desenhar, corte.
 - Fale com "voce" (segunda pessoa) ou com um "ele" sem nome. Nunca cite pessoas reais pelo nome.
 - A fala do vizinho entra na narracao entre aspas, curta."""

REGRAS_CENAS = """REGRAS DAS CENAS (a direcao 3D):
 - UMA cena a cada 1,5 a 5 segundos de fala: 14 a 20 cenas por minuto. Frase longa = duas cenas ("narracao" de cada cena e um pedaco da frase).
   Juntas, as "narracao" das cenas formam o roteiro inteiro, palavra por palavra.
 - ~60% das cenas com "corte": true (o chao fatiado como um bolo mostrando camadas, o que acontece embaixo da terra). Em "interior" o corte nao se aplica.
 - O resto: o vizinho reagindo, a cena da comparacao, e uma cena distante do "Por isso" (o posto, o navio, a cidade).
 - Mesmo elenco, mesmas casas e mesmos objetos do inicio ao fim: declare em "elenco" e "objetos" e reuse com "ref".
 - "gatilho" = trecho EXATO (1 a 3 palavras) da "narracao" da cena no instante em que o elemento entra ou age. E o que sincroniza a imagem com a voz.
 - Ate 9 elementos por cena. Elementos de enfeite (nuvem, sol, arvore) so quando ajudam. Diga onde cada um esta ("pos" e "nivel").
 - Elementos que ficam embaixo da terra usam nivel "raso", "medio" ou "fundo" e SO aparecem com "corte": true.
 - Pessoas sempre tem "papel": heroi, vizinho, trabalhador, crianca ou figurante."""

CATALOGO = f"""CATALOGO FECHADO (use somente estes valores; o que estiver fora sera descartado ou corrigido):
 cenario: {", ".join(S.CENARIOS)}      clima: {", ".join(S.CLIMAS)}      camera: {", ".join(S.CAMERAS)}
 pos: {", ".join(S.POS)}      nivel: {", ".join(S.NIVEIS)}  (solo = em cima do gramado; raso/medio/fundo = embaixo da terra; alto = no telhado; ceu = no ar)
 cor (nomes): {", ".join(S.PALETA)}
 tipo de elemento: {", ".join(S.TIPOS)}
   pessoa{{papel, camisa, calca, cabelo, barba, bigode, gordo, careca, capacete, pequeno}} | casa{{andares, corte:true mostra por dentro, cor, cor_telhado}} | predio{{andares}}
   carro{{n: empilha n carros}} | caminhao | container{{n, corte:true mostra o bunker por dentro}} | piscina{{cheio 0-1}} | agua{{largura, profundidade, cheio, nivel}}
   buraco{{largura, profundidade, estado: aberto|fechado}} (a cova no corte do solo) | monte_terra | bloco{{n}} | laje{{largura, profundidade=espessura}} | coluna{{n, largura, profundidade=altura}}
   tubo{{orient: horizontal (padrao) | vertical, largura=comprimento}} | tanque | guindaste{{lado, carga: container|bloco|caixa|laje|carro|tanque, profundidade=quanto desce}} | escavadeira | arvore | rocha{{n}} | cerca | poste
   poco{{profundidade, furo:true=so o buraco sem revestimento, tela:true, vedacao:true, cheio 0-1 = nivel da agua dentro}} | camada{{material: areia|argila|rocha|cascalho|aquifero|terra, nivel=CENTRO da faixa, profundidade=espessura}}
   sonda{{lado, profundidade}} (perfuratriz com haste que desce) | bomba | fonte (agua jorrando)
   escotilha | escada | bola | barco | navio | aviao | seta{{dir: cima|baixo|esq|dir, cor}} | nuvem | sol | raio | caixa | lampada | balao | gelo | movel | chuva
 anim (entrada, o elemento so aparece no gatilho): {", ".join(S.ANIMS_ENTRADA)}
 anim (acao, o elemento ja esta la): {", ".join(S.ANIMS_ACAO)}
   (ri/aponta/acena/assusta/trabalha/anda/comemora/pula so para pessoa; cede/racha mostram o teto cedendo e rachaduras; flutua/sobe mostram algo emergindo da terra ou da agua)
 escala: 0.4 a 3 (pessoa em plano de reacao ~1.6; objeto-chave ~1.2)"""

ERROS = """ERROS COMUNS (o motor conserta alguns, mas o resultado fica pobre; faca certo na origem):
 - Estrutura VERTICAL enterrada (poco, furo, revestimento, cano em pe) = "poco". NUNCA "tubo" (tubo e um cano DEITADO) nem "coluna".
 - Camadas do solo (areia, argila, rocha, cascalho, aquifero) = "camada" com "material" e "nivel", uma por faixa (raso, medio, fundo empilham de cima para baixo;
   espessura 1.5). NUNCA "rocha", "monte_terra" ou "agua" para isso. Declare cada camada uma vez em "objetos" e use "ref".
 - Agua subindo DENTRO do poco = "poco" com "cheio" e anim "enche"/"sobe". "agua" e so para volumes largos (enchente, lago, piscina no solo).
 - Perfuracao = "sonda" (anim "trabalha" ou "desce"), NUNCA "caminhao". Agua jorrando = "fonte". Bomba d'agua = "bomba".
 - Sem "pos", "poco", "fonte" e "bomba" ficam na haste da sonda ou no meio da cena: nao precisa posicionar.
 - "poco", "camada" e "buraco" so aparecem em cenas com "corte": true (liga sozinho, mas escreva certo).
 - "tela" so no poco e so no fundo; "vedacao" so no poco, no topo. Aquifero confinado = camada argila em cima + aquifero no meio + argila embaixo."""

EXEMPLO = """{
  "elenco": {"heroi": {"camisa": "vermelho", "cabelo": "castanho", "barba": true}, "vizinho": {"camisa": "azul_claro", "careca": true, "bigode": true, "gordo": true}},
  "objetos": {"casa_heroi": {"tipo": "casa", "cor": "branco", "cor_telhado": "cinza_escuro"}, "caixa": {"tipo": "container", "cor": "verde_escuro"}},
  "cenas": [
    {"batida": "gancho", "narracao": "Se você enterrar um contêiner no quintal, ganha um bunker secreto.", "cenario": "quintal", "corte": true, "camera": "empurra",
     "elementos": [{"ref": "casa_heroi", "pos": "esq"}, {"ref": "caixa", "pos": "centro", "nivel": "medio", "corte": true, "anim": "aparece", "gatilho": "bunker"},
                   {"tipo": "pessoa", "papel": "heroi", "pos": "centro", "nivel": "medio", "escala": 0.8, "anim": "acena", "gatilho": "secreto"}]},
    {"batida": "vizinho", "narracao": "Seu vizinho ri da cerca. Belo caçamba, hein?", "cenario": "quintal", "corte": false, "camera": "empurra",
     "elementos": [{"tipo": "cerca", "pos": "centro_esq"}, {"tipo": "pessoa", "papel": "vizinho", "pos": "centro", "escala": 1.9, "anim": "ri", "gatilho": "ri", "lado": "esq"}]},
    {"batida": "mas", "narracao": "Mas depois da chuva, o teto cede como papelão molhado.", "cenario": "quintal", "clima": "chuva", "corte": true,
     "elementos": [{"ref": "caixa", "pos": "centro", "nivel": "medio", "anim": "cede", "gatilho": "cede"}, {"tipo": "seta", "pos": "centro", "dir": "baixo", "cor": "vermelho", "anim": "destaca", "gatilho": "teto"}]},
    {"batida": "voce_ve", "narracao": "A água sobe dentro do poço, presa entre camadas de argila.", "cenario": "quintal", "corte": true, "camera": "empurra",
     "elementos": [{"tipo": "camada", "material": "argila", "nivel": "raso", "profundidade": 1.5}, {"tipo": "camada", "material": "aquifero", "nivel": "medio", "profundidade": 1.5},
                   {"tipo": "camada", "material": "argila", "nivel": "fundo", "profundidade": 1.5},
                   {"tipo": "poco", "profundidade": 4.5, "tela": true, "vedacao": true, "cheio": 0.7, "anim": "sobe", "gatilho": "sobe"}]}
  ]
}"""


def prompt_completo(canal: dict, tema: str, duracao: int, anteriores: list[str], formato: str) -> str:
    palavras = int(duracao * PALAVRAS_POR_SEG)
    ant = ("Titulos ja usados (nao repita o angulo): " + "; ".join(anteriores[:20]) + "\n") if anteriores else ""
    return f"""Voce e roteirista e diretor de videos curtos de "o que acontece se..." no estilo Zack D Films: um narrador calmo conta uma historia absurda
sobre cenas 3D de desenho animado, quase todas em CORTE (o chao fatiado como um bolo, uma casa aberta, um tubo em secao). Tema do video: "{tema}".
{_canal_txt(canal)}{ant}
DURACAO ALVO: {duracao} s (~{palavras} palavras de narracao no total). Formato de entrega: {formato}.
O tema pode ser uma ideia "e se..." ou um "como funciona" de obras, engenharia, bichos, corpo, comida, profissoes antigas ou leis estranhas.
Se o tema for uma pergunta ou um fato, transforme-o numa historia de segunda pessoa na estrutura abaixo.

{BATIDAS_TXT}

{REGRAS_TEXTO}

{REGRAS_CENAS}

{CATALOGO}

{ERROS}

FATOS: use so o que e amplamente documentado; a fala do "Por isso..." tem que ser verdadeira. Liste em "fatos_a_conferir" cada afirmacao tecnica ou numero para o editor checar.

Responda com este JSON (o exemplo mostra so a FORMA de 3 cenas; o seu video tem 14 a 20 cenas por minuto; NAO copie o conteudo):
{{
  "titulo": "titulo de YouTube (ate 80 caracteres, sem clickbait falso)",
  "titulos_alternativos": ["alternativa 1", "alternativa 2"],
  "descricao": "2 a 3 frases + o fato real explicado",
  "tags": ["tag1", "tag2"],
  "gancho_texto": "frase curta do gancho",
  "texto_miniatura": "ate 4 palavras fortes",
  "fato_real": "o fato verdadeiro do 'Por isso...'",
  "fatos_a_conferir": ["afirmacao a verificar"],
  "elenco": {{...}}, "objetos": {{...}}, "cenario": "quintal",
  "cenas": [ ...cenas... ]
}}

FORMA DAS CENAS:
{EXEMPLO}

{_saida_json_aviso()}"""


def skill_myhub_path() -> Path:
    return AQUI / "SKILL_MYHUB.md"


def gerar_roteiro(llm, canal: dict, tema: str, duracao: int, anteriores: list[str], formato: str, parse, log) -> dict:
    """Devolve o spec normalizado (spec.normalizar). llm(prompt, json_mode=True) -> texto. Ate 3 tentativas, com o motivo da rejeicao."""
    erro = ""
    base = prompt_completo(canal, tema, duracao, anteriores, formato)
    for tent in range(3):
        extra = f"\n\nSUA RESPOSTA ANTERIOR FOI REJEITADA: {erro}. Corrija e devolva o JSON COMPLETO." if erro else ""
        try:
            return S.normalizar(parse(llm(base + extra, True)), tema, canal)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            erro = str(e)[:260]
            log(f"   roteiro: resposta invalida ({erro}); tentativa {tent + 1}/3")
    raise RuntimeError(f"O MyHub nao devolveu um roteiro valido em 3 tentativas: {erro}")
