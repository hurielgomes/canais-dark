"""diretor.py - decide o que aparece em cada cena: IA (MyHub/Gemini) quando disponivel; senao diretor local por palavras-chave.
Saida: lista de 'direcoes' (uma por cena) no formato lido por compilar.py."""
import json, re
from . import props_lib, vocab as V

SCHEMA_EXEMPLO = {
    "conceito_visual": {
        "ideia_central": "a chuva vira calendario: um calendario de 100 dias vai sendo marcado enquanto a agua sobe pela tela",
        "elementos_do_video": ["calendario", "nivel", "tela_celular"],
        "por_que": "o assunto e sobre dias passando e algo que cresce; so por isso calendario e nivel de agua",
        "cenario_base": "parede", "cor": "azul",
        "objetos": [{"ref": "porta", "descricao": "porta de madeira marrom fechada com macaneta dourada, vista de frente", "maior_dimensao_m": 2.1, "local": "chao"},
                    {"ref": "campainha", "descricao": "placa branca pequena com botao redondo vermelho", "maior_dimensao_m": 0.12, "local": "parede"}]},
    "cenas": [
        {"n": 1, "foco": "personagem", "cenario": "parede", "cor": "azul", "hora": "noite",
         "personagens": [{"quem": "A", "slot": "centro", "expr": "nervoso", "eventos": [{"em": "rio", "expr": "chocado"}]}],
         "elementos": [{"tipo": "calendario", "titulo": "CHUVA", "dias": 100, "marcar": "icone", "icone": "gota", "cor": "azul", "em": "chovesse", "fim": "cem",
                        "chaves": [{"em": "primeiro", "v": 1}, {"em": "trinta", "v": 30}, {"em": "cem", "v": 100}]},
                       {"tipo": "nivel", "onde": "tela", "de": 0, "ate": 0.7, "em": "rio", "fim": "cem", "rotulo": "NIVEL DA AGUA"}],
         "gags": [{"tipo": "zoom_punch", "em": "rio"}], "destaques": ["cem", "chuva", "rio"], "transicao": "corte"},
        {"n": 2, "foco": "elemento", "cenario": "parede", "cor": "azul",
         "personagens": [{"quem": "B", "slot": "esq", "expr": "confuso"}],
         "elementos": [{"tipo": "tela_celular", "titulo": "GRUPO DA FAMILIA", "em": "mensagem", "fica": "cena",
                        "mensagens": [{"de": "outro", "texto": "Previsao: chuva por 100 dias", "em": "mensagem"}, {"de": "eu", "texto": "Como assim??", "em": "como"}]}],
         "destaques": ["mensagem", "grupo"], "transicao": "corte"},
        {"n": 3, "foco": "objeto", "cenario": "parede", "cor": "azul", "hora": "noite",
         "personagens": [{"quem": "B", "slot": "esq", "pose": "parado", "expr": "nervoso"}],
         "props": [{"ref": "porta", "maior_dimensao_m": 2.1, "local": "chao", "slot": "centro", "destaque": True},
                   {"ref": "campainha", "maior_dimensao_m": 0.12, "local": "parede", "junto_de": "porta", "lado": "dir", "y_m": 1.3, "destaque": True, "acoes": [{"tipo": "pulsar", "em": "campainha"}]}],
         "gags": [{"tipo": "texto", "em": "campainha", "texto": "DIM-DOM!", "estilo": "pop", "pos": [0.5, 0.2]}], "destaques": ["visita", "campainha"], "transicao": "corte"}]}

REGRAS = """Voce e o DIRETOR de um video de humor em animacao cartoon 2D (shorts verticais, estilo flat com contorno grosso). A imagem e montada por CODIGO a partir de um JSON: \
voce planeja o TRATAMENTO VISUAL do video inteiro (o que aparece na tela, alem de personagens e objetos) e, cena a cena, escolhe cenario, personagens, objetos, elementos visuais, acoes e efeitos DO CATALOGO, \
dizendo QUANDO cada coisa acontece pela PALAVRA da narracao.

PRINCIPIO: ilustre a IDEIA, nao cada palavra. Para cada cena pergunte: "que imagem faz o espectador entender e rir mesmo sem ouvir?". Menos e mais: composicao limpa, um assunto principal por cena, nada empilhado. \
O personagem NEM SEMPRE e o foco: quando a ideia e um objeto, um lugar ou uma informacao, ela e o foco.

PASSO 1 - "conceito_visual" (obrigatorio, vem ANTES das cenas): leia a narracao inteira e decida
 - "ideia_central": em uma frase, como ESTE assunto vira imagem (a imagem recorrente do video);
 - "elementos_do_video": quais ELEMENTOS visuais (lista abaixo) este assunto realmente pede, e "por_que" (uma frase). Pode ser lista vazia.
 - "cenario_base" e "cor": o lugar e a cor dominante.
 - "objetos": o LIVRO DE OBJETOS do video: cada objeto que aparece em 2 ou mais cenas, ou que e central, e definido UMA vez aqui ("ref", "descricao" visual curta, "maior_dimensao_m", "local"). Nas cenas, use so o "ref" (nunca descreva de novo): o mesmo objeto tem o mesmo desenho em todo o video.
Elementos so entram quando AGREGAM: informacao (quanto, quando, quem), prova, humor ou tensao. NAO use contador, grafico ou qualquer elemento por habito; muitos videos nao precisam de nenhum. \
Se a fala nao traz quantidade, passagem de tempo, conversa, comparacao ou noticia, prefira personagens, objetos e reacoes.

ELEMENTOS (em "elementos": [...] da cena; cada um com "tipo", "em" e "fim" = palavras da narracao; "fica": "cena" mantem ate o fim; "pos": [x,y] opcional em fracoes da tela):
 - calendario {dias, titulo, marcar: "x|pintar|icone", icone, cor, chaves}: passagem de dias (ex.: 100 dias de chuva).
 - grade {n, icone: "pessoa|gota|raio|moeda|estrela|coracao|quadrado|circulo", titulo, cor, unidade, chaves}: muitas unidades que vao enchendo (pessoas, aquecedores, moedas).
 - relogio {de: [h,m], ate: [h,m], voltas, rotulo}: tempo curto passando (3 minutos, 3 segundos).
 - nivel {onde: "tela|caixa", de, ate (0 a 1), cor, rotulo, chaves}: agua/liquido subindo (enchente, copo, bateria).
 - termometro {de, ate (0 a 1), rotulo: "42°C", chaves}: calor/febre/tensao.
 - placar {esq: {nome, de, ate}, dir: {nome, de, ate}}: disputa entre dois lados.
 - manchete {texto, sub, fonte}: noticia, boato, "saiu no jornal".
 - tela_celular {titulo, mensagens: [{de: "eu|outro", texto, em}]}: mensagem, grupo, notificacao.
 - linha_do_tempo {marcos: ["1989", "1995", ...], cor}: historia, antes e depois, anos.
 - lista {titulo, itens: [{texto, em}], marcar: "check|x"}: passos, regras, o que dar errado.
 - balao {alvo: "personagem1", texto, tipo: "fala|pensamento|grito", lado}: fala ou pensamento de quem esta em cena (curto).
 - titulo {texto, destaque, faixa}: abertura/gancho (destaque = 2a linha amarela; faixa = etiqueta como "SPOILER").
 - cartao {texto, sub, cor, fundo}: virada, aviso, piada final, "PARTE 2".
 - enquete {pergunta, opcoes: [...3 a 5 respostas criativas]}: pergunta ao publico no fim.
 "chaves": [{"em": palavra, "v": valor}] amarram o valor de calendario, grade, nivel e termometro a palavras da fala (o calendario marca o dia 30 quando a narracao diz "dia trinta"). Use sempre que a fala cita marcos.
 Elementos grandes (tela_celular, manchete, lista, enquete, cartao) ocupam a cena: use "foco": "elemento". No maximo 2 elementos por cena.

REGRAS DAS CENAS
1. Devolva UM objeto JSON {"conceito_visual": {...}, "cenas": [...]} com UMA entrada para CADA cena da narracao, na mesma ordem (n = 1..N). Sem Markdown, sem comentarios.
2. "foco" de cada cena (obrigatorio) e o que limita a lotacao:
   - "personagem": 1 a 2 personagens + ate 3 objetos (reacao, fala, acao do personagem), com elementos pequenos (calendario, relogio, nivel...) no topo.
   - "objeto": o objeto/lugar e a estrela: objeto grande no centro + ate 3 objetos de apoio + 0 a 2 personagens pequenos nas laterais.
   - "elemento": um elemento visual grande e a estrela (celular, jornal, lista, enquete, calendario grande): 0 a 1 personagem pequeno na lateral, ate 2 objetos.
   - "dialogo": 2 personagens conversando, ate 1 objeto. "ambiente": sem protagonista, ate 4 objetos. "grupo": ate 3 personagens, ate 1 objeto.
3. CENARIO COERENTE: use o cenario do ASSUNTO e MANTENHA em todas as cenas; so mude de lugar quando a narracao disser que mudou. "parede" e o padrao para interiores e reformas (parede lisa + piso). "abstrato" so em cenas de elemento/numeros.
4. ESCALA REAL: para cada objeto informe "maior_dimensao_m" (maior medida real em METROS; o personagem tem 1.7): porta 2.1, geladeira 1.8, sofa 2.0, mesa 1.5, cadeira 0.9, carro 4.0, lata de tinta 0.3, celular 0.15, campainha 0.12, copo 0.12, bomba 0.35. Use "destaque": true no objeto-chave.
5. ONDE FICA CADA OBJETO ("local"): "chao" (apoiado no piso: moveis, maquinas, portas, qualquer coisa grande), "parede" (SO objetos pequenos presos na parede, ate 0.9 m: campainha, quadro, relogio, interruptor, painel; informe "y_m" = altura do chao, ex.: 1.3) ou "ar" (SO o que voa, cai ou flutua de verdade; use junto de uma acao flutuar/queda). Maquina, dispensador, balcao e movel NUNCA ficam na parede nem no ar. Objeto que pertence a outro usa "junto_de": "<ref ou personagem1>" e "lado": "cima|esq|dir". Nao coloque dois objetos no mesmo lugar nem objetos em cima de personagens; na duvida, use menos.
   "destaque": true = ESTRELA da cena: o objeto fica grande e no centro da imagem (palco), sem seguir a altura real. Objetos de contexto (sem destaque) seguem tamanho e altura reais.
6. Props: "ref" em snake_case sem acento. Se o objeto esta em OBJETOS EXISTENTES e o desenho descrito ao lado e o que voce quer, use esse nome e NAO escreva "novo". Cuidado com palavras de dois sentidos (botao de roupa x botao de apertar, banco de sentar x banco financeiro): se o desenho existente nao e o que a historia pede, crie um ref novo (ex.: botao_de_apertar) com "novo". Se nao existe, escreva "novo" com uma descricao visual curta (cor, forma, partes, vista de frente) e um "ref" proprio (nunca "novo" como nome).
7. Personagens: "A" e o mascote; B, C e D sao coadjuvantes. Varie quem aparece e a posicao. EXPRESSOES: base neutro/sorrindo/feliz/pensativo/confuso; deslumbrado, chocado, bravo, morto, zonzo so nos picos (no maximo 1 a cada 3 cenas).
8. Tempo: "em" = palavra da narracao (copie a palavra como esta no texto); "fim" = palavra em que termina; tambem vale "inicio", "meio", "fim" ou segundos ("2.5s").
9. SONS E VOZES viram imagem: quando algo "chamou", "tocou", "gritou" ou "disse", use um balao do proprio objeto/personagem (elemento "balao" com "alvo" = ref do objeto, texto curto como "SENHA 7!") ou texto/onomatopeia; nunca deixe um som sem imagem.
   Narracao abstrata ou metaforica: mostre a acao literal mais simples e a REACAO do personagem; nao ilustre metafora com objetos soltos. Se uma frase for um comentario/explicacao sem imagem possivel, use um cartao com a ideia em 3 a 6 palavras ou so o personagem reagindo.
9b. Texto na tela ("texto"): palavras de impacto curtas (ate 3, MAIUSCULAS) so nos picos. Efeitos (gags): no maximo 4 por cena; informe "alvo" (ref do objeto ou "personagem1") em explosao, anel_choque, fumaca, brilhos, seta e aura.
10. "destaques": 1 a 3 palavras-chave (amarelas na legenda). "chip" (ate 3 palavras) so quando ajuda. Acoes de movimento (flutuar, queda, atravessar, pular) ja trocam a pose sozinhas.
11. Cena 1: considere um "titulo" de gancho (com "faixa" se houver spoiler). Ultima cena (pergunta ao publico): "enquete" com 3 a 5 respostas criativas OU o efeito "comentario" com UMA palavra que apareca na narracao. Nunca reaproveite palavras de outros videos."""


def prompt_direcao(roteiro, duracoes, palavras_cena, canal):
    ind = props_lib.indice()
    objetos = [(n + (' (' + ind[n]['descricao'] + ')' if ind.get(n, {}).get('descricao') else '')) for n in props_lib.listar() if not n.startswith('_')]
    blocos = []
    for i, c in enumerate(roteiro['cenas'], 1):
        blocos.append('CENA %d (%.1f s): %s' % (i, duracoes[i - 1], c['narracao'].strip()))
    mascote = canal.get('humor_personagem', 'A')
    return '\n\n'.join([REGRAS,
        'CATALOGO:\n' + json.dumps(V.catalogo_para_prompt(), ensure_ascii=False, indent=1),
        'OBJETOS EXISTENTES (ref e, entre parenteses, o que o desenho mostra; use o ref so se o desenho serve): ' + '; '.join(objetos),
        'MASCOTE DESTE CANAL: ' + str(mascote) + (('. Elenco de apoio permitido: ' + ', '.join(canal['humor_elenco'])) if canal.get('humor_elenco') else ''),
        'FORMATO (exemplo com conceito_visual e 3 cenas de tipos diferentes; copie a estrutura, nao o conteudo):\n' + json.dumps(SCHEMA_EXEMPLO, ensure_ascii=False),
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
        if i == 1 and 0 < len(str(roteiro.get('titulo', ''))) <= 48: gags_el = [{'tipo': 'titulo', 'texto': str(roteiro['titulo']), 'em': 'inicio', 'fim': 'meio'}]
        else: gags_el = []
        out.append({'n': i, 'elementos': gags_el, 'cenario': cen, 'hora': hora, 'cor': ['azul', 'verde', 'laranja', 'roxo'][i % 4],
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
    conceito = dados.get('conceito_visual') if isinstance(dados, dict) else None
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
    return out, (conceito if isinstance(conceito, dict) else None)
