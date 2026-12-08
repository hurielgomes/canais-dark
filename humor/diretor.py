"""diretor.py - decide o que aparece em cada cena: IA (MyHub/Gemini) quando disponivel; senao diretor local por palavras-chave.
Saida: lista de 'direcoes' (uma por cena) no formato lido por compilar.py."""
import json, re
from . import props_lib, vocab as V

SCHEMA_EXEMPLO = {"cenas": [{
    "n": 1, "foco": "objeto", "cenario": "parede", "cor": "azul", "hora": "dia", "chip": {"texto": "A VISITA CHEGOU", "cor": "vermelho"},
    "personagens": [{"quem": "B", "slot": "esq", "pose": "parado", "expr": "nervoso", "acoes": [{"tipo": "entra_esq", "em": "inicio"}]}],
    "props": [{"ref": "porta", "maior_dimensao_m": 2.1, "local": "chao", "slot": "centro", "destaque": True},
              {"ref": "campainha", "maior_dimensao_m": 0.12, "local": "parede", "junto_de": "porta", "lado": "dir", "y_m": 1.3, "destaque": True, "acoes": [{"tipo": "pulsar", "em": "campainha"}]}],
    "gags": [{"tipo": "texto", "em": "campainha", "texto": "DIM-DOM!", "estilo": "pop", "pos": [0.5, 0.2]}, {"tipo": "zoom_punch", "em": "campainha"}],
    "destaques": ["visita", "campainha"], "transicao": "corte"}]}

REGRAS = """Voce e o DIRETOR de um video de humor em animacao cartoon 2D (shorts verticais, estilo flat com contorno grosso). A imagem e montada por CODIGO a partir de um JSON: \
voce escolhe cenario, personagens, objetos, acoes e efeitos DO CATALOGO e define QUANDO cada coisa acontece, citando a PALAVRA da narracao.

PRINCIPIO: ilustre a IDEIA da cena, nao cada palavra dita. Menos e mais: composicao limpa, um assunto principal por cena, nada empilhado. O personagem NEM SEMPRE e o foco: quando a ideia e um objeto ou um lugar, o objeto e o foco.

REGRAS
1. Devolva um unico objeto JSON {"cenas":[...]} com UMA entrada para CADA cena da narracao, na mesma ordem (n = 1..N). Sem Markdown, sem comentarios.
2. "foco" de cada cena (obrigatorio) e o que limita a lotacao:
   - "personagem": 1 a 2 personagens + ate 3 objetos (reacao, fala, acao do personagem).
   - "objeto": o objeto/lugar e a estrela: objeto grande no centro + ate 3 objetos de apoio + 0 a 2 personagens pequenos nas laterais.
   - "dialogo": 2 personagens conversando, ate 1 objeto.
   - "ambiente": sem protagonista (lugar, situacao, passagem de tempo): ate 4 objetos e 0 a 2 personagens pequenos.
   - "grupo": ate 3 personagens juntos, ate 1 objeto.
3. CENARIO COERENTE: escolha o cenario do ASSUNTO e MANTENHA em todas as cenas. So mude de lugar quando a narracao disser explicitamente que mudou (escola, rua, parque...). "parede" e o cenario padrao para interiores e reformas (parede lisa de uma cor + piso): ideal para portas, moveis e objetos de parede. Use "abstrato" (com "cor" do tema) so em cenas com numeros/medidores. Nunca use rua, parque ou sala_aula para um assunto de casa.
4. ESCALA REAL: para cada objeto informe "maior_dimensao_m" = a maior medida real dele em METROS (o personagem tem 1.7). Exemplos: porta 2.1, geladeira 1.8, sofa 2.0, mesa 1.5, cadeira 0.9, escada 2.0, carro 4.0, bicicleta 1.7, lata de tinta 0.3, martelo 0.35, celular 0.15, campainha 0.12, copo 0.12, bomba 0.35. O motor ajusta o desenho a essa escala (objetos muito pequenos sao realcados). Use "destaque": true no objeto-chave da cena.
5. ONDE FICA CADA OBJETO ("local"): "chao" (apoiado no piso), "parede" (fixo na parede: campainha, quadro, relogio, interruptor; informe "y_m" = altura do chao em metros, ex.: campainha 1.3, quadro 1.6, relogio 2.2) ou "ar" (flutuando/voando/caindo). Objeto de parede fica atras dos personagens. Objeto que pertence a outro (campainha da porta, ondas do celular, coracao do personagem) usa "junto_de": "<ref do outro objeto ou personagem1>" e "lado": "cima|esq|dir".
6. Nao coloque dois objetos no mesmo lugar nem objetos em cima de personagens. No maximo o que o foco permite; na duvida, use menos. Objetos so se aparecem na fala ou sao necessarios para entende-la.
7. Props: "ref" em snake_case sem acento. Se o objeto esta em OBJETOS EXISTENTES e faz sentido, use esse nome e NAO escreva "novo". Se nao existe, escreva "novo" com uma descricao visual curta e especifica (cor, forma, partes, vista de frente). Objetos existentes so se fizerem sentido para a fala.
8. Personagens: "A" e o mascote. B, C e D sao coadjuvantes (visita, vizinho, chefe, apresentador...). Varie quem aparece e a posicao (esq, centro, dir). EXPRESSOES: a base e neutro/sorrindo/feliz/pensativo/confuso; reserve deslumbrado, chocado, bravo, morto, zonzo para os picos (no maximo 1 a cada 3 cenas).
9. Tempo: "em" = palavra da narracao (copie a palavra como esta no texto) em que o evento comeca; "fim" = palavra em que termina (opcional); tambem vale "inicio", "meio", "fim" ou segundos ("2.5s").
10. Texto na tela ("texto"): palavras de impacto curtas (ate 3, MAIUSCULAS) so nos picos de humor. Numeros da fala: "contador" (de/ate/unidade); niveis: "medidor" ou "barra" (0 a 1). Efeitos (gags): no maximo 4 por cena; explosao/estilhacar/zoom_punch/shake nos picos; informe "alvo" (ref do objeto ou "personagem1") em explosao, anel_choque, fumaca, brilhos, seta e aura.
11. "destaques": 1 a 3 palavras-chave da narracao (amarelas na legenda). "chip" (ate 3 palavras) so quando ajuda a situar o assunto. Acoes de movimento (flutuar, queda, atravessar, pular) ja trocam a pose sozinhas.
12. Ultima cena (pergunta ao publico): efeito "comentario" com UMA palavra de "texto" que apareca na narracao deste video (objeto, sentimento ou personagem central). Nunca reaproveite palavras de outros videos."""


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
