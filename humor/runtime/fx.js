/* fx.js - efeitos, textos e HUD do motor humor. Cada efeito: FX[tipo](g, p, t, c) desenha no grupo g (limpo a cada quadro).
 * p = parametros ja resolvidos em segundos (p.t0, p.t1). c = contexto {W,H,k,pos(alvo)->{x,y,h,w}, fs(fracao)->px} */
(function (G) {
const NS = 'http://www.w3.org/2000/svg', OUT = '#2a1a3a';
function el(tag, a, p) { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; }
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const E = { out: x => 1 - Math.pow(1 - x, 3), inout: x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2,
  back: x => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); } };
const rnd = k => { const v = Math.sin(k * 127.1 + 3.7) * 43758.5453; return v - Math.floor(v); };
const CORES = { branco: '#ffffff', amarelo: '#ffd21f', vermelho: '#ff4d4d', verde: '#3fd36a', azul: '#5fa8ff', rosa: '#ff7ac8', laranja: '#ff8a1f', roxo: '#a05cff', preto: '#2a1a3a', ciano: '#7fd3ff', dourado: '#ffd23a' };
const cor = (c, d = '#ffffff') => CORES[c] || c || d;
const FONT = "'HumorFont','Inter','Poppins','Montserrat','Arial Black','Segoe UI Black','DejaVu Sans',sans-serif";
function texto(p, x, y, s, fill, a = {}) {
  const t = el('text', Object.assign({ x, y, 'text-anchor': 'middle', 'font-size': s, 'font-weight': 900, 'font-family': FONT, fill, stroke: OUT, 'stroke-width': s * 0.2, 'paint-order': 'stroke', 'stroke-linejoin': 'round' }, a), p);
  return t;
}
function linhas(p, x, y, s, fill, txt, a) { const ls = String(txt).split('\n'); const t = texto(p, x, y - (ls.length - 1) * s * 0.5, s, fill, a); ls.forEach((l, i) => { const ts = el('tspan', { x, dy: i ? s * 1.05 : 0 }, t); ts.textContent = l; }); return t; }
function ponto(c, pos, d) { // 'topo' | 'centro' | 'baixo' | [fx,fy] | alvo
  if (Array.isArray(pos)) return { x: pos[0] * c.W, y: pos[1] * c.H };
  const m = { topo: [0.5, 0.2], centro: [0.5, 0.42], baixo: [0.5, 0.62], esq: [0.25, 0.4], dir: [0.75, 0.4], topo_esq: [0.25, 0.2], topo_dir: [0.75, 0.2] };
  const q = m[pos] || d; return { x: q[0] * c.W, y: q[1] * c.H };
}
function env(p, t, fi = 0.12, fo = 0.25) { const u = t - p.t0, r = p.t1 - t; return clamp(Math.min(u / fi, r / fo, 1)); }
function arco(cx, cy, r, a0, a1) { const x0 = cx + r * Math.cos(a0), y0 = cy + r * Math.sin(a0), x1 = cx + r * Math.cos(a1), y1 = cy + r * Math.sin(a1); return `M${x0} ${y0} A${r} ${r} 0 0 1 ${x1} ${y1}`; }
function singular(un) { const m = { vezes: 'vez', meses: 'mes', pecas: 'peca', 'peças': 'peça', 'calorias': 'caloria' }; const k = String(un).toLowerCase(); if (m[k]) return m[k]; return /[^s]s$/.test(un) && un.length > 3 ? un.slice(0, -1) : un; }
function fmt(v, dec) { return Number(v).toLocaleString('pt-BR', { minimumFractionDigits: dec || 0, maximumFractionDigits: dec || 0 }); }

const FX = {};
/* ---------------- efeitos de cena ---------------- */
FX.linhas_velocidade = (g, p, t, c) => {
  const a = env(p, t, .15, .3); if (a <= 0) return; const dir = p.dir || 'baixo', n = 18;
  for (let i = 0; i < n; i++) { const sp = (1800 + rnd(i + 9) * 1600) * c.k, len = (180 + rnd(i + 5) * 260) * c.k;
    if (dir === 'baixo' || dir === 'cima') { const x = rnd(i) * c.W, y = (((rnd(i + 2) * c.H * 2.2 + t * sp * (dir === 'baixo' ? 1 : -1)) % (c.H * 2.4)) + c.H * 2.4) % (c.H * 2.4) - c.H * 0.3; el('line', { x1: x, y1: y, x2: x, y2: y + len, stroke: '#fff', 'stroke-width': 6 * c.k, 'stroke-linecap': 'round', opacity: .45 * a }, g); }
    else { const y = rnd(i) * c.H, x = (((rnd(i + 2) * c.W * 2.2 + t * sp * (dir === 'dir' ? -1 : 1)) % (c.W * 2.4)) + c.W * 2.4) % (c.W * 2.4) - c.W * 0.3; el('line', { x1: x, y1: y, x2: x + len, y2: y, stroke: '#fff', 'stroke-width': 6 * c.k, 'stroke-linecap': 'round', opacity: .45 * a }, g); } }
};
FX.anel_choque = (g, p, t, c) => { const u = (t - p.t0) / (p.dur || 0.5); if (u < 0 || u > 1) return; const q = c.pos(p.alvo, p); const base = { x: q.x, y: q.y + (p.no_chao === false ? 0 : 0) };
  el('ellipse', { cx: base.x, cy: base.y, rx: (60 + u * 360) * c.k, ry: (14 + u * 70) * c.k, fill: 'none', stroke: cor(p.cor, '#fff'), 'stroke-width': (16 * (1 - u) + 2) * c.k, opacity: 1 - u }, g); };
FX.explosao = (g, p, t, c) => { const u = (t - p.t0) / (p.dur || 0.9); if (u < 0 || u > 1) return; const q0 = c.pos(p.alvo, p), q = { x: q0.x, y: q0.cy != null ? q0.cy : q0.y, h: q0.h }, R = Math.min(p.raio ? p.raio * c.k : 1e9, Math.max(170 * c.k, q0.h * 0.95));
  const k1 = E.out(clamp(u * 2.2)), pts = []; for (let i = 0; i < 24; i++) { const r = (i % 2 ? 0.55 : 1) * R * k1 * (0.85 + rnd(i) * 0.3); const a = i * Math.PI / 12; pts.push(`${(q.x + Math.cos(a) * r).toFixed(1)},${(q.y + Math.sin(a) * r).toFixed(1)}`); }
  if (u < .6) { el('polygon', { points: pts.join(' '), fill: '#ffd23a', stroke: OUT, 'stroke-width': 8 * c.k, opacity: 1 - clamp((u - .35) / .25) }, g); el('circle', { cx: q.x, cy: q.y, r: R * 0.45 * k1, fill: '#fff', opacity: 1 - clamp(u / .35) }, g); }
  for (let i = 0; i < 12; i++) { const a = rnd(i + 3) * Math.PI * 2, d = R * (0.4 + rnd(i + 8) * 1.2) * E.out(u); el('circle', { cx: q.x + Math.cos(a) * d, cy: q.y + Math.sin(a) * d - u * 40 * c.k, r: (14 + rnd(i) * 26) * c.k * (1 - u * 0.6), fill: i % 3 ? '#9aa3b8' : '#ff8a1f', stroke: OUT, 'stroke-width': 4 * c.k, opacity: 1 - clamp((u - .5) / .5) }, g); } };
FX.aura = (g, p, t, c) => { const a = env(p, t, .2, .3); if (a <= 0) return; const q = c.pos(p.alvo, p); const R = q.h * 0.62, cx = q.x, cy = q.y - q.h * 0.5, col = cor(p.cor, '#ffd23a'), col2 = p.cor2 ? cor(p.cor2) : '#ffffff';
  [[1.0, col], [0.7, col2]].forEach(([s, fl], j) => { const pts = []; const n = 16; for (let i = 0; i < n * 2; i++) { const ang = i * Math.PI / n, spike = i % 2 ? 0.62 : (1.12 + 0.28 * Math.sin(t * 22 + i * 1.7 + j * 2)); const r = R * s * spike * (j ? 0.8 : 1); pts.push(`${(cx + Math.cos(ang) * r * 0.82).toFixed(1)},${(cy + Math.sin(ang) * r).toFixed(1)}`); }
    el('polygon', { points: pts.join(' '), fill: fl, opacity: (j ? 0.55 : 0.85) * a, stroke: j ? 'none' : OUT, 'stroke-width': 6 * c.k, 'stroke-linejoin': 'round' }, g); }); };
FX.chuva = (g, p, t, c) => { const a = env(p, t, .3, .4); if (a <= 0) return; for (let i = 0; i < 40; i++) { const x = rnd(i) * c.W * 1.2, y = (((rnd(i + 4) * c.H + t * (1500 + rnd(i + 8) * 900) * c.k) % (c.H * 1.2)) - c.H * 0.1); el('line', { x1: x, y1: y, x2: x - 22 * c.k, y2: y + 90 * c.k, stroke: '#fff', 'stroke-width': 4 * c.k, 'stroke-linecap': 'round', opacity: .5 * a }, g); } };
FX.confete = (g, p, t, c) => { const a = env(p, t, .1, .5); if (a <= 0) return; const cs = ['#ff4d6d', '#ffd23a', '#3fc9b8', '#5fa8ff', '#a05cff', '#3fbf5a']; for (let i = 0; i < 46; i++) { const u = t - p.t0; const x = rnd(i) * c.W + Math.sin(u * 3 + i) * 40 * c.k, y = ((rnd(i + 7) * c.H * 0.4 - c.H * 0.1) + u * (380 + rnd(i + 2) * 420) * c.k) % (c.H * 1.1); el('rect', { x: -9 * c.k, y: -5 * c.k, width: 18 * c.k, height: 10 * c.k, fill: cs[i % cs.length], transform: `translate(${x} ${y}) rotate(${u * 300 + i * 40})`, opacity: a }, g); } };
FX.brilhos = (g, p, t, c) => { const a = env(p, t, .2, .3); if (a <= 0) return; const q = c.pos(p.alvo, p); for (let i = 0; i < 7; i++) { const ang = rnd(i) * Math.PI * 2, d = (0.45 + rnd(i + 4) * 0.5) * q.h, s = (14 + rnd(i + 2) * 22) * c.k * (0.5 + 0.5 * Math.sin(t * 8 + i * 2)); const x = q.x + Math.cos(ang) * d * 0.8, y = q.y - q.h * 0.5 + Math.sin(ang) * d; el('path', { d: `M${x} ${y - s} Q${x} ${y} ${x + s} ${y} Q${x} ${y} ${x} ${y + s} Q${x} ${y} ${x - s} ${y} Q${x} ${y} ${x} ${y - s} Z`, fill: '#ffe45c', stroke: OUT, 'stroke-width': 3 * c.k, opacity: a }, g); } };
FX.fumaca = (g, p, t, c) => { const a = env(p, t, .2, .5); if (a <= 0) return; const q = c.pos(p.alvo, p); for (let i = 0; i < 9; i++) { const u = ((t - p.t0) * 0.7 + i / 9) % 1; el('circle', { cx: q.x + Math.sin(i * 2.3 + u * 4) * 50 * c.k, cy: q.y - q.h * 0.4 - u * q.h * 0.9, r: (22 + u * 50) * c.k, fill: '#cfd3e0', stroke: OUT, 'stroke-width': 4 * c.k, opacity: 0.85 * (1 - u) * a }, g); } };
FX.raios = (g, p, t, c) => { const a = env(p, t, .3, .4); if (a <= 0) return; const cx = c.W / 2, cy = c.H * 0.46, rot = t * 6; for (let i = 0; i < 14; i++) { const an = (i * Math.PI / 7) + rot * Math.PI / 180; el('path', { d: `M${cx} ${cy} L${cx + Math.cos(an - .11) * c.W * 2} ${cy + Math.sin(an - .11) * c.W * 2} L${cx + Math.cos(an + .11) * c.W * 2} ${cy + Math.sin(an + .11) * c.W * 2} Z`, fill: cor(p.cor, '#fff'), opacity: 0.22 * a }, g); } };
FX.sombra_chao = () => {};

/* ---------------- texto e HUD (fora da camera) ---------------- */
FX.texto = (g, p, t, c) => { const u = t - p.t0; if (u < 0 || t > p.t1) return; const a = clamp(Math.min(1, (p.t1 - t) / 0.2)); const est = p.estilo || 'pop';
  const q = ponto(c, p.pos, [0.5, 0.22]); const s = (p.tam || 0.13) * c.U; let sc = E.back(clamp(u / 0.28)), rot = p.rot != null ? p.rot : -6, dx = 0, dy = 0;
  if (est === 'carimbo') { sc = 1 + (1 - E.out(clamp(u / 0.16))) * 1.4; rot = p.rot != null ? p.rot : -10; if (u < 0.3) { dx = Math.sin(u * 90) * 6 * c.k * (1 - u / 0.3); } }
  if (est === 'tremer') { dx = Math.sin(t * 70) * 7 * c.k; dy = Math.cos(t * 83) * 7 * c.k; }
  if (est === 'sobe') { dy = -u * 50 * c.k; }
  const gg = el('g', { transform: `translate(${q.x + dx} ${q.y + dy}) rotate(${rot}) scale(${Math.max(0.01, sc)})`, opacity: a }, g);
  const fill = cor(p.cor, est === 'carimbo' ? '#ff4d4d' : '#ffffff');
  gg.__fit = () => { const bb = gg.getBBox(), s0 = Math.max(0.01, sc), lim = c.W * 0.9; let ss = s0; if (bb.width * s0 > lim) ss = lim / bb.width; const hw = bb.width * ss / 2 * 1.04, m = c.W * 0.03; const cx = Math.min(c.W - m - hw, Math.max(m + hw, q.x + dx)); gg.setAttribute('transform', `translate(${cx} ${q.y + dy}) rotate(${rot}) scale(${ss})`); };
  if (est === 'carimbo') { const w = Math.max(...String(p.texto).split('\n').map(l => l.length)) * s * 0.62 + s * 0.6, h = s * (String(p.texto).split('\n').length) * 1.2 + s * 0.3; el('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: s * 0.18, fill: 'rgba(255,255,255,.92)', stroke: fill, 'stroke-width': s * 0.09 }, gg); linhas(gg, 0, s * 0.34, s, fill, p.texto, { stroke: 'none' }); }
  else linhas(gg, 0, s * 0.34, s, fill, p.texto);
  gg.__fit(); };
FX.selo = (g, p, t, c) => { const u = t - p.t0; if (u < 0 || t > p.t1) return; const a = clamp(Math.min(1, (p.t1 - t) / 0.2)), q = ponto(c, p.pos, [0.5, 0.16]); const s = (p.tam || 0.04) * c.U, w = String(p.texto).length * s * 0.72 + s * 1.2;
  const gg = el('g', { transform: `translate(${q.x} ${q.y}) rotate(${p.rot != null ? p.rot : 0}) scale(${E.back(clamp(u / 0.25))})`, opacity: a }, g);
  el('rect', { x: -w / 2, y: -s * 0.8, width: w, height: s * 1.6, rx: s * 0.8, fill: cor(p.cor, '#14102e'), stroke: '#fff', 'stroke-width': s * 0.12 }, gg); texto(gg, 0, s * 0.36, s, cor(p.cor_texto, '#fff'), { stroke: 'none' }).textContent = String(p.texto).toUpperCase(); };
FX.contador = (g, p, t, c) => { const u = t - p.t0; if (u < 0 || t > p.t1 + (p.fica || 0)) return; const dur = Math.max(0.2, (p.dur_cont || (p.t1 - p.t0)) * 0.8); const v = lerp(p.de || 0, p.ate || 0, E.out(clamp(u / dur)));
  const q = ponto(c, p.pos, [0.5, 0.2]), s = (p.tam || 0.15) * c.U; const gg = el('g', { transform: `translate(${q.x} ${q.y}) scale(${E.back(clamp(u / 0.3))})` }, g);
  const pulso = 1 + 0.04 * Math.sin(t * 14) * (u < dur ? 1 : 0); gg.setAttribute('transform', gg.getAttribute('transform') + ` scale(${pulso})`);
  if (p.rotulo) texto(gg, 0, -s * 0.78, s * 0.3, '#fff', {}).textContent = String(p.rotulo).toUpperCase();
  texto(gg, 0, s * 0.34, s, cor(p.cor, '#ffffff')).textContent = (p.prefixo || '') + fmt(v, p.casas || 0) + (p.unidade ? ' ' + (Math.round(v) === 1 && !(p.casas > 0) ? singular(p.unidade) : p.unidade) : ''); };
FX.medidor = (g, p, t, c) => { const u = t - p.t0; if (u < 0 || t > p.t1 + (p.fica || 0)) return; const q = ponto(c, p.pos, [0.5, 0.26]), r = (p.tam || 0.26) * c.U; const v = lerp(p.de != null ? p.de : 0, p.ate != null ? p.ate : 1, E.out(clamp(u / Math.max(0.3, (p.t1 - p.t0) * 0.7))));
  const gg = el('g', { transform: `translate(${q.x} ${q.y}) scale(${E.back(clamp(u / 0.3))})` }, g);
  [['#3fd36a', 0], ['#ffd21f', 1], ['#ff4d4d', 2]].forEach(([cc, i]) => { const a0 = Math.PI + i * Math.PI / 3 + 0.02, a1 = Math.PI + (i + 1) * Math.PI / 3 - 0.02; el('path', { d: arco(0, 0, r, a0, a1), fill: 'none', stroke: OUT, 'stroke-width': r * 0.3, 'stroke-linecap': 'butt' }, gg); el('path', { d: arco(0, 0, r, a0, a1), fill: 'none', stroke: cc, 'stroke-width': r * 0.2 }, gg); });
  const ang = Math.PI + clamp(v) * Math.PI + Math.sin(t * 30) * 0.01; el('line', { x1: 0, y1: 0, x2: Math.cos(ang) * r * 0.9, y2: Math.sin(ang) * r * 0.9, stroke: OUT, 'stroke-width': r * 0.1, 'stroke-linecap': 'round' }, gg); el('line', { x1: 0, y1: 0, x2: Math.cos(ang) * r * 0.9, y2: Math.sin(ang) * r * 0.9, stroke: '#fff', 'stroke-width': r * 0.05, 'stroke-linecap': 'round' }, gg); el('circle', { r: r * 0.1, fill: '#fff', stroke: OUT, 'stroke-width': r * 0.04 }, gg);
  if (p.rotulo) texto(gg, 0, r * 0.4, r * 0.2, '#fff').textContent = String(p.rotulo).toUpperCase(); };
FX.barra = (g, p, t, c) => { const u = t - p.t0; if (u < 0 || t > p.t1 + (p.fica || 0)) return; const q = ponto(c, p.pos, [0.5, 0.2]), w = (p.larg || 0.74) * c.U, h = w * 0.09; const v = lerp(p.de != null ? p.de : 0, p.ate != null ? p.ate : 1, E.out(clamp(u / Math.max(0.3, (p.t1 - p.t0) * 0.75))));
  const gg = el('g', { transform: `translate(${q.x} ${q.y}) scale(${E.back(clamp(u / 0.3))})` }, g);
  if (p.rotulo) texto(gg, 0, -h * 0.9, h * 0.8, '#fff').textContent = String(p.rotulo).toUpperCase();
  el('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: h / 2, fill: '#14102e', stroke: '#fff', 'stroke-width': h * 0.1 }, gg);
  const f = Math.max(0.001, clamp(v)) * (w - h * 0.3); el('rect', { x: -w / 2 + h * 0.15, y: -h / 2 + h * 0.15, width: f, height: h * 0.7, rx: h * 0.35, fill: cor(p.cor, v < .25 ? '#ff4d4d' : '#3fd36a') }, gg);
  texto(gg, 0, h * 0.2, h * 0.5, '#fff', { 'stroke-width': h * 0.08 }).textContent = fmt(clamp(v) * 100, 0) + '%'; };
FX.comentario = (g, p, t, c) => { const u = t - p.t0; if (u < 0 || t > p.t1 + (p.fica || 0)) return; const q = ponto(c, p.pos, [0.5, 0.24]), w = 0.8 * c.U, h = w * 0.15, s = h * 0.36;
  const gg = el('g', { transform: `translate(${q.x} ${q.y}) scale(${E.back(clamp(u / 0.3))})` }, g);
  texto(gg, 0, -h * 0.85, s * 1.6, '#fff').textContent = (p.titulo || 'COMENTA').toUpperCase();
  el('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: h / 2, fill: '#fff', stroke: OUT, 'stroke-width': s * 0.18 }, gg); el('circle', { cx: -w / 2 + h * 0.5, cy: 0, r: h * 0.28, fill: '#5fa8ff', stroke: OUT, 'stroke-width': s * 0.14 }, gg);
  el('rect', { x: -w / 2 + h * 0.95, y: -h * 0.26, width: w * 0.55, height: h * 0.52, rx: h * 0.26, fill: '#eef2fb' }, gg);
  const full = String(p.texto || '').toUpperCase(), n = Math.floor(clamp((u - 0.35) / 0.8) * full.length), caret = (Math.floor(t * 3) % 2 === 0 && n < full.length + 6) ? '|' : '';
  const tx = texto(gg, -w / 2 + h * 1.15, s * 0.36, s, '#2a1a3a', { 'text-anchor': 'start', stroke: 'none' }); tx.textContent = full.slice(0, n) + caret;
  el('circle', { cx: w / 2 - h * 0.5, cy: 0, r: h * 0.32, fill: '#ff4d6d', stroke: OUT, 'stroke-width': s * 0.14 }, gg); el('path', { d: `M${w / 2 - h * 0.6} ${-h * 0.14} L${w / 2 - h * 0.34} 0 L${w / 2 - h * 0.6} ${h * 0.14} Z`, fill: '#fff' }, gg);
  if (p.bolhas !== false && u > 1.3) { const cs = ['#ffd23a', '#7fd3ff', '#ff7ac8', '#3fd36a']; for (let i = 0; i < 7; i++) { const v = ((u - 1.3) * 0.9 + i * 0.37) % 1.6; const x = (rnd(i) - 0.5) * w * 0.9, y = h * 1.2 + (rnd(i + 3)) * h * 2 - v * h * 0.8; const pw = full.length * s * 0.62 + s * 1.4; const b = el('g', { transform: `translate(${x} ${y}) rotate(${(rnd(i + 7) - 0.5) * 16})`, opacity: clamp(Math.min(v / 0.15, (1.6 - v) / 0.4)) }, gg); el('rect', { x: -pw / 2, y: -s * 0.8, width: pw, height: s * 1.6, rx: s * 0.8, fill: cs[i % 4], stroke: OUT, 'stroke-width': s * 0.14 }, b); texto(b, 0, s * 0.34, s * 0.9, '#2a1a3a', { stroke: 'none' }).textContent = full; } } };
FX.seta = (g, p, t, c) => { const u = t - p.t0; if (u < 0 || t > p.t1) return; const q1 = c.pos(p.alvo, p, true), q = q1 ? { x: q1.x, y: (q1.top != null ? q1.top : q1.y) - 0.015 * c.H } : ponto(c, p.pos, [0.5, 0.4]); const s = (p.tam || 0.1) * c.U, bob = Math.sin(t * 9) * s * 0.12; const dir = { baixo: 0, dir: -90, cima: 180, esq: 90 }[p.dir || 'baixo'];
  const gg = el('g', { transform: `translate(${q.x} ${q.y + bob}) rotate(${dir}) scale(${E.back(clamp(u / 0.25))})`, opacity: clamp((p.t1 - t) / 0.2) }, g); el('path', { d: `M${-s * .22} ${-s * 1.2} h${s * .44} v${s * .7} h${s * .3} L0 0 L${-s * .52} ${-s * .5} h${s * .3} Z`, fill: cor(p.cor, '#ff4d4d'), stroke: OUT, 'stroke-width': s * 0.08, 'stroke-linejoin': 'round' }, gg); };
FX.tela_texto = FX.texto;
G.HUMOR_FX = { FX, COR: CORES, cor, texto, FONT, E, clamp, lerp, rnd, el };
})(window);
