"""props_lib.py - biblioteca de props: procurar por nome/alias/tags antes de pedir ao MyHub para gerar."""
import json, pathlib, unicodedata, re
AQUI = pathlib.Path(__file__).parent.resolve() / 'biblioteca_props'

def _n(s): return re.sub(r'[^a-z0-9 ]', '', unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()).strip()

def indice():
    return json.loads((AQUI / 'index.json').read_text(encoding='utf-8')) if (AQUI / 'index.json').exists() else {}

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

def salvar(nome, svg_limpo, tags=None):
    """Guarda um prop novo (ja validado) na biblioteca para reuso."""
    AQUI.mkdir(exist_ok=True)
    (AQUI / (nome + '.svg')).write_text(svg_limpo + '\n', encoding='utf-8')
    idx = indice(); idx[nome] = {'tags': tags or [nome], 'alias': []}
    (AQUI / 'index.json').write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding='utf-8')
