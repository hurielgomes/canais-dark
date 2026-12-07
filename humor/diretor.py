"""diretor.py - decide o que aparece em cada cena: IA (MyHub/Gemini) quando disponivel; senao diretor local por palavras-chave.
Saida: lista de 'direcoes' (uma por cena) no formato lido por compilar.py."""
import json, re
from . import props_lib, vocab as V

SCHEMA_EXEMPLO = {"cenas": [{
    "n": 1, "cenario": "rua", "hora": "dia", "chip": {"texto": "GRAVIDADE: OFF", "cor": "vermelho"},
    "personagens": [{"quem": "A", "slot": "centro", "tam": 1.0, "pose": "parado", "expr": "neutro",
                     "eventos": [{"em": "pulo", "pose": "comemorando", "expr": "surpreso"}],
                     "acoes": [{"tipo": "entra_pop", "em": "inicio"}, {"tipo": "flutuar", "em": "pulo", "dur": 1.5, "altura": 0.2}]}],
    "props": [{"ref": "copo_agua", "slot": "chao_esq", "tam": 0.16, "acoes": [{"tipo": "estilhacar", "em": "explode"}]},
              {"ref": "ondas_vibracao", "novo": "tres arcos amarelos de vibracao", "junto_de": "celular", "lado": "dir", "tam": 0.1},
              {"ref": "geladeira", "novo": "geladeira branca de duas portas com puxadores", "slot": "chao_dir", "tam": 0.3}],
    "gags": [{"tipo": "zoom_punch", "em": "pulo"}, {"tipo": "texto", "em": "pulo", "fim": "alto", "texto": "PULOU!", "estilo": "pop", "pos": [0.68, 0.3]},
             {"tipo": "contador", "em": "cinco", "de": 0, "ate": 5, "unidade": "s", "pos": "topo"}],
    "destaques": ["gravidade", "pulo"], "transicao": "corte"}]}

REGRAS = """Voce e o DIRETOR de um video de humor em animacao cartoon 2D (shorts verticais, estilo flat com contorno grosso). A imagem e montada por CODIGO a partir de um JSON: \
voce escolhe cenarios, personagens, poses, expressoes, objetos (props), acoes e efeitos DO CATALOGO e define QUANDO cada coisa acontece, citando a PALAVRA da narracao em que ela ocorre.

REGRAS
1. Devolva um unico objeto JSON {"cenas":[...]} com UMA entrada para CADA cena da narracao, na mesma ordem (n = 1..N). Sem Markdown, sem comentarios.
2. Cada cena conta UMA ideia visual clara e engracada. Exagere: reacoes faciais, mudancas de escala, explosoes, numeros subindo, comparacoes absurdas. A imagem deve mostrar o que a fala diz.
3. VARIE os cenarios: no maximo 2 cenas seguidas no mesmo cenario; alterne com "abstrato" (cor do tema) nas cenas de conceito, numeros e ideias. Varie tambem personagem em cena (so A, A+B, C sozinho...) e a posicao (esq, centro, dir).
   O personagem "A" (mascote) aparece na maioria das cenas; B, C e D sao coadjuvantes (professor, chefe, apresentador, amigo...). Cenas puramente graficas (numeros, medidores) podem usar o cenario "abstrato" com cor do tema.
4. Use SOMENTE valores do CATALOGO. Se faltar algo, escolha o mais proximo; nunca invente nomes de pose, expressao, acao ou efeito.
5. Tempo: "em" = palavra da narracao (copie a palavra exatamente como esta no texto) em que o evento comeca; "fim" = palavra em que termina (opcional). Tambem vale "inicio", "meio", "fim" ou segundos como "2.5s".
6. Props (objetos): "ref" em snake_case sem acento. Se o objeto esta em OBJETOS EXISTENTES, use esse nome e NAO escreva "novo". Se nao existe, escreva "novo" com uma descricao visual curta e especifica (cor, forma, partes). No maximo 3 props por cena.
   - "tam" = altura do objeto como fracao da altura da tela. Use 0.10 a 0.30 (o personagem mede 0.34). NUNCA passe de 0.34; so um fundo gigante (predio, montanha) usa "gigante": true.
   - Cada prop em um slot diferente e longe do slot do personagem (personagem em "centro" => props em chao_esq / chao_dir; objetos no alto em ar_esq / ar_dir). O objeto principal da fala pode ficar ao lado do personagem, nunca na frente dele.
7. Texto na tela ("texto"): palavras de impacto curtas (ate 3 palavras, MAIUSCULAS) so nos picos de humor. Numeros da fala: use "contador" (de/ate/unidade); percentuais ou niveis: "medidor" ou "barra" (valores de 0 a 1).
8. Efeitos (gags): no maximo 5 por cena; use explosao/estilhacar/zoom_punch/shake nos momentos de maior impacto e "flash" ou "zoom" em "transicao" para virar de assunto.
9. "destaques": 1 a 3 palavras-chave da narracao (as que aparecem em amarelo na legenda).
10. "chip" (etiqueta no topo, ate 3 palavras) so quando ajuda a situar o assunto.
11. EXPRESSOES: a base e neutro/sorrindo/feliz/pensativo/confuso. Reserve deslumbrado, chocado, bravo, morto, zonzo para os picos (no maximo 1 a cada 3 cenas) e varie as poses entre cenas.
12. Acoes de movimento (flutuar, queda, atravessar, pular) ja trocam a pose do personagem sozinhas; para reacoes use "eventos" com pose/expr.
13. Na ultima cena (pergunta ao publico) use o efeito "comentario" com UMA palavra em "texto" que apareca na propria narracao deste video (o objeto, o sentimento ou o personagem central). Nunca reaproveite palavras de outros videos.
14. OBJETOS EXISTENTES so devem ser usados quando fizerem sentido para a fala; nao use um objeto so porque ele esta na lista.
15. Efeitos visuais colados em outro objeto (ondas de vibracao no celular, coracao acima do personagem, faiscas): use no prop "junto_de": "<ref do outro objeto ou personagem1>" e "lado": "cima|esq|dir". Nos efeitos (explosao, anel_choque, fumaca, brilhos, seta, aura) informe "alvo" com o ref do objeto ou "personagem1"."""


def prompt_direcao(roteiro, duracoes, palavras_cena, canal):
    objetos = [n for n in props_lib.listar() if not n.startswith('_')]
    blocos = []
    for i, c in enumerate(roteiro['cenas'], 1):
        blocos.append('CENA %d (%.1f s): %s' % (i, duracoes[i - 1], c['narracao'].strip()))
    mascote = canal.get('humor_personagem', 'A')
    return '\n\n'.join([REGRAS,
        'CATALOGO:\n' + json.dumps(V.catalogo_para_prompt(), ensure_ascii=False, indent=1),
        'OBJETOS EXISTENTES (use estes nomes em "ref" quando servirem): ' + ', '.join(objetos),
        'MASCOTE DESTE CANAL: ' + str(mascote) + (('. Elenco de apoio permitido: ' + ', '.join(canal['humor_elenco'])) if canal.get('humor_elenco') else ''),
        'FORMATO (exemplo de UMA cena; copie a estrutura):\n' + json.dumps(SCHEMA_EXEMPLO, ensure_ascii=False),
        'TITULO DO VIDEO: ' + str(roteiro.get('titulo', '')),
        'NARRACAO POR CENA:\n' + '\n'.join(blocos)])


def _parse(texto, cv=None):
    t = re.sub(r'^```(?:json)?\s*|\s*```$', '', (texto or '').strip())
    a, b = t.find('{'), t.rfind('}')
    if a < 0 or b < a: raise ValueError('resposta sem JSON')
    t = t[a:b + 1]
    try: return json.loads(t)
    except Exception:  # noqa
        p = getattr(cv, '_parse_json', None) if cv is not None else None
        if callable(p): return p(t)
        t2 = re.sub(r',\s*([}\]])', r'\1', t); return json.loads(t2)


# ------------------------------------------------------------------ diretor local (sem IA)
KW_CENARIO = [('sala_aula', 'escola aula prova professor professora nota aluno estudar caderno materia'), ('quarto', 'dormir quarto cama sono acordar travesseiro madrugada'),
              ('cozinha', 'cozinha comida geladeira fogao panela comer fome receita'), ('escritorio', 'trabalho chefe reuniao escritorio empresa salario computador'),
              ('espaco', 'espaco planeta lua estrela orbita gravidade universo foguete'), ('parque', 'parque arvore natureza animal passeio floresta'),
              ('abstrato', 'corpo energia caloria calorias celula celulas coracao cerebro metabolismo porcento dados quimica temperatura')]
KW_EXPR = [('medo', 'medo susto perigo risco ameaca'), ('chocado', 'explode explodiu explosao boom caiu bateu quebrou'), ('rindo', 'rir rindo engracado piada gargalhada'),
           ('triste', 'triste chorar chorando perdeu perda'), ('deslumbrado', 'incrivel maravilhoso genial'), ('bravo', 'raiva bravo irritado furioso'), ('cansado', 'cansado exausto sono')]
KW_POSE = [('correndo', 'corre correr correndo fugir'), ('caindo', 'cai caiu cair queda'), ('flutuando', 'flutua flutuar voa voar voando'), ('apontando_cima', 'ideia ideias'), ('comemorando', 'ganhou venceu vitoria festa'), ('facepalm', 'vergonha erro errou'), ('encolhido', 'medo susto perigo')]


def _tem(txt, palavras):
    toks = set(re.findall(r'\w+', V._sem_acento(txt)))
    return [p for p in palavras.split() if p in toks]


def dirigir_local(roteiro, canal, log=print):
    n = len(roteiro['cenas']); out = []; cen_ant = None; alt = 0
    mascote = canal.get('humor_personagem', 'A')
    for i, c in enumerate(roteiro['cenas'], 1):
        txt = c['narracao']; low = V._sem_acento(txt)
        cen = next((k for k, kw in KW_CENARIO if _tem(low, kw)), cen_ant or 'rua'); cen_ant = cen
        hora = 'noite' if _tem(low, 'noite madrugada lua escuro') else ('tarde' if _tem(low, 'tarde entardecer') else 'dia')
        expr = next((k for k, kw in KW_EXPR if _tem(low, kw)), None) or ('pensativo' if '?' in txt else ('surpreso' if '!' in txt else ('feliz' if i == n else 'neutro')))
        pose = next((k for k, kw in KW_POSE if _tem(low, kw)), None) or ('acenando' if i == n else ('ombros' if '?' in txt else 'parado'))
        palavras = [re.sub(r'[^\w]', '', w) for w in txt.split()]
        gags, props = [], []
        for w in palavras:   # objetos que a biblioteca conhece
            if len(w) >= 4 and len(props) < 2 and not any(p['ref'] == (props_lib.achar(w) or '') for p in props):
                r = props_lib.achar(w) if V.slug(w) not in ('para', 'como', 'mais', 'voce', 'quando', 'sobre') else None
                if r and r != '_generico':
                    alt += 1; props.append({'ref': r, 'slot': 'chao_dir' if alt % 2 else 'chao_esq', 'tam': 0.2, 'acoes': [{'tipo': 'entra_pop', 'em': w}]})
        m = re.search(r'(\d[\d.,]*)\s*(%|por cento|kcal|segundos?|dias?|anos?|horas?|vezes|metros?|km|graus)?', txt)
        if m:
            try:
                val = float(m.group(1).replace('.', '').replace(',', '.')); un = {'por cento': '%'}.get(m.group(2), m.group(2) or '')
                gags.append({'tipo': 'contador', 'em': m.group(1).strip('.,'), 'de': 0, 'ate': val, 'unidade': un, 'pos': 'topo'})
            except ValueError: pass
        if _tem(low, 'explode explodiu explosao boom'): gags += [{'tipo': 'zoom_punch', 'em': next((w for w in palavras if V.slug(w).startswith('explo') or V.slug(w) == 'boom'), 'meio')}]
        if _tem(low, 'rapido velocidade corre correr correndo'): gags.append({'tipo': 'linhas_velocidade', 'em': 'inicio'})
        if i == n: gags.append({'tipo': 'comentario', 'em': 'meio', 'texto': canal.get('humor_cta_palavra', 'EU')})
        out.append({'n': i, 'cenario': cen, 'hora': hora, 'cor': ['azul', 'verde', 'laranja', 'roxo'][i % 4],
                    'personagens': [{'quem': mascote, 'slot': 'centro', 'pose': pose, 'expr': expr, 'acoes': [{'tipo': 'entra_pop', 'em': 'inicio'}] if i == 1 else []}],
                    'props': props, 'gags': gags[:5], 'transicao': 'zoom' if i % 4 == 0 else 'corte'})
    return out


# ------------------------------------------------------------------ direcao por IA
def dirigir_ia(llm, roteiro, duracoes, palavras_cena, canal, log=print, cv=None):
    prompt = prompt_direcao(roteiro, duracoes, palavras_cena, canal)
    texto = llm(prompt, True)
    try: dados = _parse(texto, cv)
    except Exception as e:  # noqa
        log('   direcao: JSON invalido (%s); pedindo uma correcao estrutural...' % str(e)[:80])
        texto = llm('Corrija SOMENTE a sintaxe do JSON abaixo (aspas, virgulas, colchetes), sem mudar o conteudo, e devolva apenas o JSON.\n\n' + (texto or ''), True)
        dados = _parse(texto, cv)
    cenas = dados.get('cenas') if isinstance(dados, dict) else dados
    if not isinstance(cenas, list) or not cenas: raise ValueError('JSON sem a lista "cenas"')
    n = len(roteiro['cenas']); por_n = {}
    for k, c in enumerate(cenas, 1):
        if isinstance(c, dict): por_n[int(c.get('n') or k)] = c
    local = None; out = []
    for i in range(1, n + 1):
        if i in por_n: out.append(por_n[i])
        else:
            local = local or dirigir_local(roteiro, canal, log); out.append(local[i - 1]); log('   direcao: cena %d veio sem direcao da IA; usei o diretor local nela.' % i)
    return out
