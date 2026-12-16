"""props_ia.py - garante um SVG para cada objeto da direcao: biblioteca primeiro; se nao existir, o MyHub desenha (lotes de 2, arquivo anexo);
valida/normaliza e guarda na biblioteca para reaproveitar nos proximos videos."""
import hashlib, json, pathlib, re
from . import props_lib, vocab as V
from .props_validador import validar
from .prompt_props import prompt_lote


def _extrair_svg_texto(t):
    m = re.search(r'<svg\b.*?</svg>', t or '', re.S | re.I)
    return m.group(0) if m else ''


def _associar(specs, artifacts):
    itens = [a for a in (artifacts or []) if a.get('extension') == '.svg' and a.get('valid', True) and a.get('content')]
    vistos, unicos = set(), []
    for a in itens:
        h = hashlib.sha256(a['content'].encode('utf-8')).hexdigest()
        if h not in vistos: vistos.add(h); unicos.append(a)
    ids = {V.slug(s['nome']): s['nome'] for s in specs}; atrib, sobra = {}, []
    for a in unicos:
        stem = V.slug(pathlib.Path(str(a.get('filename', ''))).stem)
        k = next((ids[i] for i in ids if i == stem or i in stem or (stem and stem in i)), None)
        if k and k not in atrib: atrib[k] = a['content']
        else: sobra.append(a['content'])
    for s in specs:
        if s['nome'] not in atrib and sobra: atrib[s['nome']] = sobra.pop(0)
    return atrib


def _gerar_lote(llm, specs, chat, log):
    if hasattr(llm, 'request_artifacts'):
        pacote = llm.request_artifacts(prompt_lote(specs), chat=chat, outputs=('svg',), capture_all_downloads=True)
        return _associar(specs, pacote.get('artifacts', []))
    out = {}   # IA sem arquivos anexos (ex.: Gemini): um desenho por chamada, SVG no texto
    for s in specs:
        out[s['nome']] = _extrair_svg_texto(llm(prompt_lote([s]) + '\n\nResponda somente com o codigo <svg>...</svg>.', False))
    return out


def preparar(pedidos, llm, log=print, pasta_recebidos=None, permitir_ia=True):
    """pedidos: lista de {'nome': slug, 'descricao': str|None}. Retorna ({nome: svg}, relatorio)."""
    mapa, rel, novos = {}, [], []
    for p in pedidos:
        nome = V.slug(p['nome']); desc = (p.get('descricao') or '').strip()
        if nome in mapa or any(n['nome'] == nome for n in novos): continue
        existe = nome if nome in props_lib.listar() else (None if desc else props_lib.achar(nome))
        if existe:
            mapa[nome] = props_lib.svg(existe); rel.append({'nome': nome, 'origem': 'biblioteca', 'usado': existe}); continue
        novos.append({'nome': nome, 'descricao': desc or nome.replace('_', ' '), 'm': p.get('m')})
    if novos and llm is not None and permitir_ia:
        for off in range(0, len(novos), 2):
            lote = novos[off:off + 2]; ids = [s['nome'] for s in lote]
            chat = 'humor_props__' + hashlib.sha1('|'.join(ids).encode()).hexdigest()[:12]
            log('   props novos (MyHub): ' + ', '.join(ids))
            try: assoc = _gerar_lote(llm, lote, chat, log)
            except Exception as e:  # noqa
                log('   falha ao gerar props (%s)' % str(e)[:200]); assoc = {}
            for s in lote:
                raw = assoc.get(s['nome'], ''); r = validar(raw, s['nome']) if raw else {'status': 'reprovado', 'svg': None, 'avisos': ['sem SVG recebido']}
                if raw and pasta_recebidos:
                    pathlib.Path(pasta_recebidos).mkdir(parents=True, exist_ok=True); (pathlib.Path(pasta_recebidos) / (s['nome'] + '.svg')).write_text(raw, encoding='utf-8')
                if r['svg']:
                    props_lib.salvar(s['nome'], r['svg'], [s['nome']] + [w for w in V.slug(s['descricao']).split('_') if len(w) > 3][:4], s.get('m'), s['descricao'])
                    mapa[s['nome']] = r['svg']; rel.append({'nome': s['nome'], 'origem': 'ia', 'status': r['status'], 'avisos': r['avisos']})
                else:
                    rel.append({'nome': s['nome'], 'origem': 'ia', 'status': 'reprovado', 'avisos': r['avisos']})
    for s in novos:  # sem IA ou falhou: procura o mais parecido na biblioteca
        if s['nome'] in mapa: continue
        alt = props_lib.achar(s['descricao']) or props_lib.achar(s['nome'])
        if alt:
            mapa[s['nome']] = props_lib.svg(alt); rel.append({'nome': s['nome'], 'origem': 'parecido', 'usado': alt}); log('   prop "%s" nao gerado; usando "%s" da biblioteca' % (s['nome'], alt))
        else:
            rel.append({'nome': s['nome'], 'origem': 'omitido'}); log('   prop "%s" omitido (sem desenho)' % s['nome'])
    return mapa, rel
