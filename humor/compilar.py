"""compilar.py - converte a DIRECAO de uma cena (JSON da IA ou do diretor local) + tempos das palavras no PLANO que o runtime desenha.
Regras: valor fora do vocabulario vira o mais proximo (e vai para o relatorio de lacunas); tempos 'em'/'fim' aceitam palavra, segundos, 'inicio', 'meio', 'fim'."""
import difflib, re
from . import vocab as V
from . import props_lib

STOP = set('a o as os um uma uns umas de do da dos das em no na nos nas por para com sem que e ou mas se ao aos como mais muito voce voces seu sua seus suas isso essa esse esta este eles elas ele ela ja so tem ter ser foi vai vao the'.split())


def _num(x, d=None):
    try: return float(x)
    except (TypeError, ValueError): return d


def resolver(spec, palavras, dur, padrao=None, fim=False, apos=None):
    if spec is None or spec == '': return padrao
    if isinstance(spec, (int, float)) and not isinstance(spec, bool): return max(0.0, min(float(spec), dur))
    s = str(spec).strip()
    sl = V.slug(s)
    if sl in ('inicio', 'comeco', 'start'): return 0.2
    if sl == 'meio': return dur / 2
    if sl in ('fim', 'final', 'end'): return max(0.0, dur - 0.45)
    m = re.fullmatch(r'(\d+(?:[.,]\d+)?)\s*s', s.lower())
    if m: return max(0.0, min(float(m.group(1).replace(',', '.')), dur))
    m = re.fullmatch(r'#(\d+)', s)
    if m and palavras:
        i = min(max(int(m.group(1)), 1), len(palavras)) - 1; w = palavras[i]; return w['t1'] if fim else max(0.0, w['t0'] - 0.03)
    if not palavras: return padrao
    chave = V.slug(s.split()[0]) if s.split() else ''
    nomes = [V.slug(re.sub(r'[^\w]', '', w['p'])) for w in palavras]
    validos = [i for i, w in enumerate(palavras) if apos is None or w['t0'] >= apos - 0.05] or list(range(len(palavras)))   # 'fim' procura a palavra DEPOIS do inicio
    idx = next((i for i in validos if nomes[i] == chave), None)
    if idx is None: idx = next((i for i in validos if len(chave) >= 3 and (nomes[i].startswith(chave[:4]) or chave.startswith(nomes[i][:4]) and len(nomes[i]) >= 4)), None)
    if idx is None:
        m2 = difflib.get_close_matches(chave, [nomes[i] for i in validos], n=1, cutoff=0.6); idx = next((i for i in validos if nomes[i] == m2[0]), None) if m2 else None
    if idx is None: return padrao
    w = palavras[idx]; return min(dur, w['t1']) if fim else max(0.0, w['t0'] - 0.03)


def montar_legenda(palavras, destaques, max_pal=3, maiusculas=False, dur=None):
    dest = {V.slug(d) for d in (destaques or [])}
    grupos, atual = [], []
    for w in palavras:
        atual.append(w)
        if len(atual) >= max_pal or re.search(r'[.?!;:]$', w['p']) or (re.search(r',$', w['p']) and len(atual) >= 2):
            grupos.append(atual); atual = []
    if atual:
        if grupos and len(atual) == 1 and len(grupos[-1]) < max_pal + 1: grupos[-1] += atual
        else: grupos.append(atual)
    chunks = []
    for gi, gr in enumerate(grupos):
        ws = []
        for w in gr:
            txt = re.sub(r'[*]', '', w['p']); limpo = V.slug(re.sub(r'[^\w]', '', txt))
            ws.append({'p': txt.upper() if maiusculas else txt, 'd': limpo in dest, 'n': limpo})
        if not any(x['d'] for x in ws):
            cand = [(len(x['n']) + (6 if re.search(r'\d', x['n']) else 0), i) for i, x in enumerate(ws) if x['n'] not in STOP and len(x['n']) >= 5 or re.search(r'\d', x['n'])]
            if cand and len(ws) > 1: ws[max(cand)[1]]['d'] = True
        t0 = max(0.0, gr[0]['t0'] - 0.02); t1 = (grupos[gi + 1][0]['t0'] - 0.02) if gi + 1 < len(grupos) else gr[-1]['t1'] + 0.4
        if dur: t1 = min(t1, dur)
        chunks.append({'t0': round(t0, 3), 't1': round(max(t1, t0 + 0.2), 3), 'palavras': [{'p': x['p'], 'd': x['d']} for x in ws]})
    return chunks


def _extras(d, ignorar):
    return {k: v for k, v in d.items() if k not in ignorar and v is not None}


def compilar_cena(cena, palavras, dur, W, H, props_svg, fonte_uri='', canal=None, lacunas=None, idx=1):
    canal = canal or {}; L = lacunas if lacunas is not None else []; onde = 'cena %d' % idx
    plano = {'W': W, 'H': H, 'dur': round(float(dur), 3), 'fonte_uri': fonte_uri}
    plano['cenario'] = {'id': V.escolher(cena.get('cenario'), V.CENARIOS, V.SIN_CENARIO, 'rua', onde + ' cenario', L),
                        'hora': V.escolher(cena.get('hora'), V.HORAS, {'amanhecer': 'dia', 'manha': 'dia', 'meio_dia': 'dia', 'entardecer': 'tarde', 'por_do_sol': 'tarde', 'madrugada': 'noite'}, 'dia', onde + ' hora', L),
                        'cor': V.escolher(cena.get('cor'), V.CORES_FUNDO, None, 'azul', onde + ' cor', L)}
    chip = cena.get('chip')
    if isinstance(chip, str): chip = {'texto': chip}
    plano['chip'] = {'texto': str(chip['texto'])[:34], 'cor': chip.get('cor', 'vermelho')} if isinstance(chip, dict) and chip.get('texto') else None
    # ---------------- personagens
    plano['personagens'] = []
    usados = set()
    for i, p in enumerate((cena.get('personagens') or [])[:3]):
        quem = V.personagem(p.get('quem'), L, onde + ' personagem')
        slot = V.escolher(p.get('slot'), V.SLOTS, {'meio': 'centro', 'esquerda': 'esq', 'direita': 'dir', 'left': 'esq', 'right': 'dir'}, ['centro', 'esq', 'dir'][i], onde + ' slot', L)
        if slot in usados: slot = next((s for s in ('centro', 'esq', 'dir', 'ext_esq', 'ext_dir') if s not in usados), slot)
        usados.add(slot)
        pe = {'quem': quem, 'id': 'personagem%d' % (i + 1), 'slot': slot, 'tam': min(1.5, max(0.5, _num(p.get('tam'), 1.0))), 'espelhar': bool(p.get('espelhar')) or (slot in ('dir', 'ext_dir') and p.get('espelhar') is None),
              'pose': V.escolher(p.get('pose'), V.POSES, V.SIN_POSE, 'parado', onde + ' pose', L), 'expr': V.escolher(p.get('expr'), V.EXPRESSOES, V.SIN_EXPR, 'neutro', onde + ' expressao', L),
              'prop': p.get('prop', True), 'eventos': [], 'acoes': []}
        for ev in (p.get('eventos') or [])[:10]:
            t = resolver(ev.get('em'), palavras, dur, 0.3); e = {'t': round(t, 3)}
            if ev.get('pose'): e['pose'] = V.escolher(ev['pose'], V.POSES, V.SIN_POSE, 'parado', onde + ' pose', L)
            if ev.get('expr'): e['expr'] = V.escolher(ev['expr'], V.EXPRESSOES, V.SIN_EXPR, 'neutro', onde + ' expressao', L)
            if ev.get('olhar') and isinstance(ev['olhar'], list) and len(ev['olhar']) == 2: e['olhar'] = ev['olhar']
            if len(e) > 1: pe['eventos'].append(e)
        for a in (p.get('acoes') or [])[:8]:
            ac = _acao(a, palavras, dur, L, onde)
            if ac:
                if i == 0 and ac['tipo'].startswith('entra') and ac['t0'] > 0.3: ac['t0'] = 0.0   # o protagonista ja esta em cena quando o corte chega
                pe['acoes'].append(ac)
        plano['personagens'].append(pe)
    # ---------------- props
    plano['props'] = []
    for p in (cena.get('props') or [])[:8]:
        ref = V.slug(p.get('ref') or p.get('nome') or '')
        svg = props_svg.get(ref)
        if svg and not _relevante(ref, p, canal):
            L.append({'onde': onde + ' prop', 'pedido': ref, 'usado': 'omitido (sem relacao com a fala do video)'}); continue
        if not svg: L.append({'onde': onde + ' prop', 'pedido': ref, 'usado': 'omitido (sem desenho)'}); continue
        pr = {'id': ref, 'svg': svg, 'slot': V.escolher(p.get('slot'), V.SLOTS_PROP, {'esquerda': 'chao_esq', 'direita': 'chao_dir', 'centro_chao': 'chao_centro'}, 'chao_dir', onde + ' slot_prop', L),
              'tam': min(0.6 if p.get('gigante') else 0.34, max(0.06, _num(p.get('tam'), 0.2))), 'gigante': bool(p.get('gigante')),
              'z': 'fundo' if (p.get('gigante') or str(p.get('z', '')).startswith('fund')) else 'frente', 'espelhar': bool(p.get('espelhar')), 'acoes': []}
        if isinstance(p.get('pos'), list) and len(p['pos']) == 2: pr['pos'] = [float(p['pos'][0]), float(p['pos'][1])]
        m = _num(p.get('maior_dimensao_m')) or _num(p.get('altura_m')) or _num(p.get('tamanho_m')) or (props_lib.indice().get(ref) or {}).get('m')
        if m: pr['m'] = round(min(15.0, max(0.02, float(m))), 3)
        pr['local'] = V.escolher(p.get('local'), V.LOCAIS, {'solo': 'chao', 'piso': 'chao', 'teto': 'ar', 'alto': 'ar', 'voando': 'ar', 'mural': 'parede', 'fixo_na_parede': 'parede'}, None)
        if not pr['local'] and str(pr['slot']).startswith('ar_'): pr['local'] = 'ar'
        mov = {a_.get('tipo') for a_ in (p.get('acoes') or []) if isinstance(a_, dict)}
        if pr['local'] == 'parede' and (pr.get('m') or 0) > 0.9:      # objeto de parede e pequeno; maquina/movel grande fica no chao
            L.append({'onde': onde + ' prop', 'pedido': f"{ref} local=parede ({pr['m']} m)", 'usado': 'chao (objeto grande nao fica pendurado na parede)'}); pr['local'] = 'chao'; p = dict(p); p.pop('y_m', None)
        elif pr['local'] == 'ar' and (pr.get('m') or 0) > 0.8 and not (mov & {'flutuar', 'queda', 'atravessar', 'pular', 'entra_cai', 'girar'}):
            L.append({'onde': onde + ' prop', 'pedido': f"{ref} local=ar ({pr['m']} m)", 'usado': 'chao (objeto grande nao flutua sem motivo)'}); pr['local'] = 'chao'
        if _num(p.get('y_m')) is not None: pr['y_m'] = _num(p.get('y_m'))
        pr['destaque'] = bool(p.get('destaque'))
        if pr['local'] == 'parede': pr['z'] = 'fundo'
        if p.get('junto_de'):
            pr['junto_de'] = V.slug(p['junto_de']); pr['lado'] = V.escolher(p.get('lado'), ['cima', 'esq', 'dir', 'baixo'], {'topo': 'cima', 'acima': 'cima', 'esquerda': 'esq', 'direita': 'dir'}, 'cima', onde + ' lado', L)
            if not p.get('tam'): pr['tam'] = 0.12
        for a in (p.get('acoes') or [])[:6]:
            ac = _acao(a, palavras, dur, L, onde)
            if ac: pr['acoes'].append(ac)
        if not any(a['tipo'].startswith('entra') for a in pr['acoes']): pr['acoes'].insert(0, {'tipo': 'entra_pop', 't0': 0.15, 'dur': 0.4})
        plano['props'].append(pr)
    # ---------------- foco da cena e limite de lotacao (menos e mais)
    tem_grande = any(V.escolher(g.get('tipo'), V.ELEMENTOS, V.SIN_ELEMENTO, None) in V.ELEMENTOS_GRANDES for g in (cena.get('elementos') or []) if isinstance(g, dict))
    foco = V.escolher(cena.get('foco'), V.FOCOS, {'objetos': 'objeto', 'cenario': 'ambiente', 'conversa': 'dialogo', 'grupo_de_pessoas': 'grupo', 'pessoa': 'personagem', 'mascote': 'personagem'}, None, onde + ' foco', L)
    if tem_grande or (foco == 'elemento'): foco = 'elemento'      # elemento grande (celular, jornal, lista...) pede a cena inteira
    if not foco: foco = 'ambiente' if not plano['personagens'] else ('dialogo' if len(plano['personagens']) == 2 and not plano['props'] else 'personagem')
    max_c, max_p = V.LIMITES_FOCO[foco]
    plano['personagens'] = plano['personagens'][:max_c]
    if len(plano['props']) > max_p:
        toks = {V.slug(re.sub(r'[^\w]', '', w['p'])) for w in (palavras or [])}
        def _score(pr):
            d = props_lib.indice().get(pr['id'], {}); nomes = {pr['id']} | set(pr['id'].split('_')) | {V.slug(x) for x in d.get('tags', []) + d.get('alias', [])}
            s = (3 if any(a['tipo'] not in ('entra_pop', 'entra_cai', 'entra_esq', 'entra_dir', 'entra_sobe', 'entra_fade') for a in pr['acoes']) else 0) + (3 if pr.get('destaque') else 0)
            return s + (2 if {n[:5] for n in nomes if len(n) >= 4} & {t[:5] for t in toks if len(t) >= 4} else 0)
        ordem = sorted(range(len(plano['props'])), key=lambda i: (-_score(plano['props'][i]), i))[:max_p]
        mantidos = [plano['props'][i] for i in sorted(ordem)]
        for pr in plano['props']:
            if pr not in mantidos: L.append({'onde': onde + ' prop', 'pedido': pr['id'], 'usado': f'omitido (cena com foco "{foco}" aceita {max_p} objetos)'})
        plano['props'] = mantidos
    ids_ok = {p['id'] for p in plano['props']} | {p['id'] for p in plano['personagens']} | {'personagem', 'personagem1'}
    plano['props'] = [p for p in plano['props'] if not p.get('junto_de') or p['junto_de'] in ids_ok]
    if foco == 'elemento':
        for i, pe in enumerate(plano['personagens']):
            pe['tam'] = round(pe['tam'] * 0.68, 2); pe['slot'] = 'esq' if i == 0 else 'dir'; pe['espelhar'] = i != 0
    if foco in ('objeto', 'ambiente'):   # o objeto/lugar e a estrela: personagens menores (a escala dos objetos nao muda)
        for pe in plano['personagens']: pe['tam'] = round(pe['tam'] * 0.8, 2)
    plano['foco'] = foco
    # ---------------- gags
    gags = []
    foco_el = False
    for g in _elementos_da_cena(cena, palavras, dur, L, onde):
        gags.append(g)
    for g in (cena.get('gags') or [])[:14]:
        tipo = V.escolher(g.get('tipo'), V.GAGS, V.SIN_GAG, None, onde + ' gag', L)
        if not tipo: continue
        t0 = resolver(g.get('em'), palavras, dur, 0.25); t1 = _fim_min(g.get('fim'), palavras, dur, t0, 0.5)
        if t1 is None: t1 = t0 + (_num(g.get('dur')) or V.DUR_GAG.get(tipo, 1.0))
        t1 = min(max(t1, t0 + 0.2), dur + 0.5)
        e = _extras(g, {'tipo', 'em', 'fim', 'dur'}); e.update({'tipo': tipo, 't0': round(t0, 3), 't1': round(t1, 3)})
        if tipo in ('texto', 'selo', 'comentario') and not str(e.get('texto', '')).strip(): continue
        if tipo == 'comentario' and canal.get('_palavras_video'):   # a palavra do 'comenta' tem que sair do proprio video
            if not all(V.slug(w) in canal['_palavras_video'] for w in str(e['texto']).split()):
                L.append({'onde': onde + ' comentario', 'pedido': str(e['texto']), 'usado': canal.get('_cta', 'EU')}); e['texto'] = canal.get('_cta', 'EU')
        if tipo == 'texto':
            e['estilo'] = V.escolher(e.get('estilo'), V.ESTILOS_TEXTO, None, 'pop', onde + ' estilo_texto', L)
            e['texto'] = str(e['texto'])[:40]
        if tipo in ('medidor', 'barra'):
            for k in ('de', 'ate'):
                v = _num(e.get(k), 0.0 if k == 'de' else 1.0); e[k] = v / 100.0 if v > 1.0 else v
        if tipo == 'contador': e['de'] = _num(e.get('de'), 0.0); e['ate'] = _num(e.get('ate'), 100.0)
        for k in ('cor', 'cor2'):
            if k in e and isinstance(e[k], str) and not e[k].startswith('#'): e[k] = V.escolher(e[k], V.CORES_TEXTO, {'amarela': 'amarelo', 'vermelha': 'vermelho', 'azul_claro': 'ciano', 'dourada': 'dourado', 'laranjado': 'laranja'}, 'branco', onde + ' cor', L)
        if isinstance(e.get('alvo'), str): e['alvo'] = V.slug(e['alvo']) if V.slug(e['alvo']) not in ('personagem', 'personagem1', 'personagem2', 'personagem3', 'tela') else V.slug(e['alvo'])
        gags.append(e)
    if foco == 'elemento':
        for g in gags:
            if g['tipo'] in V.ELEMENTOS and g['tipo'] not in ('titulo', 'balao', 'nivel') and not g.get('pos'):
                g['grande'] = True
                if plano['personagens']: g['pos'] = [0.6 if plano['personagens'][0]['slot'] == 'esq' else 0.4, 0.38]; g['pos_auto'] = True    # afasta o elemento do personagem
    # ---------------- alvos dos efeitos (nome aproximado -> objeto real) e explosao que destroi o objeto
    ids_prop = [p['id'] for p in plano['props']]; ids_char = [p['id'] for p in plano['personagens']]
    for g in gags:
        if g['tipo'] not in ALVO_TIPOS: continue
        g['alvo'] = _alvo(g, ids_prop, ids_char, plano, palavras)
    for g in list(gags):
        if g['tipo'] == 'explosao' and g.get('alvo') in ids_prop:
            pr = next(p for p in plano['props'] if p['id'] == g['alvo'])
            if not any(a['tipo'] in ('estilhacar', 'sumir', 'sai_pop', 'sai_esq', 'sai_dir', 'sai_cima') and a['t0'] >= g['t0'] - 0.15 for a in pr['acoes']):
                pr['acoes'].append({'tipo': 'estilhacar', 't0': g['t0'], 'dur': 0.01})
    # ---------------- efeitos automaticos amarrados as acoes
    def tem(tipo, t, tol=0.25): return any(g['tipo'] == tipo and abs(g['t0'] - t) <= tol for g in gags)
    for ent in plano['personagens'] + plano['props']:
        eid = ent.get('id')
        for a in ent['acoes']:
            if a['tipo'] == 'estilhacar':
                if not tem('explosao', a['t0']): gags.append({'tipo': 'explosao', 't0': a['t0'], 't1': round(a['t0'] + 0.9, 3), 'alvo': eid, 'raio': 220})
                if not tem('shake', a['t0']): gags.append({'tipo': 'shake', 't0': a['t0'], 't1': round(a['t0'] + 0.45, 3), 'amp': 14})
            if a['tipo'] == 'queda':
                tl = a['t0'] + a.get('dur', 0.6)
                if not tem('anel_choque', tl, 0.3): gags.append({'tipo': 'anel_choque', 't0': round(tl, 3), 't1': round(tl + 0.5, 3), 'alvo': eid})
                if not tem('shake', tl, 0.3): gags.append({'tipo': 'shake', 't0': round(tl, 3), 't1': round(tl + 0.35, 3), 'amp': 12})
    for pe in plano['personagens']:   # pose automatica para acoes de movimento
        for a in pe['acoes']:
            pose = V.POSE_AUTO.get(a['tipo'])
            if pose and not any(abs(ev['t'] - a['t0']) < 0.2 and 'pose' in ev for ev in pe['eventos']): pe['eventos'].append({'t': a['t0'], 'pose': pose})
        pe['eventos'].sort(key=lambda e: e['t'])
    # faixa superior: um elemento por vez (o anterior termina um pouco antes do proximo comecar), para nada ficar por cima de nada
    topo = sorted([g for g in gags if (g['tipo'] in TOPO or g['tipo'] in V.ELEMENTOS_GRANDES) and (not g.get('pos') or g.get('pos_auto'))], key=lambda g: g['t0'])
    for a_, b_ in zip(topo, topo[1:]):
        limite = b_['t0'] - 0.1
        if a_['t1'] > limite: a_['t1'] = round(max(a_['t0'] + 0.8, limite), 3)
        cauda = 4.0 if a_['tipo'] in ('calendario', 'grade', 'relogio', 'termometro', 'placar', 'linha_do_tempo', 'contador', 'medidor', 'barra', 'lista', 'enquete', 'tela_celular') else 0.6
        if a_['t1'] + cauda > limite: a_['fica'] = round(max(0.0, limite - a_['t1']), 3)     # o anterior some antes de o proximo aparecer
    gags.sort(key=lambda g: g['t0']); plano['gags'] = gags
    plano['transicao'] = V.escolher(cena.get('transicao'), V.TRANSICOES, {'cortar': 'corte', 'zoom_in': 'zoom', 'clarao': 'flash'}, 'corte', onde + ' transicao', L)
    plano['legenda'] = montar_legenda(palavras, cena.get('destaques'), int(canal.get('humor_legenda_palavras', 3)), bool(canal.get('humor_legenda_maiusculas', False)), dur)
    ult = -9
    plano['batidas'] = []
    for ch in plano['legenda']:
        if any(w['d'] for w in ch['palavras']) and ch['t0'] - ult >= 0.7:
            plano['batidas'].append(round(ch['t0'] + 0.05, 3)); ult = ch['t0']
    from . import ritmo
    if canal.get('humor_ritmo', True):          # ritmo automatico: camera por janelas + zoom nas palavras destacadas
        plano['camera'] = ritmo.camera_auto(plano, palavras, dur)
        plano['gags'] = plano['gags'] + ritmo.punches(plano, dur)
    if canal.get('humor_som', True):            # som visualizado: onomatopeia + tremor + ondas de choque
        plano['gags'] = plano['gags'] + ritmo.som_visual(plano, palavras, dur)
    plano['gags'].sort(key=lambda g: g['t0'])
    return plano


def _relevante(ref, p, canal):
    """objeto da biblioteca so entra se o assunto dele aparece no video (evita 'botao' num video que nao fala de botao)."""
    pv = canal.get('_palavras_video')
    if not pv or p.get('novo') or p.get('junto_de'): return True
    from . import props_lib
    d = props_lib.indice().get(ref)
    if not d: return True
    toks = {ref} | {V.slug(x) for x in d.get('tags', []) + d.get('alias', [])} | set(ref.split('_'))
    return bool({t[:5] for t in toks if len(t) >= 4} & {w[:5] for w in pv if len(w) >= 4})


TOPO = ('calendario', 'grade', 'relogio', 'termometro', 'placar', 'linha_do_tempo', 'titulo', 'contador', 'medidor', 'barra')
ALVO_TIPOS = ('explosao', 'anel_choque', 'fumaca', 'brilhos', 'seta', 'aura', 'balao')


def _fim_min(spec, palavras, dur, t0, minimo):
    """palavra de 'fim' que da uma janela de pelo menos 'minimo' s (se a palavra se repete, usa a ocorrencia seguinte)."""
    apos, t = t0, None
    for _ in range(5):
        t = resolver(spec, palavras, dur, None, fim=True, apos=apos)
        if t is None or t - t0 >= minimo: return t
        apos = t + 0.05
    return t


def _alvo(g, ids_prop, ids_char, plano, palavras):
    a = V.slug(g.get('alvo') or '')
    todos = ids_prop + ids_char
    if a in todos: return a
    if a in ('personagem', 'tela'): return 'personagem1' if (a == 'personagem' and ids_char) else a
    if a:
        m = [i for i in todos if a in i or i in a]
        if m: return m[0]
        m = difflib.get_close_matches(a, todos, n=1, cutoff=0.5)
        if m: return m[0]
    if g['tipo'] in ('aura',): return ids_char[0] if ids_char else None
    for p in plano['props']:    # objeto que ja vai quebrar nesse instante
        if any(x['tipo'] == 'estilhacar' and abs(x['t0'] - g['t0']) <= 0.6 for x in p['acoes']): return p['id']
    for w in (palavras or []):  # objeto citado na fala perto do efeito
        if abs(w['t0'] - g['t0']) <= 1.2:
            n = V.slug(re.sub(r'[^\w]', '', w['p']))
            hit = next((i for i in ids_prop if len(n) >= 4 and (n[:4] in i)), None)
            if hit: return hit
    if ids_prop: return ids_prop[0]
    return ids_char[0] if ids_char else None


def _acao(a, palavras, dur, L, onde):
    tipo = V.escolher(a.get('tipo'), V.ACOES, V.SIN_ACAO, None, onde + ' acao', L)
    if not tipo: return None
    t0 = resolver(a.get('em'), palavras, dur, 0.15)
    e = _extras(a, {'tipo', 'em'}); e['tipo'] = tipo; e['t0'] = round(t0, 3); e['dur'] = _num(a.get('dur')) or V.DUR_ACAO.get(tipo, 0.5)
    if tipo == 'atravessar': e['dir'] = 'esq' if str(a.get('dir', '')).startswith('e') else 'dir'
    return e


EVID = {'sala_aula': 'escola aula professor professora prova aluno alunos colegio faculdade',
        'quarto': 'dormir quarto cama travesseiro acordar',
        'cozinha': 'cozinha geladeira fogao panela receita',
        'escritorio': 'escritorio reuniao chefe empresa expediente',
        'espaco': 'espaco planeta orbita astronauta galaxia universo',
        'parque': 'parque praca jardim quintal piquenique',
        'rua': 'rua transito calcada onibus semaforo avenida'}
TEMA_PAREDE = 'casa reforma obra apartamento visita campainha porta sala moveis tinta parede vizinho condominio mudanca morar'
CORES_PAREDE = ['amarelo', 'azul', 'verde', 'rosa', 'roxo', 'laranja']
HUD = ('contador', 'medidor', 'barra')


def _hits(texto, palavras):
    toks = [V.slug(w) for w in re.findall(r'\w+', texto)]
    return sum(1 for t in toks if any(t == p or (len(p) >= 5 and t.startswith(p[:5])) for p in palavras.split()))


def estabilizar_cenarios(direcoes, roteiro, lacunas=None, conceito=None):
    """Mantem UM cenario coerente com o assunto: so troca de lugar quando a fala cita o lugar (ou para cenas de numeros/HUD).
    Retorna copias das direcoes com cenario/hora/cor ajustados."""
    textos = [c['narracao'] for c in roteiro['cenas']]
    todo = ' '.join(textos) + ' ' + str(roteiro.get('titulo', ''))
    pedidos = [V.escolher(d.get('cenario'), V.CENARIOS, V.SIN_CENARIO, None) for d in direcoes]
    pontos = {c: 0 for c in V.CENARIOS}
    pontos['parede'] += 2 * _hits(todo, TEMA_PAREDE)
    for c, kw in EVID.items(): pontos[c] += 2 * _hits(todo, kw)
    for p in pedidos:
        if p and p != 'abstrato': pontos[p] += 1
    base = max(['parede', 'rua', 'parque', 'sala_aula', 'quarto', 'cozinha', 'escritorio', 'espaco'], key=lambda c: (pontos[c], -V.CENARIOS.index(c)))
    cb = V.escolher((conceito or {}).get('cenario_base'), V.CENARIOS, V.SIN_CENARIO, None)
    if cb and cb != 'abstrato': base = cb                      # o conceito visual do video manda no cenario base
    cor = V.escolher((conceito or {}).get('cor'), V.CORES_FUNDO, None, None) or CORES_PAREDE[sum(map(ord, str(roteiro.get('titulo', '')))) % len(CORES_PAREDE)]
    out, hora_ant = [], 'dia'
    for i, (d, t) in enumerate(zip(direcoes, textos)):
        n = dict(d); ped = pedidos[i]
        ev = max(EVID, key=lambda c: _hits(t, EVID[c])); ev = ev if _hits(t, EVID[ev]) else None
        hud = any(str(g.get('tipo', '')).startswith(HUD) or V.slug(g.get('tipo', '')) in ('numero', 'contagem', 'velocimetro', 'progresso') for g in (d.get('gags') or []))
        final = ev or ('abstrato' if (ped == 'abstrato' and hud) else base)
        if lacunas is not None and ped and ped != final:
            lacunas.append({'onde': f'cena {i + 1} cenario', 'pedido': ped, 'usado': final + ' (sem lugar citado na fala: mantido o cenario do video)'})
        n['cenario'] = final
        n['cor'] = cor if final == 'parede' else n.get('cor')
        h = 'noite' if _hits(t, 'noite madrugada lua escuro') else ('tarde' if _hits(t, 'tarde entardecer') else hora_ant)
        n['hora'] = hora_ant = h
        out.append(n)
    return out


GENERICOS = ('', 'novo', 'nova', 'new', 'objeto', 'prop', 'item', 'desenho')
IGNORAR_NA_REF = set('vista frente frontal lateral de da do das dos com e em para uma um na no a o cada sem muito simples pequena pequeno grande'.split())
CHAVES_DESC = ('novo', 'descricao', 'description', 'desenho', 'desc')


def _ref_de_descricao(desc):
    toks = [t for t in V.slug(desc).split('_') if len(t) >= 3 and t not in IGNORAR_NA_REF]
    return '_'.join(toks[:3]) or 'objeto'


def normalizar_props(direcoes, lacunas=None, conceito=None):
    """Aceita variacoes do formato da IA: objeto novo escrito como {"ref": "novo", "descricao": "..."} vira um nome proprio (a partir da descricao),
    e junto_de apontando para "novo" passa a apontar para esse nome. Descricoes iguais dao o mesmo nome (o desenho e reaproveitado)."""
    biblia = {}
    for o in ((conceito or {}).get('objetos') or []):      # objetos definidos UMA vez no conceito visual (mesmo desenho em todas as cenas)
        if isinstance(o, dict) and (o.get('ref') or o.get('nome')): biblia[V.slug(o.get('ref') or o.get('nome'))] = o
    out = []
    for i, d in enumerate(direcoes):
        n = dict(d); novos = []; troca = {}; primeiro_generico = None
        for p in (d.get('props') or []):
            q = dict(p)
            desc = next((str(p[c]).strip() for c in CHAVES_DESC if p.get(c) and str(p[c]).strip()), None)
            ref = V.slug(p.get('ref') or p.get('nome') or '')
            if ref in GENERICOS or ref.startswith('novo_'):
                if not desc:
                    if lacunas is not None: lacunas.append({'onde': f'cena {i + 1} prop', 'pedido': ref or '(sem nome)', 'usado': 'omitido (objeto novo sem descricao)'})
                    continue
                antigo = ref; ref = _ref_de_descricao(desc); troca.setdefault(antigo, ref)
                if primeiro_generico is None: primeiro_generico = ref
            q['ref'] = ref
            if ref in biblia:                                  # a definicao do conceito manda (descricao, tamanho real, local)
                bo = biblia[ref]; bd = next((str(bo[c]).strip() for c in CHAVES_DESC + ('descricao_visual',) if bo.get(c) and str(bo[c]).strip()), None)
                if bd: q['novo'] = bd
                for kk_ in ('maior_dimensao_m', 'local', 'y_m'):
                    if q.get(kk_) is None and bo.get(kk_) is not None: q[kk_] = bo[kk_]
            elif desc: q['novo'] = desc
            novos.append(q)
        for q in novos:
            j = V.slug(q.get('junto_de') or '')
            if j:
                alvo = troca.get(j) or (primeiro_generico if j in GENERICOS else None) or j
                if alvo == q['ref']: q.pop('junto_de', None); q.pop('lado', None)     # objeto colado em si mesmo
                else: q['junto_de'] = alvo
        n['props'] = novos; out.append(n)
    return out


def _elementos_da_cena(cena, palavras, dur, L, onde):
    """elementos visuais pedidos pela direcao -> itens do plano (mesmo formato dos efeitos), com tempos resolvidos."""
    out = []
    for e in (cena.get('elementos') or [])[:4]:
        if not isinstance(e, dict): continue
        tipo = V.escolher(e.get('tipo'), V.ELEMENTOS, V.SIN_ELEMENTO, None, onde + ' elemento', L)
        if not tipo: continue
        ok = set(V.PARAMS_ELEMENTO[tipo].split())
        p = {k: v for k, v in e.items() if k in ok and v is not None}
        t0 = resolver(e.get('em'), palavras, dur, 0.3); t1 = _fim_min(e.get('fim'), palavras, dur, t0, 1.5)
        if str(e.get('fica', '')).lower() in ('cena', 'sempre', 'ate_o_fim') or e.get('fica') is True: t1 = dur
        if t1 is None: t1 = t0 + (_num(e.get('dur')) or V.DUR_ELEMENTO.get(tipo, 3.0))
        t1 = min(max(t1, t0 + 0.5), dur + 0.3)
        p.update({'tipo': tipo, 't0': round(t0, 3), 't1': round(t1, 3), 'auto': None})
        p.pop('auto')
        for k in ('texto', 'sub', 'titulo', 'pergunta', 'rotulo', 'destaque', 'faixa', 'fonte'):
            if k in p: p[k] = str(p[k])[:60]
        if tipo == 'calendario' and 'dias' in p: p['dias'] = int(min(120, max(1, _num(p['dias'], 30))))
        if tipo == 'grade' and 'n' in p: p['n'] = int(min(150, max(1, _num(p['n'], 24))))
        if tipo in ('nivel', 'termometro'):
            for k in ('de', 'ate'):
                v = _num(p.get(k)); 
                if v is not None: p[k] = v / 100.0 if v > 1.0 else v
        if tipo == 'cartao' and not p.get('texto'): continue
        if tipo in ('manchete', 'balao', 'titulo') and not p.get('texto'): continue
        if tipo == 'balao': p['alvo'] = V.slug(p.get('alvo') or 'personagem1') or 'personagem1'
        for lista, rot in (('mensagens', 'texto'), ('itens', 'texto'), ('opcoes', 'texto')):
            if isinstance(p.get(lista), list):
                itens, prev = [], t0
                for i, it in enumerate(p[lista][:8]):
                    d = dict(it) if isinstance(it, dict) else {rot: str(it)}
                    if d.get('em') is not None:
                        d['t0'] = round(max(resolver(d.pop('em'), palavras, dur, prev + 0.4, apos=prev + 0.05), prev + 0.2), 3); prev = d['t0']
                    else: d.pop('em', None)
                    if rot in d: d[rot] = str(d[rot])[:50]
                    itens.append(d)
                p[lista] = itens
        if isinstance(p.get('chaves'), list):   # valor do elemento amarrado a palavras: [{em:'trinta', v:30}, ...]
            ch, prev = [], t0
            for i, it in enumerate(p['chaves'][:10]):     # chaves em ordem: cada palavra e procurada DEPOIS da anterior
                if not isinstance(it, dict) or _num(it.get('v')) is None: continue
                v = _num(it['v']); v = v / 100.0 if (tipo in ('nivel', 'termometro') and v > 1.0) else v
                tk = resolver(it.get('em'), palavras, dur, prev + 0.5, apos=prev + 0.05)
                tk = max(tk, prev + 0.2); ch.append({'t0': round(tk, 3), 'v': v}); prev = tk
            p['chaves'] = ch
        if tipo == 'linha_do_tempo' and isinstance(p.get('marcos'), list): p['marcos'] = [m if isinstance(m, str) else dict(m) for m in p['marcos'][:8]]
        out.append(p)
    return out
