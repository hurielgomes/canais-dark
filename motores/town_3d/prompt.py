"""prompt.py - prompt do MyHub para o motor Town 3D.

O MyHub devolve UM JSON (regra + cidade + cenas tipadas). Nada de HTML/JS: o runtime Three.js e fixo e testado
(mesmo principio do Stickman e do Fern 3D, que nao sofrem recusa de QA).
"""
from __future__ import annotations

from pathlib import Path

from . import spec as S

AQUI = Path(__file__).resolve().parent
PALAVRAS_POR_SEG = 2.5

GRAMATICA = """FORMATO "NESTA CIDADE" (uma cidadezinha de blocos, um personagem que anda, UMA regra que entorta tudo):
Cada FRASE da narracao e uma CENA (um plano). Frases de ate 14 palavras, presente do indicativo, tom seco (deadpan).
Ordem obrigatoria dos tipos de cena:
 1 premissa   (1 frase)   "Nesta cidade, ninguem pode <verbo>." Comece SEMPRE com "Nesta cidade," e use UM verbo fisico, visivel da rua.
 2 missao     (1 frase)   por que o personagem esta na rua hoje (tarefa banal, ex.: comprar pao). O destino aparece no mapa.
 3 degrau     (4 a 7)     as consequencias, em ESCADA: cada uma maior e mais comprometida que a anterior.
                          nivel 1 = uma pessoa se vira (gambiarra) -> nivel 2 = alguem lucra (negocio) ->
                          nivel 3 = a prefeitura legisla (regra sobre a regra) -> nivel 4 = a cidade se reconstroi (obra gigante).
                          Cada degrau DEIXA ALGO PERMANENTE na cidade (campo "objetos"). Consequencia so falada, sem objeto, nao vale.
 4 chegada    (1 frase)   o personagem chega ao destino (um instante de normalidade).
 5 punchline  (1 a 2 frases) a regra se volta contra si mesma. Escolha UMA virada e plante-a nos primeiros 8 s:
                          autoapelo (a tarefa exige justamente o proibido) | motivo_minusculo (a regra existe por algo ridiculo) |
                          origem (o proprio personagem/narrador causou tudo) | loop (a proxima cidade tem a regra oposta).
Total: {palavras} palavras, ~{duracao} s, {n_deg} degraus (nivel 4 no ultimo ou penultimo degrau)."""

CATALOGO = f"""CATALOGO FECHADO (so estes valores; o que estiver fora sera trocado):
 objetos[].tipo : {", ".join(S.OBJETOS)}
   placa=placa de rua com icone | loja=lojinha com letreiro | barreira=cavaletes listrados | fila=5 pessoas em fila | arco=portico sobre a rua com faixa |
   estatua=estatua dourada em pedestal | cones=cones de obra | outdoor=painel grande | fonte=fonte de praca | multidao=grupo de pessoas | semaforo=semaforo
 objetos[].icone (so placa e outdoor): {", ".join(i for i in S.ICONES if i != "nenhum")}
 objetos[].lado : esq | dir | auto
 reacao (personagem para e reage): {", ".join(S.REACOES)}
 cor_regra: {", ".join(S.CORES)}
 caminhante.item: {", ".join(S.ITENS)}
 destino.tipo: {", ".join(S.DESTINOS)}"""

EXEMPLO = """{
  "titulo": "A cidade onde ninguém pode virar à direita",
  "titulos_alternativos": ["Nesta cidade, virar à direita é proibido"],
  "descricao": "2 a 3 frases. Diga que é uma cidade inventada.",
  "tags": ["cidade", "regra", "humor"],
  "gancho_texto": "Nesta cidade, ninguém pode virar à direita.",
  "texto_miniatura": "SÓ ESQUERDA",
  "regra": {"texto": "Nesta cidade, ninguém pode virar à direita.", "curto": "NÃO VIRAR À DIREITA", "palavra_proibida": "direita"},
  "cidade": {"nome": "Vila Esquerda", "ruas": ["Rua do Pão", "Avenida Torta", "Travessa Tonta", "Rua do Giro"]},
  "caminhante": {"nome": "Pip", "item": "sacola"},
  "destino": {"tipo": "padaria", "nome": "PADARIA DO ZÉ"},
  "cor_regra": "coral",
  "cenas": [
    {"tipo": "premissa", "narracao": "Nesta cidade, ninguém pode virar à direita.", "gatilho": "cidade"},
    {"tipo": "missao", "narracao": "Pip só precisa comprar pão, na padaria que fica à direita."},
    {"tipo": "degrau", "nivel": 1, "narracao": "Então Pip vira três vezes à esquerda, como todo mundo.",
     "objetos": [{"tipo": "placa", "icone": "seta_esq", "rotulo": "SÓ ESQUERDA", "gatilho": "esquerda"}], "reacao": "nenhuma"},
    {"tipo": "degrau", "nivel": 2, "narracao": "Na esquina, um homem vende mapas só com curvas à esquerda.",
     "objetos": [{"tipo": "loja", "rotulo": "MAPAS DA ESQUERDA", "gatilho": "mapas", "lado": "dir"}], "reacao": "duvida"},
    {"tipo": "degrau", "nivel": 3, "narracao": "Então a prefeitura criou outra regra: no máximo quatro esquerdas seguidas.",
     "objetos": [{"tipo": "arco", "rotulo": "MÁX. 4 ESQUERDAS", "gatilho": "prefeitura"}], "quebra": true},
    {"tipo": "degrau", "nivel": 4, "camera": "alto", "rotulo_tempo": "3 anos depois", "narracao": "Por fim, reconstruíram a cidade inteira em forma de espiral.",
     "objetos": [{"tipo": "outdoor", "icone": "seta_esq", "rotulo": "ESPIRAL GIGANTE", "gatilho": "espiral"}]},
    {"tipo": "chegada", "narracao": "Quarenta minutos depois, Pip chega à padaria.", "reacao": "alegria"},
    {"tipo": "punchline", "virada": "autoapelo", "narracao": "O padeiro entrega o pão. Depois aponta a saída. Fica à direita.", "gatilho": "direita", "texto_final": "À DIREITA", "reacao": "susto"}
  ],
  "fatos_a_conferir": []
}"""

REGRAS = """REGRAS:
 - O TEMA pode ser QUALQUER assunto. Transforme-o numa REGRA DE CIDADE: uma frase, um verbo, algo que se ve da rua. Se o tema ja for uma regra ("ninguem pode..."), use-a.
   Assuntos serios (economia, ciencia, historia) funcionam como METAFORA: a regra ilustra o mecanismo (ex.: inflacao -> "nesta cidade, nenhum preco pode ficar parado").
 - A cidade e FICTICIA e o video diz isso (o sistema escreve "uma cidade inventada"). Se o usuario disser que e uma lei REAL, so afirme isso se for amplamente documentado e liste em "fatos_a_conferir".
 - Fatos reais usados no meio da historia (como algo funciona) precisam ser verdadeiros. Nao copie roteiro, personagem ou marca de ninguem.
 - Cada frase = UMA imagem que cabe numa cena. Nomes de personagem e de ruas inventados, curtos.
 - "gatilho" = trecho EXATO (1 a 3 palavras) da narracao no instante em que o objeto aparece (sincroniza imagem e voz).
 - "rotulo" de objetos: MAIUSCULAS, ate 22 caracteres. "regra.curto": 3 a 5 palavras em MAIUSCULAS (vai num selo fixo no topo da tela).
 - "regra.palavra_proibida": a palavra da narracao que aparece destacada nas legendas quando dita (ex.: "direita").
 - degrau nivel 4: use "camera":"alto" no primeiro deles; "rotulo_tempo" (ex.: "3 anos depois") em no maximo um degrau.
 - "quebra": true num degrau em que alguem desrespeita a regra (o selo da regra balanca em vermelho).
 - Sem emojis, sem hashtags, sem "inscreva-se"."""


def _saida_json_aviso() -> str:
    return ("FORMATO DA RESPOSTA: devolva SOMENTE um objeto JSON valido (sem comentarios, sem texto antes ou depois, sem HTML, sem codigo). "
            "Se o chat oferecer arquivo/artefato, entregue um arquivo .json com o mesmo conteudo.")


def _canal_txt(canal: dict) -> str:
    regras = "\n".join(f" - {r}" for r in (canal.get("regras_globais") or []))
    return (f"CANAL: {canal.get('nome', '')}\nNicho: {canal.get('nicho', '')}\nPublico: {canal.get('publico', '')}\nTom: {canal.get('tom', '')}\n"
            + (f"Regras do canal:\n{regras}\n" if regras else ""))


def n_degraus(duracao: int) -> int:
    return max(3, min(7, round(duracao / 10)))


def prompt_completo(canal: dict, tema: str, duracao: int, anteriores: list[str], formato: str) -> str:
    palavras = int(duracao * PALAVRAS_POR_SEG)
    nd = n_degraus(duracao)
    ant = ("Titulos ja usados (nao repita o angulo): " + "; ".join(anteriores[:20]) + "\n") if anteriores else ""
    return f"""Voce e roteirista e diretor de Shorts animados em 3D no estilo "nesta cidade ninguem pode..." (cidadezinha de blocos, estilo Roblox).
Crie o video sobre o tema: "{tema}".
{_canal_txt(canal)}{ant}
DURACAO ALVO: {duracao} s (~{palavras} palavras de narracao no total). Formato de entrega: {formato}. Narracao em portugues do Brasil.

{GRAMATICA.format(palavras=palavras, duracao=duracao, n_deg=nd)}

{CATALOGO}

{REGRAS}

Responda com este JSON (a forma de cada campo; NAO copie o conteudo, ele e de outro tema; o seu video tem {nd} degraus):
{EXEMPLO}

{_saida_json_aviso()}"""


def skill_myhub_path() -> Path:
    return AQUI / "SKILL_MYHUB.md"


def gerar_roteiro(llm, canal: dict, tema: str, duracao: int, anteriores: list[str], formato: str, parse, log) -> dict:
    """Devolve o spec normalizado (spec.normalizar). llm(prompt, json_mode=True) -> texto."""
    erro = ""
    for tent in range(3):
        extra = f"\n\nSUA RESPOSTA ANTERIOR FOI REJEITADA: {erro}. Corrija e devolva o JSON COMPLETO." if erro else ""
        try:
            return S.normalizar(parse(llm(prompt_completo(canal, tema, duracao, anteriores, formato) + extra, True)), tema, canal)
        except (ValueError, KeyError, TypeError, AttributeError) as e:  # JSONDecodeError e ValueError
            erro = str(e)[:260]
            log(f"   roteiro: resposta invalida ({erro}); tentativa {tent + 1}/3")
    raise RuntimeError(f"O MyHub nao devolveu um roteiro valido em 3 tentativas: {erro}")
