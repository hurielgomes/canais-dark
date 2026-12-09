/* cenarios.js - fundos do motor humor. HUMOR_CEN.criar(id, hora, cor, W, H, pai) -> {chao, atualizar(t)} */
(function (G) {
const NS = 'http://www.w3.org/2000/svg';
let UID = 0;
function el(tag, a, p) { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; }
const rnd = k => { const v = Math.sin(k * 127.1 + 3.7) * 43758.5453; return v - Math.floor(v); };
const OUT = '#2a1a3a';
const HORA = {
  dia:   { c1: '#58b6ff', c2: '#d6efff', far: '#b9c9ec', near: '#8fa6d9', nearS: '#6f86bd', jan: '#ffe9a8', jan0: '#6f86bd', calc: '#b9b2cf', rua: '#46405f', nuvem: '#ffffff' },
  tarde: { c1: '#ff8f6b', c2: '#ffd9a0', far: '#e0a0b8', near: '#b6709c', nearS: '#8c4f7c', jan: '#fff0b0', jan0: '#8c4f7c', calc: '#c9a9b8', rua: '#5a3f66', nuvem: '#ffe8d6', sol: '#ffe28a' },
  noite: { c1: '#1d1650', c2: '#9a4fa8', far: '#4b3f7a', near: '#352b63', nearS: '#2a2152', jan: '#ffd86b', jan0: '#463a78', calc: '#4a4468', rua: '#25203a', nuvem: '#6a5aa0', lua: '#f3ecff' },
};
const COR = { azul: ['#0e2a5a', '#2a6fd0'], verde: ['#0b3d2a', '#25b060'], laranja: ['#6b2d0a', '#f0902a'], vermelho: ['#4a0e14', '#e04040'], roxo: ['#2a0e5a', '#8a4ae0'], escuro: ['#14102e', '#2f2f66'], amarelo: ['#7a5a00', '#ffd23a'], rosa: ['#5a1040', '#ff6aa8'] };

function grad(defs, c1, c2, vertical = true) {
  const id = 'g' + (++UID);
  const g = el('linearGradient', { id, x1: 0, y1: 0, x2: vertical ? 0 : 1, y2: vertical ? 1 : 0 }, defs);
  el('stop', { offset: 0, 'stop-color': c1 }, g); el('stop', { offset: 1, 'stop-color': c2 }, g);
  return 'url(#' + id + ')';
}
function ceu(g, W, H, h, defs) { el('rect', { width: W, height: H, fill: grad(defs, h.c1, h.c2) }, g); }
function nuvens(g, W, H, h, n = 5) {
  const gg = el('g', {}, g);
  for (let i = 0; i < n; i++) {
    const x = rnd(i + 3) * W * 1.2, y = H * (0.07 + rnd(i + 9) * 0.22), s = (0.7 + rnd(i + 15) * 0.8) * W / 1080;
    const c = el('g', { transform: `translate(${x} ${y}) scale(${s})`, 'data-x': x, 'data-y': y, 'data-s': s }, gg);
    [[-70, 10, 55], [0, -15, 75], [75, 8, 58], [20, 25, 60]].forEach(([cx, cy, r]) => el('circle', { cx, cy, r, fill: h.nuvem, opacity: .95 }, c));
  }
  return gg;
}
function predios(g, W, base, h, camada) {
  const far = camada === 'far', cor = far ? h.far : h.near, k = G.__K || W / 1080;
  let x = -40 * k, i = far ? 0 : 40;
  while (x < W + 60) {
    const bw = (far ? 110 + rnd(i) * 80 : 150 + rnd(i) * 90) * k, bh = (far ? 420 + rnd(i + 9) * 380 : 300 + rnd(i + 5) * 300) * k * (G.__H_REL || 1);
    el('rect', { x, y: base - bh, width: bw, height: bh + 600, fill: cor, rx: 6, stroke: far ? 'none' : h.nearS, 'stroke-width': 4 }, g);
    const passo = (far ? 46 : 52) * k, ph = (far ? 64 : 76) * k;
    for (let r = 0; r < bh / ph - 0.5; r++) for (let c = 0; c < (bw - 20 * k) / passo; c++) {
      const on = rnd(i * 50 + r * 7 + c) > (far ? .55 : .45);
      el('rect', { x: x + 14 * k + c * passo, y: base - bh + 26 * k + r * ph, width: (far ? 22 : 30) * k, height: (far ? 32 : 42) * k, rx: 3, fill: on ? h.jan : h.jan0, opacity: far ? .8 : 1 }, g);
    }
    x += bw + (far ? 14 : 10) * k; i++;
  }
}
function chaoRua(g, W, H, base, h) {
  const k = Math.min(W, H) / 1080;
  el('rect', { x: -50, y: base, width: W + 100, height: 70 * k, fill: h.calc }, g);
  el('rect', { x: -50, y: base, width: W + 100, height: 8, fill: OUT }, g);
  el('rect', { x: -50, y: base + 70 * k, width: W + 100, height: H, fill: h.rua }, g);
  el('rect', { x: -50, y: base + 64 * k, width: W + 100, height: 8, fill: OUT }, g);
  for (let i = -1; i < W / (190 * k) + 1; i++) el('rect', { x: i * 190 * k, y: base + (70 + (H - base - 70 * k) * 0.45) * 1, width: 110 * k, height: 16 * k, rx: 8, fill: '#e7c53a' }, g);
}
function estrelas(g, W, H, n, alt = 0.6) { for (let i = 0; i < n; i++) el('circle', { cx: rnd(i) * W, cy: rnd(i + 99) * H * alt, r: 1.5 + rnd(i + 7) * 3, fill: '#fff', opacity: .4 + rnd(i + 3) * .6 }, g); }
function astro(g, W, H, h, hora) {
  if (hora === 'noite') { el('circle', { cx: W * 0.82, cy: H * 0.1, r: W * 0.075, fill: h.lua, opacity: .95 }, g); }
  else if (hora === 'tarde') { el('circle', { cx: W * 0.2, cy: H * 0.26, r: W * 0.09, fill: h.sol, opacity: .9 }, g); }
}

function criar(id, hora, cor, W, H, pai) {
  const h = HORA[hora] || HORA.dia, g = el('g', {}, pai), defs = el('defs', {}, g), k = Math.min(W, H) / 1080;
  const horizontal = W > H; G.__H_REL = horizontal ? 0.75 : 1; G.__K = k;
  const MAPA = { parede: [0.73, 0.76], rua: [0.73, 0.74], parque: [0.73, 0.74], sala_aula: [0.73, 0.76], quarto: [0.73, 0.78], cozinha: [0.73, 0.78], escritorio: [0.73, 0.78], espaco: [0.73, 0.76], abstrato: [0.73, 0.76] };   // vertical: linha do chao mais alta = personagens e objetos maiores e centrais, legenda no piso
  const mp = MAPA[id] || MAPA.rua; let chao = horizontal ? mp[1] : mp[0], nuv = null, extra = null;
  const base = () => H * chao;
  const L = (p) => el('g', {}, g);
  if (id === 'rua' || !['parede', 'parque', 'sala_aula', 'quarto', 'cozinha', 'escritorio', 'espaco', 'abstrato'].includes(id)) {
    ceu(g, W, H, h, defs); if (hora === 'noite') estrelas(g, W, H, 40, 0.45); astro(g, W, H, h, hora);
    nuv = nuvens(g, W, H, h, hora === 'noite' ? 3 : 5);
    predios(L(), W, base(), h, 'far'); const gn = L(); predios(gn, W, base(), h, 'near'); chaoRua(L(), W, H, base(), h);
  } else if (id === 'parque') {
    ceu(g, W, H, h, defs); astro(g, W, H, h, hora); nuv = nuvens(g, W, H, h, 4);
    const d = hora === 'noite' ? ['#2c5a4a', '#1f4a3a', '#16382c'] : hora === 'tarde' ? ['#8fb86a', '#6ea85a', '#4f8f48'] : ['#7fd36a', '#4fbf5a', '#3aa84a'];
    const c = L(); el('ellipse', { cx: W * 0.2, cy: base(), rx: W * 0.7, ry: H * 0.12, fill: d[0] }, c); el('ellipse', { cx: W * 0.85, cy: base() + 10, rx: W * 0.6, ry: H * 0.1, fill: d[1] }, c);
    const t = L(); [0.12, 0.88, 0.7].forEach((fx, i) => { const x = W * fx, y = base() - 10, s = k * (0.9 + i * 0.2); el('rect', { x: x - 18 * s, y: y - 170 * s, width: 36 * s, height: 180 * s, fill: '#8a5a3b', stroke: OUT, 'stroke-width': 6 }, t); el('circle', { cx: x, cy: y - 230 * s, r: 110 * s, fill: d[2], stroke: OUT, 'stroke-width': 6 }, t); el('circle', { cx: x - 50 * s, cy: y - 190 * s, r: 70 * s, fill: d[1], stroke: OUT, 'stroke-width': 6 }, t); });
    const gr = L(); el('rect', { x: -50, y: base(), width: W + 100, height: H, fill: d[1] }, gr); el('rect', { x: -50, y: base(), width: W + 100, height: 8, fill: OUT }, gr);
    el('path', { d: `M${W * 0.3} ${H} L${W * 0.46} ${base() + 8} L${W * 0.56} ${base() + 8} L${W * 0.78} ${H} Z`, fill: '#e8d6a8', stroke: OUT, 'stroke-width': 6 }, gr);
  } else if (id === 'parede') {
    const PAREDE = { azul: '#bcd7f5', verde: '#cfe8cf', laranja: '#f8d9b4', vermelho: '#f2c4bd', roxo: '#d9c8f5', escuro: '#a9b0c4', amarelo: '#f6e7b8', rosa: '#f5cfe0' };
    const cp = PAREDE[cor] || PAREDE.amarelo, noite = hora === 'noite';
    el('rect', { width: W, height: H, fill: cp }, g);
    if (noite) el('rect', { width: W, height: H, fill: '#1d1650', opacity: .22 }, g);
    el('rect', { y: base() - 46 * k, width: W, height: 46 * k, fill: '#ffffff', opacity: .55 }, g);              // rodape
    el('rect', { y: base() - 46 * k, width: W, height: 5, fill: OUT, opacity: .6 }, g);
    el('rect', { y: base(), width: W, height: H, fill: '#d9b98a' }, g); el('rect', { y: base(), width: W, height: 8, fill: OUT }, g);
    for (let i = 0; i < 14; i++) el('line', { x1: i * W / 7, y1: base(), x2: (i - 3) * W / 7, y2: H, stroke: '#b99560', 'stroke-width': 4, opacity: .7 }, g);
  } else if (id === 'sala_aula') {
    el('rect', { width: W, height: H, fill: '#f3dcb0' }, g); el('rect', { y: base(), width: W, height: H, fill: '#c8a070' }, g); el('rect', { y: base(), width: W, height: 8, fill: OUT }, g);
    el('rect', { y: base() - 40 * k, width: W, height: 40 * k, fill: '#d9b98a' }, g);
    for (let i = 0; i < 12; i++) el('line', { x1: i * W / 8, y1: base(), x2: (i - 2) * W / 8 - 40, y2: H, stroke: '#b08850', 'stroke-width': 4 }, g);
    const qx = W * 0.5, qw = W * 0.8, qy = H * 0.2, qh = base() - H * 0.2 - H * 0.12;
    el('rect', { x: qx - qw / 2, y: qy, width: qw, height: qh, rx: 10, fill: '#2f6b3a', stroke: '#8a5a3b', 'stroke-width': 16 }, g);
    el('path', { d: `M${qx - qw * .35} ${qy + qh * .3} q40 -30 80 0 t80 0 M${qx - qw * .35} ${qy + qh * .55} h${qw * .5} M${qx - qw * .35} ${qy + qh * .75} q60 -30 120 0`, fill: 'none', stroke: '#fff', 'stroke-width': 6, 'stroke-linecap': 'round', opacity: .8 }, g);
    const jx = W * 0.86, jy = H * 0.07; el('rect', { x: jx - 70 * k, y: jy, width: 140 * k, height: 150 * k, rx: 10, fill: h.c1, stroke: OUT, 'stroke-width': 6 }, g);
    [0.18, 0.84].forEach(fx => { const x = W * fx, y = base() + 80 * k; el('rect', { x: x - 110 * k, y: y, width: 220 * k, height: 18 * k, fill: '#a0703f', stroke: OUT, 'stroke-width': 6 }, g); el('rect', { x: x - 90 * k, y: y + 18 * k, width: 14 * k, height: 110 * k, fill: '#7a4f2b' }, g); el('rect', { x: x + 76 * k, y: y + 18 * k, width: 14 * k, height: 110 * k, fill: '#7a4f2b' }, g); });
  } else if (id === 'quarto') {
    el('rect', { width: W, height: H, fill: hora === 'noite' ? '#4a3a8a' : '#cdb6ff' }, g); el('rect', { y: base(), width: W, height: H, fill: '#c8a070' }, g); el('rect', { y: base(), width: W, height: 8, fill: OUT }, g);
    const jx = W * 0.2, jy = H * 0.12; el('rect', { x: jx - 100 * k, y: jy, width: 200 * k, height: 240 * k, rx: 12, fill: grad(defs, h.c1, h.c2), stroke: OUT, 'stroke-width': 8 }, g); el('path', { d: `M${jx} ${jy} V${jy + 240 * k} M${jx - 100 * k} ${jy + 120 * k} H${jx + 100 * k}`, stroke: OUT, 'stroke-width': 6 }, g);
    if (hora === 'noite') el('circle', { cx: jx + 40 * k, cy: jy + 60 * k, r: 26 * k, fill: h.lua }, g);
    el('rect', { x: W * 0.62, y: H * 0.14, width: 180 * k, height: 240 * k, rx: 8, fill: '#ffd23a', stroke: OUT, 'stroke-width': 6 }, g); el('circle', { cx: W * 0.62 + 90 * k, cy: H * 0.14 + 100 * k, r: 50 * k, fill: '#ff4d6d', stroke: OUT, 'stroke-width': 6 }, g);
    const bx = W * 0.78, by = base() - 10; el('rect', { x: bx - 260 * k, y: by - 120 * k, width: 520 * k, height: 130 * k, rx: 24, fill: '#5fa8ff', stroke: OUT, 'stroke-width': 8 }, g); el('rect', { x: bx - 260 * k, y: by - 190 * k, width: 120 * k, height: 80 * k, rx: 20, fill: '#fff', stroke: OUT, 'stroke-width': 8 }, g);
  } else if (id === 'cozinha') {
    el('rect', { width: W, height: H, fill: '#fff0d6' }, g);
    for (let i = 0; i < 20; i++) for (let j = 0; j < 14; j++) el('rect', { x: i * 90 * k, y: j * 90 * k, width: 90 * k, height: 90 * k, fill: 'none', stroke: '#e8d6b0', 'stroke-width': 3 }, g);
    el('rect', { y: base(), width: W, height: H, fill: '#e0b88a' }, g); el('rect', { y: base(), width: W, height: 8, fill: OUT }, g);
    el('rect', { x: -20, y: base() - 150 * k, width: W * 0.42, height: 160 * k, rx: 10, fill: '#c8b48a', stroke: OUT, 'stroke-width': 8 }, g);
    el('rect', { x: W * 0.62, y: H * 0.12, width: 220 * k, height: 200 * k, rx: 12, fill: grad(defs, h.c1, h.c2), stroke: OUT, 'stroke-width': 8 }, g);
    el('rect', { x: W * 0.04, y: H * 0.14, width: W * 0.3, height: 40 * k, rx: 8, fill: '#a0703f', stroke: OUT, 'stroke-width': 6 }, g);
  } else if (id === 'escritorio') {
    el('rect', { width: W, height: H, fill: '#dfe8f5' }, g); el('rect', { y: base(), width: W, height: H, fill: '#9aa3b8' }, g); el('rect', { y: base(), width: W, height: 8, fill: OUT }, g);
    const jx = W * 0.5, jw = W * 0.8, jy = H * 0.1, jh = H * 0.34; el('rect', { x: jx - jw / 2, y: jy, width: jw, height: jh, rx: 12, fill: grad(defs, h.c1, h.c2), stroke: OUT, 'stroke-width': 10 }, g);
    const gp = el('g', { 'clip-path': 'none' }, g); for (let i = 0; i < 7; i++) { const bw = jw / 8, bh = jh * (0.3 + rnd(i) * 0.5); el('rect', { x: jx - jw / 2 + 10 + i * bw * 1.1, y: jy + jh - bh, width: bw, height: bh - 6, fill: h.far }, gp); }
    el('rect', { x: W * 0.06, y: base() - 60 * k, width: W * 0.4, height: 50 * k, rx: 8, fill: '#a0703f', stroke: OUT, 'stroke-width': 8 }, g);
    el('rect', { x: W * 0.1, y: base() - 130 * k, width: 110 * k, height: 70 * k, rx: 6, fill: '#2b2b33', stroke: OUT, 'stroke-width': 6 }, g);
  } else if (id === 'espaco') {
    el('rect', { width: W, height: H, fill: grad(defs, '#0b0724', '#2a1a5e') }, g); estrelas(g, W, H, 90, 1);
    el('circle', { cx: W * 0.8, cy: H * 0.2, r: W * 0.14, fill: '#ff8a1f', stroke: OUT, 'stroke-width': 8 }, g); el('ellipse', { cx: W * 0.8, cy: H * 0.2, rx: W * 0.24, ry: W * 0.05, fill: 'none', stroke: '#ffd23a', 'stroke-width': 10, transform: `rotate(-18 ${W * 0.8} ${H * 0.2})` }, g);
    el('circle', { cx: W * 0.14, cy: H * 0.4, r: W * 0.06, fill: '#5fa8ff', stroke: OUT, 'stroke-width': 6 }, g);
    el('ellipse', { cx: W / 2, cy: base() + 24, rx: W * 0.36, ry: 34 * k, fill: '#5a5a68', stroke: OUT, 'stroke-width': 8 }, g);
  } else if (id === 'abstrato') {
    const c = COR[cor] || COR.azul;
    el('rect', { width: W, height: H, fill: grad(defs, c[0], c[1]) }, g);
    const d = el('g', { opacity: .12 }, g); for (let i = 0; i < W / (36 * k); i++) for (let j = 0; j < H / (36 * k); j++) el('circle', { cx: i * 36 * k + 18, cy: j * 36 * k + 18, r: 4 * k, fill: '#fff' }, d);
    extra = el('g', { opacity: .16 }, g); for (let i = 0; i < 16; i++) { const a = i * Math.PI / 8; el('path', { d: `M${W / 2} ${H * 0.46} L${W / 2 + Math.cos(a - .09) * W * 2} ${H * 0.46 + Math.sin(a - .09) * W * 2} L${W / 2 + Math.cos(a + .09) * W * 2} ${H * 0.46 + Math.sin(a + .09) * W * 2} Z`, fill: '#fff' }, extra); }
    el('ellipse', { cx: W / 2, cy: base() + 6, rx: W * 0.34, ry: 26 * k, fill: '#000', opacity: .25 }, g);
  }
  return { chao, g, atualizar(t) {
    if (nuv) Array.from(nuv.children).forEach(c => { const x = parseFloat(c.getAttribute('data-x')), y = c.getAttribute('data-y'), s = c.getAttribute('data-s'); const nx = ((x + t * 14 * k) % (W * 1.3)) - W * 0.15; c.setAttribute('transform', `translate(${nx} ${y}) scale(${s})`); });
    if (extra) extra.setAttribute('transform', `rotate(${t * 4} ${W / 2} ${H * 0.46})`);
  } };
}
G.HUMOR_CEN = { criar, COR, HORA };
})(window);
