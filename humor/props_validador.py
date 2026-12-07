"""props_validador.py - valida e normaliza SVG de props gerados por IA (so biblioteca padrao).
validar(svg_texto, nome) -> dict(status 'ok'|'corrigido'|'reprovado', svg, avisos, stats)
"""
import re, math
import xml.etree.ElementTree as ET

OUT = '#2a1a3a'
PALETA = ['#2a1a3a', '#ffffff', '#e9f4ff', '#b9c9ec', '#8fa6d9', '#5fa8ff', '#1f4aa8', '#7fd3ff', '#3fc9b8', '#3fbf5a', '#2f6b3a',
          '#ffd23a', '#ffe45c', '#f5a623', '#ff8a1f', '#e8660c', '#ff4d6d', '#d93a35', '#6b1d2e', '#ff7ac8', '#a05cff',
          '#8a5a3b', '#c8b48a', '#f8cfa8', '#e0a068', '#9aa3b8', '#5a5a68', '#2b2b33', '#14102e']
NOMES = {'white': '#ffffff', 'black': '#000000', 'red': '#ff0000', 'green': '#00a000', 'lime': '#00ff00', 'blue': '#0000ff', 'yellow': '#ffff00',
         'orange': '#ffa500', 'gray': '#808080', 'grey': '#808080', 'purple': '#800080', 'pink': '#ffc0cb', 'brown': '#8b4513', 'cyan': '#00ffff',
         'gold': '#ffd700', 'silver': '#c0c0c0', 'navy': '#000080', 'teal': '#008080', 'beige': '#f5f5dc', 'magenta': '#ff00ff'}
FORMAS = {'path', 'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon'}
TAGS = {'svg': 'svg', 'g': 'g', 'defs': 'defs', 'lineargradient': 'linearGradient', 'radialgradient': 'radialGradient', 'stop': 'stop',
        'clippath': 'clipPath', 'title': 'title', 'desc': 'desc'}
for f in FORMAS: TAGS[f] = f
PROIBIDAS = {'script', 'foreignobject', 'image', 'use', 'style', 'filter', 'animate', 'animatetransform', 'set', 'text', 'tspan', 'iframe', 'link', 'a', 'mask', 'pattern', 'symbol', 'marker'}
ATTR_OK = {'id', 'd', 'x', 'y', 'width', 'height', 'rx', 'ry', 'cx', 'cy', 'r', 'x1', 'y1', 'x2', 'y2', 'points', 'fill', 'stroke', 'stroke-width',
           'stroke-linecap', 'stroke-linejoin', 'stroke-dasharray', 'opacity', 'fill-opacity', 'stroke-opacity', 'transform', 'offset', 'stop-color',
           'stop-opacity', 'gradientunits', 'gradienttransform', 'fx', 'fy', 'viewbox', 'clip-path', 'fill-rule', 'clip-rule', 'xmlns'}
CSS_OK = {'fill', 'stroke', 'stroke-width', 'opacity', 'fill-opacity', 'stroke-opacity', 'stroke-linecap', 'stroke-linejoin', 'stop-color'}
MAX_BYTES, MAX_FORMAS_AVISO, MAX_FORMAS_FATAL = 40000, 120, 300


def _rgb(c):
    c = c.strip().lower()
    if c in NOMES: c = NOMES[c]
    m = re.fullmatch(r'#([0-9a-f]{3})', c)
    if m: c = '#' + ''.join(ch * 2 for ch in m.group(1))
    m = re.fullmatch(r'#([0-9a-f]{6})', c)
    if m: return tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r'rgba?\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+).*\)', c)
    if m: return tuple(min(255, int(m.group(i))) for i in (1, 2, 3))
    return None

def _hex(t): return '#%02x%02x%02x' % t
PAL_RGB = [(_rgb(h), h) for h in PALETA]

def _snap(c, av):
    t = _rgb(c)
    if t is None:
        av.add('cor desconhecida "%s" trocada por cinza' % c[:20]); return '#9aa3b8'
    h = min(PAL_RGB, key=lambda p: sum((a - b) ** 2 for a, b in zip(p[0], t)))[1]
    return h

def _claro(h): r, g, b = _rgb(h); return (0.299 * r + 0.587 * g + 0.114 * b) > 235

def _local(tag): return tag.split('}')[-1]

def _css(style):
    out = {}
    for part in style.split(';'):
        if ':' in part:
            k, v = part.split(':', 1); out[k.strip().lower()] = v.strip()
    return out


def validar(svg_texto, nome='prop'):
    av, fatal = set(), None
    mod = False
    txt = (svg_texto or '').strip().lstrip('\ufeff')
    m = re.search(r'<svg\b.*</svg>', txt, re.S | re.I)
    if not m: return _res('reprovado', None, ['nao encontrei <svg>...</svg>'], {})
    txt = m.group(0)
    txt = re.sub(r'<!--.*?-->|<!DOCTYPE[^>]*>|<\?xml[^>]*\?>', '', txt, flags=re.S)
    if len(txt.encode('utf-8')) > MAX_BYTES: return _res('reprovado', None, ['SVG grande demais (%d bytes)' % len(txt)], {})
    txt = re.sub(r'&(?!amp;|lt;|gt;|quot;|apos;|#)', '&amp;', txt)
    try:
        raiz = ET.fromstring(txt)
    except ET.ParseError as e:
        return _res('reprovado', None, ['XML invalido: %s' % e], {})
    if _local(raiz.tag).lower() != 'svg': return _res('reprovado', None, ['raiz nao e <svg>'], {})

    # viewBox e escala (contornos sao definidos na escala 200x200)
    vb = raiz.get('viewBox') or raiz.get('viewbox')
    nums = None
    if vb:
        try: nums = [float(x) for x in re.split(r'[ ,]+', vb.strip())]
        except ValueError: nums = None
    if not nums or len(nums) != 4 or nums[2] <= 0 or nums[3] <= 0:
        try: nums = [0, 0, float(re.sub(r'[a-z%]+', '', raiz.get('width', '200'))), float(re.sub(r'[a-z%]+', '', raiz.get('height', '200')))]
        except ValueError: nums = [0, 0, 200, 200]
        av.add('viewBox ausente; assumi pelo width/height'); mod = True
    esc = 1.0 if [round(x, 2) for x in nums] == [0, 0, 200, 200] else 200.0 / max(nums[2], nums[3])
    prefixo = re.sub(r'[^a-z0-9]', '', nome.lower())[:12] or 'p'
    ids = {}
    cont = {'formas': 0, 'com_contorno': 0, 'preenchidas': 0}

    def limpar(e, herda):
        nonlocal mod
        tag = _local(e.tag).lower()
        if tag in PROIBIDAS:
            av.add('removido <%s> (nao permitido)' % tag); mod = True; return None
        if tag not in TAGS:
            av.add('removido <%s> (desconhecido)' % tag); mod = True; return None
        ne = ET.Element(TAGS[tag])
        attrs = {}
        for k, v in e.attrib.items():
            k = _local(k).lower() if '}' in k else k.lower() if k.lower() in ATTR_OK or k.lower() in ('style', 'class') else k
            if k == 'style':
                for ck, cv in _css(v).items():
                    if ck in CSS_OK and ck not in e.attrib: attrs[ck] = cv
                mod = True; continue
            if k == 'class': av.add('classe CSS ignorada'); mod = True; continue
            if k.startswith('on') or k not in ATTR_OK:
                if k not in ('xmlns',) and not k.startswith('xmlns'): av.add('atributo "%s" removido' % k[:20]); mod = True
                continue
            attrs[k] = v
        # herdados efetivos
        ef = dict(herda)
        for k in ('fill', 'stroke', 'stroke-width'):
            if k in attrs: ef[k] = attrs[k]
        # cores
        for k in ('fill', 'stroke', 'stop-color'):
            if k in attrs:
                v = attrs[k].strip()
                if v.lower() in ('none', 'transparent') or v.lower().startswith('url(') or v.lower() == 'currentcolor':
                    if v.lower() in ('transparent', 'currentcolor'): attrs[k] = 'none' if k != 'stop-color' else '#ffffff'; mod = True
                    continue
                n = _snap(v, av)
                # contorno de forma preenchida vira a cor do contorno do canal; traco colorido de linha (fill none) mantem a cor
                if k == 'stroke' and not _claro(n) and ef.get('fill', '#000000').strip().lower() != 'none': n = OUT
                if _rgb(v) != _rgb(n): mod = True; av.add('cores ajustadas para a paleta')
                attrs[k] = n
        if 'stroke-width' in attrs:
            try:
                w = float(re.sub(r'[a-z%]+', '', attrs['stroke-width']))
                w2 = min(10.0 / esc, max(3.0 / esc, w))
                if w2 != w: av.add('largura de contorno ajustada'); mod = True
                attrs['stroke-width'] = ('%.3g' % w2)
            except ValueError:
                attrs['stroke-width'] = '%g' % (6 / esc); mod = True
        if 'id' in attrs:
            novo = '%s_%s' % (prefixo, re.sub(r'[^A-Za-z0-9_-]', '', attrs['id']) or 'i%d' % len(ids))
            ids[attrs['id']] = novo; attrs['id'] = novo
        if tag in FORMAS:
            cont['formas'] += 1
            fill = ef.get('fill', '#000000')
            strk = ef.get('stroke')
            explicito_none = ('stroke' in attrs and attrs['stroke'] == 'none')
            tem_fill = fill != 'none'
            if tem_fill: cont['preenchidas'] += 1
            if strk and strk != 'none': cont['com_contorno'] += 1
            elif tem_fill and not explicito_none:
                f = fill if fill.startswith('#') else '#9aa3b8'
                brilho = _claro(f) and float(attrs.get('opacity', '1')) < 1 if re.fullmatch(r'[0-9.]+', attrs.get('opacity', '1')) else False
                if not brilho:
                    attrs['stroke'] = OUT; attrs['stroke-width'] = attrs.get('stroke-width', '%g' % (6 / esc)); ef['stroke'] = OUT
                    cont['com_contorno'] += 1; av.add('contorno adicionado em formas sem contorno'); mod = True
        for k, v in attrs.items(): ne.set(k, v)
        if e.text and tag in ('title', 'desc'): ne.text = e.text[:80]
        for f in e:
            r = limpar(f, ef)
            if r is not None: ne.append(r)
        return ne

    novo = limpar(raiz, {})
    # refs de id
    def refs(e):
        for k, v in list(e.attrib.items()):
            for a, b in ids.items():
                if 'url(#%s)' % a in v: e.set(k, v.replace('url(#%s)' % a, 'url(#%s)' % b))
        for f in e: refs(f)
    refs(novo)
    final = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'viewBox': '0 0 200 200', 'stroke-linejoin': 'round', 'stroke-linecap': 'round'})
    if [round(x, 2) for x in nums] != [0, 0, 200, 200]:
        s = 200.0 / max(nums[2], nums[3])
        tx = (200 - nums[2] * s) / 2 - nums[0] * s; ty = (200 - nums[3] * s) / 2 - nums[1] * s
        g = ET.SubElement(final, 'g', {'transform': 'translate(%.2f %.2f) scale(%.4f)' % (tx, ty, s)})
        for f in novo: g.append(f)
        av.add('viewBox %s normalizado para 0 0 200 200' % ' '.join('%g' % x for x in nums)); mod = True
    else:
        for f in novo: final.append(f)
    stats = dict(cont)
    if cont['formas'] == 0: return _res('reprovado', None, ['SVG sem nenhuma forma'], stats)
    if cont['formas'] > MAX_FORMAS_FATAL: return _res('reprovado', None, ['formas demais (%d)' % cont['formas']], stats)
    if cont['formas'] > MAX_FORMAS_AVISO: av.add('muitas formas (%d): estilo pode ficar pesado' % cont['formas'])
    if cont['preenchidas'] and cont['com_contorno'] / cont['preenchidas'] < 0.5: av.add('poucas formas com contorno')
    out = ET.tostring(final, encoding='unicode')
    out = re.sub(r' xmlns:ns\d+="[^"]*"', '', out)
    st = 'ok' if not mod and not av else 'corrigido'
    return _res(st, out, sorted(av), stats)


def _res(st, svg, av, stats): return {'status': st, 'svg': svg, 'avisos': av, 'stats': stats}
