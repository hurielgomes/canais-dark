"""vocab.py - vocabulario fechado do motor humor + normalizacao (valor desconhecido -> mais proximo) + registro de lacunas."""
import difflib, re, unicodedata

PERSONAGENS = ['A', 'B', 'C', 'D']
NOMES_PERSONAGEM = {'extrovertido': 'A', 'criativa': 'B', 'apresentador': 'C', 'descontraida': 'D', 'descontraída': 'D', 'menino': 'A', 'garoto': 'A', 'garota': 'B', 'menina': 'B', 'reporter': 'C', 'repórter': 'C'}
CENARIOS = ['parede', 'rua', 'parque', 'sala_aula', 'quarto', 'cozinha', 'escritorio', 'espaco', 'abstrato']
FOCOS = ['personagem', 'objeto', 'dialogo', 'ambiente', 'grupo', 'elemento']
LIMITES_FOCO = {'personagem': (2, 3), 'objeto': (2, 4), 'dialogo': (2, 1), 'ambiente': (2, 4), 'grupo': (3, 1), 'elemento': (1, 2)}   # (max personagens, max objetos)
LOCAIS = ['chao', 'parede', 'ar']
SIN_CENARIO = {'cidade': 'rua', 'rua_cidade': 'rua', 'predio': 'rua', 'escola': 'sala_aula', 'sala': 'parede', 'aula': 'sala_aula', 'casa': 'parede', 'interior': 'parede', 'apartamento': 'parede', 'entrada': 'parede', 'reforma': 'parede', 'obra': 'parede', 'dormitorio': 'quarto', 'cama': 'quarto', 'cozinha_casa': 'cozinha',
               'trabalho': 'escritorio', 'empresa': 'escritorio', 'office': 'escritorio', 'universo': 'espaco', 'galaxia': 'espaco', 'planeta': 'espaco', 'natureza': 'parque', 'campo': 'parque', 'praca': 'parque',
               'corpo': 'abstrato', 'dados': 'abstrato', 'grafico': 'abstrato', 'hud': 'abstrato', 'fundo': 'abstrato', 'neutro': 'abstrato'}
HORAS = ['dia', 'tarde', 'noite']
CORES_FUNDO = ['azul', 'verde', 'laranja', 'vermelho', 'roxo', 'escuro', 'amarelo', 'rosa']
SLOTS = ['ext_esq', 'esq', 'centro', 'dir', 'ext_dir']
SLOTS_PROP = SLOTS + [f'{c}_{s}' for c in ('chao', 'ar', 'meio', 'topo') for s in ('esq', 'centro', 'dir', 'ext_esq', 'ext_dir')] + ['chao', 'ar', 'meio', 'topo']
EXPRESSOES = ['neutro', 'feliz', 'sorrindo', 'rindo', 'surpreso', 'chocado', 'bravo', 'triste', 'chorando', 'nervoso', 'medo', 'convencido', 'entediado', 'apaixonado', 'deslumbrado', 'zonzo', 'morto', 'dor',
              'pensativo', 'cansado', 'determinado', 'confuso', 'sonolento', 'malandro', 'linguinha']
SIN_EXPR = {'felicidade': 'feliz', 'alegria': 'feliz', 'alegre': 'feliz', 'contente': 'feliz', 'animado': 'feliz', 'sorriso': 'sorrindo', 'gargalhada': 'rindo', 'risada': 'rindo', 'espantado': 'surpreso', 'choque': 'chocado', 'assustado': 'medo', 'susto': 'medo',
            'raiva': 'bravo', 'irritado': 'bravo', 'zangado': 'bravo', 'furioso': 'bravo', 'chateado': 'triste', 'tristeza': 'triste', 'choro': 'chorando', 'preocupado': 'nervoso', 'ansioso': 'nervoso', 'suando': 'nervoso',
            'arrogante': 'convencido', 'orgulhoso': 'convencido', 'metido': 'convencido', 'sarcastico': 'convencido', 'sem_graca': 'entediado', 'tedio': 'entediado', 'apaixonada': 'apaixonado', 'amor': 'apaixonado',
            'encantado': 'deslumbrado', 'maravilhado': 'deslumbrado', 'tonto': 'zonzo', 'tontura': 'zonzo', 'desmaiado': 'morto', 'dolorido': 'dor', 'machucado': 'dor', 'pensando': 'pensativo', 'duvida': 'confuso',
            'exausto': 'cansado', 'sono': 'sonolento', 'dormindo': 'sonolento', 'sapeca': 'linguinha', 'bobo': 'linguinha', 'normal': 'neutro', 'serio': 'neutro', 'calmo': 'neutro'}
POSES = ['parado', 'acenando', 'polegar', 'apontando', 'apontando_cima', 'comemorando', 'maos_cintura', 'bracos_cruzados', 'ombros', 'facepalm', 'pensando', 'correndo', 'caminhando', 'caindo', 'flutuando', 'encolhido']
SIN_POSE = {'pulando': 'comemorando', 'pular': 'comemorando', 'vitoria': 'comemorando', 'festa': 'comemorando', 'aceno': 'acenando', 'tchau': 'acenando', 'oi': 'acenando', 'joia': 'polegar', 'positivo': 'polegar',
            'apontar': 'apontando', 'ideia': 'apontando_cima', 'cintura': 'maos_cintura', 'cruzado': 'bracos_cruzados', 'braco_cruzado': 'bracos_cruzados', 'duvida': 'ombros', 'nao_sei': 'ombros', 'vergonha': 'facepalm',
            'pensativo': 'pensando', 'corrida': 'correndo', 'corre': 'correndo', 'andando': 'caminhando', 'anda': 'caminhando', 'queda': 'caindo', 'cai': 'caindo', 'voando': 'flutuando', 'voar': 'flutuando',
            'medo': 'encolhido', 'assustado': 'encolhido', 'em_pe': 'parado', 'normal': 'parado', 'neutro': 'parado'}
ACOES = ['entra_pop', 'entra_cai', 'entra_esq', 'entra_dir', 'entra_sobe', 'entra_fade', 'sai_esq', 'sai_dir', 'sai_cima', 'sai_pop', 'sumir', 'pular', 'queda', 'flutuar', 'tremer', 'crescer', 'encolher', 'pulsar',
         'girar', 'balancar', 'atravessar', 'virar', 'estilhacar']
SIN_ACAO = {'aparece': 'entra_pop', 'entrar': 'entra_pop', 'surgir': 'entra_pop', 'cair': 'queda', 'cai': 'queda', 'explodir': 'estilhacar', 'explode': 'estilhacar', 'quebrar': 'estilhacar', 'quebra': 'estilhacar',
            'voar': 'flutuar', 'voa': 'flutuar', 'subir': 'flutuar', 'sobe': 'flutuar', 'tremendo': 'tremer', 'treme': 'tremer', 'crescendo': 'crescer', 'cresce': 'crescer', 'gigante': 'crescer', 'diminuir': 'encolher',
            'encolhe': 'encolher', 'rodar': 'girar', 'gira': 'girar', 'correr': 'atravessar', 'passar': 'atravessar', 'passa': 'atravessar', 'sair': 'sai_pop', 'some': 'sumir', 'desaparece': 'sumir', 'pula': 'pular', 'pulo': 'pular'}
GAGS = ['zoom_punch', 'zoom_lento', 'shake', 'flash', 'linhas_velocidade', 'anel_choque', 'explosao', 'aura', 'chuva', 'confete', 'brilhos', 'fumaca', 'raios', 'texto', 'selo', 'contador', 'medidor', 'barra', 'comentario', 'seta']
SIN_GAG = {'zoom': 'zoom_punch', 'impacto': 'zoom_punch', 'tremer_tela': 'shake', 'terremoto': 'shake', 'tela_treme': 'shake', 'clarao': 'flash', 'luz': 'flash', 'velocidade': 'linhas_velocidade', 'speed_lines': 'linhas_velocidade',
           'onda': 'anel_choque', 'choque': 'anel_choque', 'explodir': 'explosao', 'boom': 'explosao', 'energia': 'aura', 'poder': 'aura', 'fogo': 'aura', 'rain': 'chuva', 'festa': 'confete', 'estrelas': 'brilhos', 'brilho': 'brilhos',
           'fumaça': 'fumaca', 'sunburst': 'raios', 'titulo': 'texto', 'palavra': 'texto', 'grito': 'texto', 'carimbo': 'texto', 'etiqueta': 'selo', 'label': 'selo', 'numero': 'contador', 'contagem': 'contador', 'velocimetro': 'medidor',
           'gauge': 'medidor', 'progresso': 'barra', 'bateria_barra': 'barra', 'cta': 'comentario', 'comentar': 'comentario', 'seta_apontando': 'seta', 'apontar': 'seta'}
TRANSICOES = ['corte', 'flash', 'zoom']
ESTILOS_TEXTO = ['pop', 'carimbo', 'tremer', 'sobe']
CORES_TEXTO = ['branco', 'amarelo', 'vermelho', 'verde', 'azul', 'rosa', 'laranja', 'roxo', 'preto', 'ciano', 'dourado']
# duracao padrao (s) de cada gag/acao quando a IA nao informa "ate"/"dur"
DUR_GAG = {'zoom_punch': 0.4, 'zoom_lento': 2.0, 'shake': 0.6, 'flash': 0.3, 'linhas_velocidade': 1.5, 'anel_choque': 0.5, 'explosao': 0.9, 'aura': 2.0, 'chuva': 3.0, 'confete': 2.0, 'brilhos': 1.5, 'fumaca': 2.0,
           'raios': 3.0, 'texto': 1.4, 'selo': 2.5, 'contador': 2.2, 'medidor': 2.2, 'barra': 2.2, 'comentario': 3.0, 'seta': 2.0}
DUR_ACAO = {'entra_pop': 0.4, 'entra_cai': 0.7, 'entra_esq': 0.5, 'entra_dir': 0.5, 'entra_sobe': 0.5, 'entra_fade': 0.4, 'sai_esq': 0.5, 'sai_dir': 0.5, 'sai_cima': 0.5, 'sai_pop': 0.35, 'sumir': 0.4, 'pular': 0.55,
            'queda': 0.6, 'flutuar': 1.2, 'tremer': 0.9, 'crescer': 0.5, 'encolher': 0.5, 'pulsar': 0.9, 'girar': 0.8, 'balancar': 1.2, 'atravessar': 1.6, 'virar': 0.01, 'estilhacar': 0.01}
POSE_AUTO = {'flutuar': 'flutuando', 'queda': 'caindo', 'atravessar': 'correndo', 'pular': 'comemorando'}


def _sem_acento(s):
    return unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower().strip()


def slug(s):
    return re.sub(r'[^a-z0-9]+', '_', _sem_acento(s)).strip('_')


def escolher(valor, validos, sinonimos=None, padrao=None, onde='', lacunas=None):
    """valor -> item de 'validos' (exato, sinonimo, ou o mais parecido). Registra lacuna quando precisou trocar."""
    if valor is None or valor == '':
        return padrao
    v = slug(valor)
    for x in validos:
        if slug(x) == v:
            return x
    if sinonimos and v in sinonimos:
        r = sinonimos[v]
    elif sinonimos and len(v) >= 5 and any(k[:5] == v[:5] for k in sinonimos):
        r = sinonimos[next(k for k in sinonimos if k[:5] == v[:5])]
    elif len(v) >= 5 and any(slug(x)[:5] == v[:5] for x in validos):
        r = next(x for x in validos if slug(x)[:5] == v[:5])
    else:
        m = difflib.get_close_matches(v, [slug(x) for x in validos], n=1, cutoff=0.6)
        r = next((x for x in validos if slug(x) == m[0]), None) if m else None
    if r is None:
        r = padrao
    if lacunas is not None:
        lacunas.append({'onde': onde, 'pedido': str(valor), 'usado': r})
    return r


def personagem(valor, lacunas=None, onde=''):
    v = str(valor or '').strip()
    if v.upper() in PERSONAGENS:
        return v.upper()
    nome = NOMES_PERSONAGEM.get(_sem_acento(v))
    if nome:
        return nome
    if lacunas is not None:
        lacunas.append({'onde': onde, 'pedido': v, 'usado': 'A'})
    return 'A'


def catalogo_para_prompt():
    return {
        'focos_da_cena': FOCOS, 'locais_do_objeto': LOCAIS, 'elementos_visuais': ELEMENTOS,
        'personagens': 'A (menino cacheado de moletom laranja, extrovertido; MASCOTE), B (ruiva de oculos e jaqueta jeans, criativa), C (apresentador de blazer com microfone), D (morena de franja e moletom verde com caneca, descontraida)',
        'cenarios': CENARIOS + [] , 'horas': HORAS, 'cores_do_fundo_abstrato': CORES_FUNDO, 'slots': SLOTS,
        'slots_props': 'chao_esq|chao_centro|chao_dir (apoiado no chao), ar_esq|ar_centro|ar_dir (flutuando no alto), meio_* (altura do peito), topo_*; tambem esq|centro|dir = chao',
        'expressoes': EXPRESSOES, 'poses': POSES, 'acoes_de_personagem_e_prop': ACOES, 'gags_e_efeitos': GAGS, 'transicoes': TRANSICOES,
        'estilos_de_texto': ESTILOS_TEXTO, 'cores': CORES_TEXTO,
    }


# ---- elementos visuais (pecas parametrizadas; a direcao so usa quando o assunto pede)
ELEMENTOS = ['calendario', 'grade', 'relogio', 'nivel', 'termometro', 'placar', 'manchete', 'tela_celular', 'linha_do_tempo', 'lista', 'balao', 'titulo', 'cartao', 'enquete']
ELEMENTOS_GRANDES = {'tela_celular', 'manchete', 'cartao', 'enquete', 'lista'}      # pedem a cena inteira (foco "elemento")
SIN_ELEMENTO = {'dias': 'calendario', 'calend': 'calendario', 'icones': 'grade', 'pessoas': 'grade', 'multidao': 'grade', 'hora': 'relogio', 'tempo': 'relogio', 'cronometro': 'relogio',
                'agua': 'nivel', 'enchente': 'nivel', 'liquido': 'nivel', 'temperatura': 'termometro', 'calor': 'termometro', 'jornal': 'manchete', 'noticia': 'manchete', 'celular': 'tela_celular',
                'chat': 'tela_celular', 'conversa': 'tela_celular', 'mensagens': 'tela_celular', 'whatsapp': 'tela_celular', 'timeline': 'linha_do_tempo', 'historico': 'linha_do_tempo',
                'checklist': 'lista', 'tarefas': 'lista', 'passos': 'lista', 'fala': 'balao', 'pensamento': 'balao', 'grito': 'balao', 'abertura': 'titulo', 'hook': 'titulo', 'poll': 'enquete', 'votacao': 'enquete', 'frase': 'cartao'}
DUR_ELEMENTO = {'calendario': 4.0, 'grade': 3.0, 'relogio': 3.0, 'nivel': 4.0, 'termometro': 3.0, 'placar': 3.0, 'manchete': 2.5, 'tela_celular': 5.0, 'linha_do_tempo': 4.0, 'lista': 4.0, 'balao': 2.2, 'titulo': 3.0, 'cartao': 2.0, 'enquete': 4.0}
# parametros aceitos por elemento (o resto e descartado); listas com tempo proprio: mensagens, itens, opcoes
PARAMS_ELEMENTO = {
    'calendario': 'dias titulo marcar icone cor cor_cabecalho de ate chaves cols pos tam', 'grade': 'n icone cor titulo unidade de ate chaves cols pos tam mostrar_total', 'relogio': 'de ate voltas rotulo digital pos tam',
    'nivel': 'onde de ate chaves cor rotulo opacidade pos tam', 'termometro': 'de ate chaves rotulo pos tam', 'placar': 'esq dir pos tam', 'manchete': 'texto sub fonte pos tam', 'tela_celular': 'titulo mensagens pos tam',
    'linha_do_tempo': 'marcos cor icone mostrar_todos pos tam', 'lista': 'titulo itens marcar pos tam', 'balao': 'alvo texto tipo lado tam', 'titulo': 'texto destaque faixa pos tam', 'cartao': 'texto sub cor fundo rot pos tam',
    'enquete': 'pergunta opcoes pos tam'}
