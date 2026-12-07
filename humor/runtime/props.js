/* props.js - insere um prop SVG (ja validado) numa cena, ajustado ao tamanho e com contorno consistente.
 * HUMOR_PROPS.inserir(pai, svgTexto, {h:260, ancora:'base'|'centro'}) -> {g, inner, s, bb}
 * A origem (0,0) do grupo retornado e o ponto de apoio: base-centro (objetos no chao) ou centro. */
(function (G) {
const NS = 'http://www.w3.org/2000/svg';
function inserir(pai, svgTexto, opt) {
  opt = opt || {}; const alvo = opt.h || 260;
  const doc = new DOMParser().parseFromString(svgTexto, 'image/svg+xml'); const raiz = doc.documentElement;
  const g = document.createElementNS(NS, 'g'), inner = document.createElementNS(NS, 'g');
  ['stroke-linejoin', 'stroke-linecap'].forEach(a => { if (raiz.getAttribute(a)) inner.setAttribute(a, raiz.getAttribute(a)); });
  Array.from(raiz.childNodes).forEach(n => inner.appendChild(document.importNode(n, true)));
  g.appendChild(inner); pai.appendChild(g);
  const bb = inner.getBBox(), maxd = Math.max(bb.width, bb.height, 1);
  const sw0 = new Map(); inner.querySelectorAll('[stroke-width]').forEach(e => sw0.set(e, parseFloat(e.getAttribute('stroke-width')) || 0));
  const cx = bb.x + bb.width / 2, cy = opt.ancora === 'centro' ? bb.y + bb.height / 2 : bb.y + bb.height;
  const r = { g, inner, bb, maxd, s: 1, w: 0, h: 0, alt: 0 };
  // ajustar(alt): a MAIOR dimensao do desenho passa a medir 'alt' px; contorno consistente (como se o objeto ocupasse a caixa 200x200 inteira)
  r.ajustar = function (alt) {
    const s = alt / maxd, comp = (alt / 200) / s;
    sw0.forEach((w, e) => { if (w) e.setAttribute('stroke-width', (w * comp).toFixed(2)); });
    inner.setAttribute('transform', `scale(${s.toFixed(4)}) translate(${(-cx).toFixed(2)} ${(-cy).toFixed(2)})`);
    r.s = s; r.alt = alt; r.w = bb.width * s; r.h = bb.height * s;
  };
  r.ajustar(alvo);
  return r;
}
G.HUMOR_PROPS = { inserir };
})(window);
