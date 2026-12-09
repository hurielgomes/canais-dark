"""ritmo.py - ritmo automatico (decidido pelo codigo, sem depender da IA):
 - camera por janelas de ~2,5 s (empurra, aproxima do assunto, abre, panoramica): cena longa vira 2-3 enquadramentos;
 - zoom curto nas palavras destacadas da legenda;
 - som visualizado: palavras de som (batida, estrondo, vento...) ganham onomatopeia com tremor e ondas de choque."""
import re
from . import vocab as V

NUMEROS = {'dois': 2, 'duas': 2, 'tres': 3, 'quatro': 4, 'cinco': 5}
# (radicais, palavras exatas, texto, estilo, cor, tipo)
SONS = [
    ('batid bater bateu batend pancad soco porrad martel', 'toc', 'TOC!', 'tremer', 'amarelo', 'impacto'),
    ('estrond trov', '', 'BUM!', 'tremer', 'vermelho', 'impacto'),
    ('explo', 'boom', 'BOOM!', 'tremer', 'vermelho', 'impacto'),
    ('quebr estilha', '', 'CRASH!', 'tremer', 'vermelho', 'impacto'),
    ('barulh ruid', '', 'TUM!', 'tremer', 'amarelo', 'impacto'),
    ('grit berr', '', 'AAAH!', 'pop', 'amarelo', 'voz'),
    ('vento ventan rajad sopr', '', 'UUUSH!', 'pop', 'ciano', 'vento'),
    ('campainh', '', 'DIM-DOM!', 'pop', 'amarelo', 'toque'),
    ('vibr', '', 'BZZZ!', 'tremer', 'ciano', 'vibra'),
    ('passos pisad', '', 'TUM TUM!', 'pop', 'amarelo', 'passo'),
    ('rang', '', 'CRRRK!', 'tremer', 'laranja', 'rangido'),
    ('ronc', '', 'ZZZ...', 'pop', 'ciano', 'suave'),
    ('latid', '', 'AU AU!', 'pop', 'amarelo', 'voz'),
    ('miau', '', 'MIAU!', 'pop', 'rosa', 'voz'),
    ('risad gargalh', '', 'HAHAHA!', 'pop', 'amarelo', 'voz'),
    ('sirene', '', 'UIO UIO!', 'tremer', 'vermelho', 'alarme'),
]
POS_SOM = [[0.32, 0.2], [0.68, 0.2], [0.5, 0.25], [0.3, 0.27], [0.7, 0.27]]


def _tk(p):
    return V.slug(re.sub(r'[^\w]', '', p))


def _som(tk):
    for rad, exatas, texto, estilo, cor, tipo in SONS:
        if tk in exatas.split() or any(len(r) >= 4 and tk.startswith(r) for r in rad.split()):
            return texto, estilo, cor, tipo
    return None


def _alvo_padrao(plano):
    if plano['personagens']: return plano['personagens'][0]['id']
    hero = next((p for p in plano['props'] if p.get('destaque')), None) or (plano['props'][0] if plano['props'] else None)
    return hero['id'] if hero else 'tela'


def som_visual(plano, palavras, dur):
    gags, ult, n = [], -9.0, 0
    textos = [g['t0'] for g in plano['gags'] if g['tipo'] == 'texto']
    if len(plano['gags']) >= 7: return []
    alvo = _alvo_padrao(plano)
    for i, w in enumerate(palavras or []):
        s = _som(_tk(w['p']))
        if not s or n >= 3: continue
        texto, estilo, cor, tipo = s
        t0 = max(0.1, w['t0'] - 0.03)
        if t0 - ult < 0.9 or any(abs(t0 - x) < 0.8 for x in textos): continue
        reps = 1
        if texto == 'TOC!' and i > 0:
            pw = _tk(palavras[i - 1]['p']); num = NUMEROS.get(pw) or (int(pw) if pw.isdigit() else 0)
            if 2 <= num <= 5: reps = num
        for h in range(reps):
            th = t0 + h * 0.5
            if th > dur - 0.2: break
            gags.append({'tipo': 'texto', 't0': round(th, 3), 't1': round(min(dur + 0.3, th + (0.7 if reps > 1 else 1.1)), 3), 'texto': texto, 'estilo': estilo, 'cor': cor,
                         'pos': POS_SOM[(h + n) % len(POS_SOM)], 'tam': 0.17 if estilo == 'tremer' else 0.15, 'auto': 'som'})
            if tipo in ('impacto', 'toque', 'alarme', 'rangido', 'vibra'):
                gags.append({'tipo': 'anel_choque', 't0': round(th, 3), 't1': round(th + 0.5, 3), 'alvo': alvo, 'auto': 'som'})
            if tipo == 'impacto':
                gags.append({'tipo': 'shake', 't0': round(th, 3), 't1': round(th + 0.28, 3), 'amp': 10 if reps > 1 else 13, 'auto': 'som'})
        if tipo == 'vento':
            gags.append({'tipo': 'linhas_velocidade', 't0': round(t0, 3), 't1': round(min(dur, t0 + 1.6), 3), 'dir': 'dir', 'auto': 'som'})
        ult = t0 + (reps - 1) * 0.5; n += 1
    return gags


def _alvo_janela(plano, palavras, t0, t1, k):
    toks = [_tk(w['p']) for w in (palavras or []) if t0 - 0.1 <= w['t0'] <= t1]
    for p in plano['props']:
        nomes = [x for x in p['id'].split('_') if len(x) >= 4]
        if any(t.startswith(nm[:5]) or nm.startswith(t[:5]) for t in toks if len(t) >= 4 for nm in nomes): return p['id']
    chars = plano['personagens']
    if chars: return chars[(k // 2) % len(chars)]['id']
    hero = next((p for p in plano['props'] if p.get('destaque')), None) or (plano['props'][0] if plano['props'] else None)
    return hero['id'] if hero else None


def camera_auto(plano, palavras, dur):
    """janelas de ~2,5 s: empurra -> aproxima do assunto -> abre -> panoramica -> aproxima..."""
    if dur < 2.2: return []
    modos = ['push', 'closeup', 'wide', 'pan', 'closeup']
    cam, t, k = [], 0.0, 0
    while t < dur - 0.2:
        resto = dur - t
        L = 2.5 + (0.4 if k % 2 else 0.0)
        if resto < L + 1.3: L = resto
        t1 = t + L; modo = modos[k % len(modos)]
        alvo = _alvo_janela(plano, palavras, t, t1, k)
        if modo == 'closeup' and not alvo: modo = 'push'
        if modo == 'push': seg = {'z0': 1.0, 'z1': 1.10, 'fx': 0.5, 'fy': 0.52}
        elif modo == 'closeup':
            seg = {'z0': 1.10, 'z1': 1.34, 'alvo': alvo}
            chars = [p['id'] for p in plano['personagens']]
            if chars and alvo not in chars: seg['inclui'] = [chars[0]]      # aproxima do objeto sem perder o personagem de vista
        elif modo == 'wide': seg = {'z0': 1.22, 'z1': 1.0, 'fx': 0.5, 'fy': 0.5}
        else: seg = {'z0': 1.14, 'z1': 1.14, 'fx': 0.40, 'fy': 0.52, 'fx1': 0.60, 'fy1': 0.52}
        seg.update({'t0': round(t, 3), 't1': round(t1, 3), 'modo': modo}); cam.append(seg)
        t = t1; k += 1
    return cam


def punches(plano, dur):
    """zoom curto no inicio dos trechos da legenda que tem palavra destacada (no maximo 3 por cena, com intervalo)."""
    out, ult = [], -9.0
    marcas = [s['t0'] for s in plano.get('camera', [])] + [g['t0'] for g in plano['gags'] if g['tipo'] == 'zoom_punch']
    for ch in plano.get('legenda', []):
        if len(out) >= 3: break
        t0 = ch['t0'] + 0.05
        if t0 < 0.8 or t0 > dur - 0.5 or t0 - ult < 1.8 or not any(w['d'] for w in ch['palavras']): continue
        if any(abs(t0 - m) < 0.6 for m in marcas): continue
        out.append({'tipo': 'zoom_punch', 't0': round(t0, 3), 't1': round(t0 + 0.4, 3), 'amp': 0.03, 'auto': 'ritmo'}); ult = t0
    return out
