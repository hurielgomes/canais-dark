"""props_lib.py - biblioteca de props: procurar por nome/alias/tags antes de pedir ao MyHub para gerar."""
import json, pathlib, unicodedata, re
AQUI = pathlib.Path(__file__).parent.resolve() / 'biblioteca_props'

def _n(s): return re.sub(r'[^a-z0-9 ]', '', unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()).strip()

def indice():
    """index_base.json (distribuido com o motor) + index.json (props que o MyHub desenhou; o do usuario prevalece)."""
    idx = {}
    for nome in ('index_base.json', 'index.json'):
        f = AQUI / nome
        if f.exists():
            for k, v in json.loads(f.read_text(encoding='utf-8')).items():
                idx[k] = {**idx.get(k, {}), **v}
    return idx

def _indice_usuario():
    f = AQUI / 'index.json'
    return json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}

def listar(): return sorted(indice().keys())

def achar(termo):
    """Retorna o nome do prop existente que melhor casa com 'termo' (nome, alias ou tag) ou None."""
    t = _n(termo).replace(' ', '_'); idx = indice()
    if t in idx: return t
    palavras = set(_n(termo).split())
    melhor, pontos = None, 0
    for nome, d in idx.items():
        alvo = {_n(x) for x in d.get('alias', []) + d.get('tags', [])} | {_n(nome.replace('_', ' '))}
        if _n(termo) in alvo: return nome
        p = len(palavras & set(' '.join(alvo).split()))
        if p > pontos: melhor, pontos = nome, p
    return melhor if pontos else None

def svg(nome):
    f = AQUI / (nome + '.svg')
    return f.read_text(encoding='utf-8') if f.exists() else (AQUI / '_generico.svg').read_text(encoding='utf-8')

def salvar(nome, svg_limpo, tags=None, m=None, descricao=None):
    """Guarda um prop novo (ja validado) na biblioteca para reuso (e a maior dimensao real, em metros, quando conhecida)."""
    AQUI.mkdir(exist_ok=True)
    (AQUI / (nome + '.svg')).write_text(svg_limpo + '\n', encoding='utf-8')
    idx = _indice_usuario(); idx[nome] = {'tags': tags or [nome], 'alias': []}
    if m: idx[nome]['m'] = m
    if descricao: idx[nome]['descricao'] = str(descricao)[:120]
    (AQUI / 'index.json').write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding='utf-8')
