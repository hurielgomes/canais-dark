"""revisar_props.py - revisa a biblioteca de objetos (os que o MyHub desenhou ficam salvos e sao reaproveitados nos proximos videos).
  python -m humor.revisar_props                    -> gera humor/biblioteca_props/_catalogo.png (todos os objetos, com nome e descricao)
  python -m humor.revisar_props --apagar a,b,c     -> apaga objetos ruins (so os que o MyHub criou; os da instalacao sao protegidos)"""
import base64, html, json, pathlib, sys
from . import props_lib

AQUI = props_lib.AQUI


def apagar(nomes):
    base = json.loads((AQUI / 'index_base.json').read_text(encoding='utf-8')) if (AQUI / 'index_base.json').exists() else {}
    usr = props_lib._indice_usuario(); feitos = []
    for n in nomes:
        n = n.strip()
        if not n: continue
        if n in base: print('  protegido (faz parte da instalacao):', n); continue
        (AQUI / (n + '.svg')).unlink(missing_ok=True); usr.pop(n, None); feitos.append(n)
    (AQUI / 'index.json').write_text(json.dumps(usr, ensure_ascii=False, indent=1), encoding='utf-8')
    print('apagados:', ', '.join(feitos) or '(nenhum)')


def catalogo(saida=None):
    from playwright.sync_api import sync_playwright
    idx = props_lib.indice(); nomes = sorted(n for n in idx if not n.startswith('_') and (AQUI / (n + '.svg')).exists())
    base_idx = json.loads((AQUI / 'index_base.json').read_text(encoding='utf-8')) if (AQUI / 'index_base.json').exists() else {}
    cel = []
    for n in nomes:
        svg = (AQUI / (n + '.svg')).read_text(encoding='utf-8'); b64 = base64.b64encode(svg.encode('utf-8')).decode()
        d = idx[n]; origem = 'base' if n in base_idx else 'IA'
        cel.append(f'<div class="c {"ia" if origem == "IA" else ""}"><img src="data:image/svg+xml;base64,{b64}"><b>{html.escape(n)}</b><i>{html.escape(str(d.get("descricao", "")))[:60]}</i><u>{d.get("m", "?")} m &middot; {origem}</u></div>')
    pagina = '<html><meta charset="utf-8"><style>body{margin:0;background:#e9f4ff;font-family:Arial,sans-serif}#g{display:grid;grid-template-columns:repeat(6,200px);gap:10px;padding:12px;width:1320px}.c{background:#fff;border-radius:12px;padding:6px;text-align:center;font-size:13px;height:262px;overflow:hidden}.c.ia{outline:3px solid #ffb02e}img{width:190px;height:190px;display:block;margin:0 auto}b{display:block}i{display:block;color:#555}u{display:block;color:#888;text-decoration:none;font-size:11px}</style><body><div id="g">' + ''.join(cel) + '</div></body></html>'
    out = pathlib.Path(saida) if saida else AQUI / '_catalogo.png'
    tmp = AQUI / '_catalogo.html'; tmp.write_text(pagina, encoding='utf-8')
    with sync_playwright() as p:
        nav = None
        for kw in ({}, {'channel': 'chrome'}, {'channel': 'msedge'}):
            try: nav = p.chromium.launch(args=['--no-sandbox'], **kw); break
            except Exception: continue
        pg = nav.new_page(viewport={'width': 1344, 'height': 800}); pg.goto(tmp.as_uri()); pg.locator('#g').screenshot(path=str(out)); nav.close()
    tmp.unlink(missing_ok=True)
    print(f'{len(nomes)} objetos -> {out}  (contorno laranja = desenhado pela IA). Para apagar: python -m humor.revisar_props --apagar nome1,nome2')


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--apagar' in a: apagar(a[a.index('--apagar') + 1].split(','))
    else: catalogo()
