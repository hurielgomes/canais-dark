/* elementos.js - pecas visuais parametrizadas ("elementos") que a direcao pode usar quando o ASSUNTO pede:
 * calendario, grade, relogio, nivel, termometro, placar, manchete, tela_celular, linha_do_tempo, lista, balao, titulo, cartao, enquete.
 * Cada uma: FX[tipo](g, p, t, c) (mesmo contrato de fx.js). Tempos p.t0/p.t1 em segundos; p.pos fracoes da tela; p.tam fracao da menor dimensao;
 * p.grande (cena com foco "elemento") amplia e centraliza. Nenhuma e obrigatoria. */
(function (G) {
const { FX, E, clamp, lerp, rnd, el, cor, texto, COR } = G.HUMOR_FX;
const OUT = '#2a1a3a';
const ap = (a, b) => (a != null ? a : b);
function pos(c, p, d, dg) { const q = p.pos || (p.grande ? (dg || [0.5, 0.38]) : d); return { x: q[0] * c.W, y: q[1] * c.H }; }
function vivo(p, t, cauda) { return t >= p.t0 && t <= p.t1 + ap(p.fica, cauda != null ? cauda : 0.6); }
function ent(p, t) { return Math.max(0.001, E.back(clamp((t - p.t0) / 0.3))); }
function saida(p, t, cauda) { const fim = p.t1 + ap(p.fica, cauda != null ? cauda : 0.6); return clamp((fim - t) / 0.25); }
// 'chaves' = [{t0, v}]: o valor do elemento acompanha a narracao (ex.: calendario no dia 30 quando a fala diz "dia trinta"); interpola entre as chaves
function chave(p, t, v0) {
  const ks = p.chaves; if (!ks || !ks.length) return null; const a = [{ t0: p.t0, v: v0 }].concat(ks.slice().sort((x, y) => x.t0 - y.t0));
  if (t <= a[0].t0) return a[0].v; for (let i = 1; i < a.length; i++) if (t <= a[i].t0) { const u = clamp((t - a[i - 1].t0) / Math.max(0.05, a[i].t0 - a[i - 1].t0)); return lerp(a[i - 1].v, a[i].v, E.inout(u)); } return a[a.length - 1].v;
}
function prog(p, t, atraso = 0.35) { return E.inout(clamp((t - p.t0 - atraso) / Math.max(0.3, (p.t1 - p.t0) - atraso))); }
function card(g, w, h, fill = '#fff', stroke = OUT, sw) { return el('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: Math.min(w, h) * 0.07, fill, stroke, 'stroke-width': sw || Math.min(w, h) * 0.018 }, g); }
function T(g, x, y, s, fill, txt, a) { const e = texto(g, x, y, s, fill, a || {}); e.textContent = txt; return e; }
function grupo(g, c, p, x, y, esc, t, cauda) { const s = ent(p, t) * esc, gg = el('g', { transform: `translate(${x} ${y}) scale(${s.toFixed(3)})`, opacity: saida(p, t, cauda) }, g); gg.__q = { x, y }; gg.__esc = esc; gg.__s = s; return gg; }
function fit(gg, c) {   // mantem o elemento inteiro dentro da tela (margens) e acima da legenda
  const b = gg.getBBox(), q = gg.__q, e = gg.__esc, m = 0.03; if (!b.width) return;
  const l = q.x + b.x * e, r = q.x + (b.x + b.width) * e, tp = q.y + b.y * e, bt = q.y + (b.y + b.height) * e;
  const dx = Math.max(0, m * c.W - l) - Math.max(0, r - (1 - m) * c.W), dy = Math.max(0, 0.03 * c.H - tp) - Math.max(0, bt - 0.8 * c.H);
  gg.setAttribute('transform', `translate(${q.x + dx} ${q.y + dy}) scale(${gg.__s.toFixed(3)})`);
}
function quebrar(s, n) { const out = []; let l = ''; String(s).split(' ').forEach(w => { if ((l + ' ' + w).trim().length > n && l) { out.push(l); l = w; } else l = (l + ' ' + w).trim(); }); if (l) out.push(l); return out; }

function icone(g, k, x, y, s, fill, sw) {
  const w = sw || s * 0.09, o = { fill, stroke: OUT, 'stroke-width': w, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' };
  if (k === 'quadrado') el('rect', Object.assign({ x: x - s / 2, y: y - s / 2, width: s, height: s, rx: s * 0.18 }, o), g);
  else if (k === 'gota') el('path', Object.assign({ d: `M${x} ${y - s * 0.55} C${x - s * 0.62} ${y + s * 0.05} ${x - s * 0.4} ${y + s * 0.55} ${x} ${y + s * 0.55} C${x + s * 0.4} ${y + s * 0.55} ${x + s * 0.62} ${y + s * 0.05} ${x} ${y - s * 0.55} Z` }, o), g);
  else if (k === 'pessoa') { el('circle', Object.assign({ cx: x, cy: y - s * 0.27, r: s * 0.2 }, o), g); el('rect', Object.assign({ x: x - s * 0.28, y: y - s * 0.03, width: s * 0.56, height: s * 0.55, rx: s * 0.2 }, o), g); }
  else if (k === 'estrela') { const pts = []; for (let i = 0; i < 10; i++) { const r = i % 2 ? s * 0.22 : s * 0.55, a = (-90 + i * 36) * Math.PI / 180; pts.push(`${(x + Math.cos(a) * r).toFixed(1)},${(y + Math.sin(a) * r).toFixed(1)}`); } el('polygon', Object.assign({ points: pts.join(' ') }, o), g); }
  else if (k === 'coracao') el('path', Object.assign({ d: `M${x} ${y + s * 0.5} C${x - s * 0.9} ${y - s * 0.05} ${x - s * 0.5} ${y - s * 0.62} ${x} ${y - s * 0.2} C${x + s * 0.5} ${y - s * 0.62} ${x + s * 0.9} ${y - s * 0.05} ${x} ${y + s * 0.5} Z` }, o), g);
  else if (k === 'raio') el('polygon', Object.assign({ points: `${x + s * 0.1},${y - s * 0.55} ${x - s * 0.35},${y + s * 0.08} ${x - s * 0.02},${y + s * 0.08} ${x - s * 0.12},${y + s * 0.55} ${x + s * 0.38},${y - s * 0.12} ${x + s * 0.05},${y - s * 0.12}` }, o), g);
  else if (k === 'moeda') { el('circle', Object.assign({ cx: x, cy: y, r: s * 0.5 }, o), g); el('circle', { cx: x, cy: y, r: s * 0.3, fill: 'none', stroke: OUT, 'stroke-width': w * 0.7 }, g); }
  else if (k === 'x') el('path', { d: `M${x - s * 0.4} ${y - s * 0.4} L${x + s * 0.4} ${y + s * 0.4} M${x + s * 0.4} ${y - s * 0.4} L${x - s * 0.4} ${y + s * 0.4}`, fill: 'none', stroke: fill, 'stroke-width': s * 0.16, 'stroke-linecap': 'round' }, g);
  else if (k === 'check') el('path', { d: `M${x - s * 0.4} ${y} L${x - s * 0.1} ${y + s * 0.32} L${x + s * 0.42} ${y - s * 0.34}`, fill: 'none', stroke: fill, 'stroke-width': s * 0.18, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
  else el('circle', Object.assign({ cx: x, cy: y, r: s * 0.5 }, o), g);
}

/* ---- calendario: N dias que vao sendo marcados (riscados, pintados ou com icone) ---- */
FX.calendario = (g, p, t, c) => {
  if (!vivo(p, t, 4)) return; const N = Math.max(1, Math.min(120, p.dias || 30)), cols = p.cols || (p.grande ? (N <= 31 ? 7 : 10) : (N <= 60 ? Math.ceil(N / 3) : N <= 100 ? 20 : 25)), rows = Math.ceil(N / cols), esc = p.grande ? 1.3 : 1;
  const cell = Math.min((p.tam || 0.66) * c.U / (cols + 0.5), 0.12 * c.U), wC = cell * (cols + 0.5), hC = rows * cell + cell * 2.1, q = pos(c, p, [0.5, 0.2]);
  const gg = grupo(g, c, p, q.x, q.y, esc, t, 4); card(gg, wC, hC, '#fffdf5');
  el('rect', { x: -wC / 2, y: -hC / 2, width: wC, height: cell * 1.5, rx: cell * 0.3, fill: cor(p.cor_cabecalho, '#ff4d6d'), stroke: OUT, 'stroke-width': wC * 0.012 }, gg);
  const u = prog(p, t), ck = chave(p, t, p.de || 0), k = Math.floor((ck != null ? ck : lerp(p.de || 0, p.ate != null ? p.ate : N, u)) + 1e-6), modo = p.marcar || 'x';
  T(gg, -wC / 2 + cell * 0.4, -hC / 2 + cell * 1.08, cell * 0.8, '#fff', String(p.titulo || 'CALENDARIO').toUpperCase(), { 'text-anchor': 'start', 'stroke-width': cell * 0.14 });
  T(gg, wC / 2 - cell * 0.4, -hC / 2 + cell * 1.08, cell * 0.8, '#ffe45c', `DIA ${Math.max(0, Math.min(N, k))}`, { 'text-anchor': 'end', 'stroke-width': cell * 0.14 });
  const x0 = -wC / 2 + cell * 0.75, y0 = -hC / 2 + cell * 2.2;
  for (let i = 0; i < N; i++) {
    const cx = x0 + (i % cols) * cell, cy = y0 + Math.floor(i / cols) * cell, feito = i < k;
    el('rect', { x: cx - cell * 0.42, y: cy - cell * 0.42, width: cell * 0.84, height: cell * 0.84, rx: cell * 0.12, fill: feito && modo === 'pintar' ? cor(p.cor, '#5fa8ff') : '#fff', stroke: OUT, 'stroke-width': cell * (i === k - 1 ? 0.1 : 0.04), opacity: feito ? 1 : 0.9 }, gg);
    if (N <= 31) T(gg, cx, cy + cell * 0.16, cell * 0.42, feito ? '#fff' : OUT, String(i + 1), { 'stroke-width': feito ? cell * 0.07 : 0, stroke: feito ? OUT : 'none' });
    if (feito && modo === 'x') icone(gg, 'x', cx, cy, cell * 0.8, cor(p.cor, '#e63946'));
    if (feito && modo === 'icone') icone(gg, p.icone || 'gota', cx, cy, cell * 0.62, cor(p.cor, '#5fa8ff'));
  }
};
/* ---- grade: N icones que vao enchendo (pessoas, gotas, moedas, quadrados...) ---- */
FX.grade = (g, p, t, c) => {
  if (!vivo(p, t, 4)) return; const N = Math.max(1, Math.min(150, p.n || 24)), cols = p.cols || Math.ceil(Math.sqrt(N * (p.grande ? 1.4 : 3))), rows = Math.ceil(N / cols), esc = p.grande ? 1.25 : 1;
  const cell = Math.min((p.tam || 0.7) * c.U / (cols + 0.4), 0.17 * c.U), wC = cell * (cols + 0.4), hC = rows * cell + cell * (p.titulo ? 1.9 : 0.8), q = pos(c, p, [0.5, 0.21]);
  const gg = grupo(g, c, p, q.x, q.y, esc, t, 4); card(gg, wC, hC, 'rgba(20,16,46,0.88)', '#fff');
  const ck = chave(p, t, p.de || 0), k = Math.floor((ck != null ? ck : lerp(p.de || 0, p.ate != null ? p.ate : N, prog(p, t))) + 1e-6);
  if (p.titulo) T(gg, 0, -hC / 2 + cell * 1.15, cell * 0.7, '#fff', String(p.titulo).toUpperCase(), { 'stroke-width': cell * 0.12 });
  const x0 = -wC / 2 + cell * 0.7, y0 = -hC / 2 + cell * (p.titulo ? 2.25 : 0.95);
  for (let i = 0; i < N; i++) { const feito = i < k, x = x0 + (i % cols) * cell, y = y0 + Math.floor(i / cols) * cell; if (feito) icone(gg, p.icone || 'circulo', x, y, cell * 0.78, cor(p.cor, '#ff7a3d')); else el('circle', { cx: x, cy: y, r: cell * 0.3, fill: '#fff', opacity: 0.18 }, gg); }
  if (p.mostrar_total !== false) T(gg, 0, hC / 2 - cell * 0.1, cell * 0.55, '#ffe45c', `${Math.min(N, k).toLocaleString('pt-BR')}${p.unidade ? ' ' + p.unidade : ''}`, { 'stroke-width': cell * 0.1 }).setAttribute('opacity', 0.95);
};
/* ---- relogio: ponteiros andando de uma hora a outra ---- */
FX.relogio = (g, p, t, c) => {
  if (!vivo(p, t, 4)) return; const r = (p.tam || 0.2) * c.U * (p.grande ? 1.5 : 1), q = pos(c, p, [0.8, 0.17], [0.5, 0.36]);
  const gg = grupo(g, c, p, q.x, q.y, 1, t, 4); const d = p.de || [3, 0], a = p.ate || [3, 30], h0 = d[0] % 12 + d[1] / 60, h1 = a[0] % 12 + a[1] / 60 + (p.voltas || 0) * 12, hh = lerp(h0, h1, prog(p, t));
  el('circle', { r: r * 1.06, fill: '#fff', stroke: OUT, 'stroke-width': r * 0.09 }, gg);
  for (let i = 0; i < 12; i++) { const an = i * Math.PI / 6; el('line', { x1: Math.sin(an) * r * 0.82, y1: -Math.cos(an) * r * 0.82, x2: Math.sin(an) * r * (i % 3 ? 0.92 : 0.96), y2: -Math.cos(an) * r * (i % 3 ? 0.92 : 0.96), stroke: OUT, 'stroke-width': r * (i % 3 ? 0.04 : 0.07), 'stroke-linecap': 'round' }, gg); }
  const ah = hh / 12 * Math.PI * 2, am = (hh % 1) * Math.PI * 2;
  el('line', { x1: 0, y1: 0, x2: Math.sin(ah) * r * 0.5, y2: -Math.cos(ah) * r * 0.5, stroke: OUT, 'stroke-width': r * 0.1, 'stroke-linecap': 'round' }, gg);
  el('line', { x1: 0, y1: 0, x2: Math.sin(am) * r * 0.78, y2: -Math.cos(am) * r * 0.78, stroke: '#e63946', 'stroke-width': r * 0.06, 'stroke-linecap': 'round' }, gg); el('circle', { r: r * 0.07, fill: OUT }, gg);
  if (p.digital !== false) { const H = Math.floor(hh) % 12 || 12, M = Math.floor((hh % 1) * 60); T(gg, 0, r * 1.55, r * 0.4, '#fff', `${H}:${String(M).padStart(2, '0')}${p.rotulo ? ' ' + p.rotulo : ''}`, { 'stroke-width': r * 0.07 }); }
};
/* ---- nivel: agua (ou outro liquido) subindo na tela ou numa caixa ---- */
FX.nivel = (g, p, t, c) => {
  if (!vivo(p, t, 4)) return; const ck = chave(p, t, p.de || 0), lv = ck != null ? ck : lerp(p.de || 0, ap(p.ate, 1), prog(p, t)), col = cor(p.cor, '#3b9bff'), a = saida(p, t, 4);
  if ((p.onde || 'tela') === 'tela') {
    const y = c.H * (1 - clamp(lv)), w = c.W * 1.2; let d = `M${-0.1 * c.W} ${c.H + 20} L${-0.1 * c.W} ${y}`; for (let i = 0; i <= 24; i++) d += ` L${(-0.1 + i * 1.2 / 24) * c.W} ${y + Math.sin(t * 3 + i * 0.7) * c.H * 0.006}`; d += ` L${1.1 * c.W} ${c.H + 20} Z`;
    el('path', { d, fill: col, opacity: ap(p.opacidade, 0.5) * a }, g); el('path', { d: `M${-0.1 * c.W} ${y} ` + Array.from({ length: 25 }, (_, i) => `L${(-0.1 + i * 1.2 / 24) * c.W} ${y + Math.sin(t * 3 + i * 0.7) * c.H * 0.006}`).join(' '), fill: 'none', stroke: '#fff', 'stroke-width': 5 * c.k, opacity: 0.7 * a }, g);
    for (let i = 0; i < 14; i++) { const bx = rnd(i) * c.W, by = c.H - ((rnd(i + 3) * 0.9 + t * 0.12 * (0.6 + rnd(i + 9))) % 1) * (c.H - y); if (by > y) el('circle', { cx: bx, cy: by, r: (4 + rnd(i + 7) * 8) * c.k, fill: '#fff', opacity: 0.25 * a }, g); }
    if (p.rotulo !== false && p.rotulo) { const gg = el('g', { transform: `translate(${c.W * 0.5} ${Math.max(c.H * 0.1, y - c.H * 0.03)})` }, g); T(gg, 0, 0, 0.06 * c.U, '#fff', `${p.rotulo}`, { 'stroke-width': 0.012 * c.U }); }
    return;
  }
  const q = pos(c, p, [0.5, 0.25], [0.5, 0.38]), w = (p.tam || 0.34) * c.U * (p.grande ? 1.5 : 1), h = w * 1.25, gg = grupo(g, c, p, q.x, q.y, 1, t, 4);
  const cp = 'cp' + Math.floor(Math.random() * 1e9), df = el('defs', {}, gg), cl = el('clipPath', { id: cp }, df); el('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: w * 0.08 }, cl);
  el('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: w * 0.08, fill: '#eaf4ff' }, gg);
  const cg = el('g', { 'clip-path': `url(#${cp})` }, gg), y = h / 2 - h * clamp(lv); el('rect', { x: -w / 2, y, width: w, height: h, fill: col, opacity: 0.85 }, cg); el('path', { d: `M${-w / 2} ${y} ` + Array.from({ length: 13 }, (_, i) => `L${-w / 2 + i * w / 12} ${y + Math.sin(t * 4 + i) * h * 0.012}`).join(' '), fill: 'none', stroke: '#fff', 'stroke-width': w * 0.015 }, cg);
  el('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: w * 0.08, fill: 'none', stroke: OUT, 'stroke-width': w * 0.03 }, gg);
  T(gg, 0, h / 2 + w * 0.2, w * 0.17, '#fff', `${Math.round(clamp(lv) * 100)}%${p.rotulo ? ' ' + p.rotulo : ''}`, { 'stroke-width': w * 0.03 });
};
/* ---- termometro ---- */
FX.termometro = (g, p, t, c) => {
  if (!vivo(p, t, 4)) return; const q = pos(c, p, [0.84, 0.36], [0.5, 0.38]), h = (p.tam || 0.34) * c.U * (p.grande ? 1.5 : 1), w = h * 0.2, gg = grupo(g, c, p, q.x, q.y, 1, t, 4), ck = chave(p, t, p.de || 0), lv = ck != null ? ck : lerp(p.de || 0, ap(p.ate, 1), prog(p, t));
  const col = lv < 0.4 ? '#5fa8ff' : lv < 0.75 ? '#ffb02e' : '#e63946';
  el('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: w / 2, fill: '#fff', stroke: OUT, 'stroke-width': w * 0.12 }, gg); el('circle', { cx: 0, cy: h / 2 + w * 0.3, r: w * 0.95, fill: col, stroke: OUT, 'stroke-width': w * 0.12 }, gg);
  el('rect', { x: -w * 0.22, y: h / 2 - h * clamp(lv), width: w * 0.44, height: h * clamp(lv) + w * 0.4, rx: w * 0.2, fill: col }, gg);
  for (let i = 0; i <= 4; i++) el('line', { x1: w / 2 + w * 0.1, y1: h / 2 - h * i / 4, x2: w / 2 + w * 0.45, y2: h / 2 - h * i / 4, stroke: OUT, 'stroke-width': w * 0.07, 'stroke-linecap': 'round' }, gg);
  if (p.rotulo != null) T(gg, 0, -h / 2 - w * 0.5, w * 0.8, col === '#e63946' ? '#ff8a8a' : '#fff', String(p.rotulo), { 'stroke-width': w * 0.13 });
};
/* ---- placar ---- */
FX.placar = (g, p, t, c) => {
  if (!vivo(p, t, 4)) return; const q = pos(c, p, [0.5, 0.17], [0.5, 0.36]), w = (p.tam || 0.72) * c.U * (p.grande ? 1.1 : 1), h = w * 0.3, gg = grupo(g, c, p, q.x, q.y, 1, t, 4), u = prog(p, t);
  card(gg, w, h, '#14102e', '#fff'); const L = p.esq || {}, R = p.dir || {};
  const val = o => Math.round(lerp(o.de || 0, ap(o.ate, o.de || 0), u));
  T(gg, -w * 0.26, -h * 0.22, h * 0.2, '#ffe45c', String(L.nome || 'A').toUpperCase(), { 'stroke-width': h * 0.03 }); T(gg, w * 0.26, -h * 0.22, h * 0.2, '#ff8a8a', String(R.nome || 'B').toUpperCase(), { 'stroke-width': h * 0.03 });
  T(gg, -w * 0.26, h * 0.3, h * 0.5, '#fff', String(val(L)), { 'stroke-width': h * 0.05 }); T(gg, w * 0.26, h * 0.3, h * 0.5, '#fff', String(val(R)), { 'stroke-width': h * 0.05 }); T(gg, 0, h * 0.28, h * 0.38, '#9aa3b8', 'x', { 'stroke-width': 0 });
};
/* ---- manchete (jornal) ---- */
FX.manchete = (g, p, t, c) => {
  if (!vivo(p, t, 0.6)) return; const q = pos(c, p, [0.5, 0.26], [0.5, 0.36]), w = (p.tam || 0.84) * c.U * (p.grande ? 1.1 : 1), lin = quebrar(String(p.texto || '').toUpperCase(), 18), h = w * (0.42 + 0.09 * lin.length), u = clamp((t - p.t0) / 0.35);
  const gg = el('g', { transform: `translate(${q.x + (1 - E.out(u)) * c.W} ${q.y}) rotate(${-4 + (1 - E.out(u)) * 8}) scale(${p.grande ? 1.1 : 1})`, opacity: saida(p, t, 0.6) }, g);
  card(gg, w, h, '#f3ead3'); T(gg, 0, -h / 2 + w * 0.1, w * 0.075, OUT, String(p.fonte || 'O JORNAL').toUpperCase(), { stroke: 'none' }); el('line', { x1: -w * 0.42, y1: -h / 2 + w * 0.14, x2: w * 0.42, y2: -h / 2 + w * 0.14, stroke: OUT, 'stroke-width': w * 0.008 }, gg);
  lin.forEach((l, i) => T(gg, 0, -h / 2 + w * (0.26 + i * 0.1), w * 0.086, '#b3262e', l, { stroke: 'none' }));
  if (p.sub) quebrar(String(p.sub), 34).slice(0, 2).forEach((l, i) => T(gg, 0, h / 2 - w * (0.09 - i * 0.045), w * 0.04, '#4a4a55', l, { stroke: 'none', 'font-weight': 700 }));
};
/* ---- tela de celular com conversa ---- */
FX.tela_celular = (g, p, t, c) => {
  if (!vivo(p, t, 3)) return; const q = pos(c, p, [0.5, 0.36], [0.5, 0.4]), w = (p.tam || 0.5) * c.U * (p.grande ? 1.25 : 1), h = w * 1.85, gg = grupo(g, c, p, q.x, q.y, 1, t, 3);
  card(gg, w, h, '#1c1c28', '#fff', w * 0.025); el('rect', { x: -w * 0.44, y: -h * 0.44, width: w * 0.88, height: h * 0.88, rx: w * 0.05, fill: '#e8eef7' }, gg); el('rect', { x: -w * 0.44, y: -h * 0.44, width: w * 0.88, height: h * 0.09, rx: w * 0.05, fill: '#5b8def' }, gg);
  T(gg, 0, -h * 0.44 + h * 0.062, w * 0.07, '#fff', String(p.titulo || 'Grupo').slice(0, 22), { 'stroke-width': 0 });
  const ms = (p.mensagens || []).filter(m => t >= (m.t0 != null ? m.t0 : p.t0)); let y = -h * 0.3;
  ms.slice(-6).forEach((m, i) => { const eu = m.de === 'eu', lin = quebrar(String(m.texto), 16), bh = w * (0.1 + 0.07 * lin.length), bw = w * 0.62, k = E.back(clamp((t - (m.t0 != null ? m.t0 : p.t0)) / 0.25));
    const bx = eu ? w * 0.4 - bw : -w * 0.4; const b = el('g', { transform: `translate(${bx + bw / 2} ${y + bh / 2}) scale(${Math.max(0.01, k)})` }, gg);
    el('rect', { x: -bw / 2, y: -bh / 2, width: bw, height: bh, rx: w * 0.04, fill: eu ? '#8be28b' : '#fff', stroke: OUT, 'stroke-width': w * 0.012 }, b); lin.forEach((l, j) => T(b, 0, -bh / 2 + w * (0.075 + j * 0.065), w * 0.055, OUT, l, { stroke: 'none', 'font-weight': 700 })); y += bh + w * 0.03; });
};
/* ---- linha do tempo ---- */
FX.linha_do_tempo = (g, p, t, c) => {
  if (!vivo(p, t, 4)) return; const q = pos(c, p, [0.5, 0.17], [0.5, 0.36]), w = (p.tam || 0.84) * c.U * (p.grande ? 1.1 : 1), gg = grupo(g, c, p, q.x, q.y, 1, t, 4), u = prog(p, t);
  const ms = (p.marcos || []).map((m, i, a) => typeof m === 'string' ? { rot: m, pos: a.length > 1 ? i / (a.length - 1) : 0.5 } : Object.assign({ pos: a.length > 1 ? i / (a.length - 1) : 0.5 }, m));
  el('line', { x1: -w / 2, y1: 0, x2: w / 2, y2: 0, stroke: '#fff', 'stroke-width': w * 0.014, 'stroke-linecap': 'round', opacity: 0.9 }, gg); el('line', { x1: -w / 2, y1: 0, x2: -w / 2 + w * u, y2: 0, stroke: cor(p.cor, '#ffd23a'), 'stroke-width': w * 0.022, 'stroke-linecap': 'round' }, gg);
  ms.forEach((m, i) => { const x = -w / 2 + w * m.pos, on = u >= m.pos - 1e-6; el('circle', { cx: x, cy: 0, r: w * (on ? 0.022 : 0.015), fill: on ? cor(p.cor, '#ffd23a') : '#fff', stroke: OUT, 'stroke-width': w * 0.007 }, gg); if (on || p.mostrar_todos) T(gg, x, (i % 2 ? 1 : -1) * w * 0.07 + (i % 2 ? w * 0.03 : 0), w * 0.04, '#fff', String(m.rot).toUpperCase(), { 'stroke-width': w * 0.008 }); });
  icone(gg, p.icone || 'circulo', -w / 2 + w * u, 0, w * 0.045, '#fff');
};
/* ---- lista (checklist) ---- */
FX.lista = (g, p, t, c) => {
  if (!vivo(p, t, 4)) return; const its = p.itens || [], q = pos(c, p, [0.5, 0.26], [0.5, 0.38]), w = (p.tam || 0.78) * c.U * (p.grande ? 1.2 : 1), lh = w * 0.13, h = lh * (its.length + (p.titulo ? 1.4 : 0.6)), gg = grupo(g, c, p, q.x, q.y, 1, t, 4);
  card(gg, w, h, '#fffdf5'); if (p.titulo) T(gg, 0, -h / 2 + lh * 0.85, lh * 0.62, '#b3262e', String(p.titulo).toUpperCase(), { stroke: 'none' });
  its.forEach((it, i) => { const y = -h / 2 + lh * ((p.titulo ? 1.55 : 0.6) + i) + lh * 0.2, t0 = it.t0 != null ? it.t0 : p.t0 + 0.3 + i * 0.4, on = t >= t0, k = E.back(clamp((t - t0) / 0.25)); el('rect', { x: -w * 0.43, y: y - lh * 0.3, width: lh * 0.6, height: lh * 0.6, rx: lh * 0.12, fill: '#fff', stroke: OUT, 'stroke-width': lh * 0.07 }, gg);
    if (on) { const ik = el('g', { transform: `translate(${-w * 0.43 + lh * 0.3} ${y}) scale(${Math.max(0.01, k)})` }, gg); icone(ik, p.marcar === 'x' ? 'x' : 'check', 0, 0, lh * 0.6, p.marcar === 'x' ? '#e63946' : '#2fa84f'); }
    T(gg, -w * 0.43 + lh * 0.9, y + lh * 0.2, lh * 0.5, on ? OUT : '#8a8aa0', String(it.texto || it), { 'text-anchor': 'start', stroke: 'none', 'font-weight': 800 }); });
};
/* ---- balao de fala / pensamento / grito, colado em um personagem ou objeto ---- */
FX.balao = (g, p, t, c) => {
  if (!vivo(p, t, 0.4)) return; const a = c.pos(p.alvo, p); if (!a) return; const lin = quebrar(String(p.texto || ''), 14), s = 0.058 * c.U * (p.grande ? 1.3 : 1), w = Math.max(...lin.map(l => l.length)) * s * 0.62 + s * 1.4, h = lin.length * s * 1.15 + s * 1.1;
  const z = c.zoom || 1, topo = a.top != null ? a.top : a.y - a.h, sp = c.tela ? c.tela(a.x, topo) : { x: a.x, y: topo }, dir = p.lado ? (p.lado === 'esq' ? -1 : 1) : (sp.x < c.W / 2 ? 1 : -1);
  let bx = sp.x + dir * w * 0.22, by = sp.y - h * 0.5 - s * 1.5; c.baloes = c.baloes || [];
  bx = Math.min(c.W - 0.04 * c.W - w / 2, Math.max(0.04 * c.W + w / 2, bx));                       // o balao fica dentro da tela; a ponta continua apontando para quem fala
  c.baloes.forEach(q => { if (Math.abs(bx - q.x) < (w + q.w) / 2 && Math.abs(by - q.y) < (h + q.h) / 2) by = q.y - (h + q.h) / 2 - 0.01 * c.H; });
  c.baloes.push({ x: bx, y: by, w, h });
  const tipo = p.tipo || 'fala', gg = el('g', { transform: `translate(${bx} ${by}) scale(${ent(p, t)})`, opacity: saida(p, t, 0.4) }, g);
  const tx = sp.x - bx, ty = sp.y - by - s * 0.15;     // ponta = topo da cabeca de quem fala (em relacao ao centro do balao)
  const bxb = clamp(tx * 0.55, -w * 0.3, w * 0.3), bw = s * 0.55;
  if (tipo === 'pensamento') { for (let i = 1; i <= 2; i++) { const f = i / 3; el('circle', { cx: lerp(bxb, tx, f), cy: lerp(h / 2, ty, f) + s * 0.1, r: s * (0.36 - i * 0.1), fill: '#fff', stroke: OUT, 'stroke-width': s * 0.1 }, gg); } }
  else { el('path', { d: `M${bxb - bw} ${h / 2 - s * 0.1} L${tx} ${ty} L${bxb + bw} ${h / 2 - s * 0.1} Z`, fill: tipo === 'grito' ? '#fff2a8' : '#fff', stroke: OUT, 'stroke-width': s * 0.1, 'stroke-linejoin': 'round' }, gg); }
  el('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: tipo === 'pensamento' ? h * 0.5 : s * 0.5, fill: tipo === 'grito' ? '#fff2a8' : '#fff', stroke: OUT, 'stroke-width': s * 0.12 }, gg);
  if (tipo !== 'pensamento') el('rect', { x: bxb - bw + s * 0.07, y: h / 2 - s * 0.16, width: bw * 2 - s * 0.14, height: s * 0.24, fill: tipo === 'grito' ? '#fff2a8' : '#fff' }, gg);   // apaga a linha entre o balao e a ponta
  lin.forEach((l, i) => T(gg, 0, -h / 2 + s * (1.0 + i * 1.15), s, OUT, l, { stroke: 'none' }));
};
/* ---- titulo do gancho (2 linhas: a segunda em destaque) + faixa opcional ---- */
FX.titulo = (g, p, t, c) => {
  if (!vivo(p, t, 0.3)) return; const q = pos(c, p, [0.5, 0.115]), s = (p.tam || 0.07) * c.U, gg = el('g', { transform: `translate(${q.x} ${q.y}) scale(${ent(p, t)})`, opacity: saida(p, t, 0.3) }, g);
  const l1 = String(p.texto || '').toUpperCase(), l2 = p.destaque ? String(p.destaque).toUpperCase() : '';
  T(gg, 0, 0, s * (l1.length > 22 ? 0.78 : 1), '#fff', l1, { 'stroke-width': s * 0.2 }); if (l2) T(gg, 0, s * 1.05, s * (l2.length > 22 ? 0.78 : 1.1), '#ffd21f', l2, { 'stroke-width': s * 0.2 });
  if (p.faixa) { const f = el('g', { transform: `translate(${-c.W * 0.32} ${s * 3.1}) rotate(-8)` }, gg); const fw = String(p.faixa).length * s * 0.62 + s * 1.2; el('rect', { x: -fw / 2, y: -s * 0.55, width: fw, height: s * 1.1, rx: s * 0.12, fill: '#d93a35', stroke: '#fff', 'stroke-width': s * 0.1 }, f); T(f, 0, s * 0.28, s * 0.62, '#fff', String(p.faixa).toUpperCase(), { stroke: 'none' }); }
};
/* ---- cartao: frase grande (virada, aviso, "PARTE 2"...) ---- */
FX.cartao = (g, p, t, c) => {
  if (!vivo(p, t, 0.4)) return; const q = pos(c, p, [0.5, 0.4]), lin = quebrar(String(p.texto || '').toUpperCase(), 14), s = (p.tam || 0.13) * c.U, w = c.W * 0.9, h = lin.length * s * 1.1 + s * 1.2, a = saida(p, t, 0.4);
  const gg = el('g', { transform: `translate(${q.x} ${q.y}) rotate(${p.rot != null ? p.rot : -3}) scale(${ent(p, t)})`, opacity: a }, g); el('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: s * 0.3, fill: cor(p.fundo, '#14102e'), stroke: '#fff', 'stroke-width': s * 0.08 }, gg);
  lin.forEach((l, i) => T(gg, 0, -h / 2 + s * (1.05 + i * 1.1), s, cor(p.cor, '#ffd21f'), l, { 'stroke-width': s * 0.16 })); if (p.sub) T(gg, 0, h / 2 + s * 0.6, s * 0.38, '#fff', String(p.sub), { 'stroke-width': s * 0.07 });
};
/* ---- enquete (pergunta + opcoes que aparecem) ---- */
FX.enquete = (g, p, t, c) => {
  if (!vivo(p, t, 4)) return; const q = pos(c, p, [0.5, 0.2], [0.5, 0.3]), w = 0.82 * c.U, gg = grupo(g, c, p, q.x, q.y, 1, t, 4), lin = quebrar(String(p.pergunta || ''), 24), s = w * 0.06, h = lin.length * s * 1.25 + s * 1.6;
  card(gg, w, h, '#fff'); el('circle', { cx: -w / 2 + s * 1.2, cy: -h / 2 + s * 1.2, r: s * 0.6, fill: '#5fa8ff', stroke: OUT, 'stroke-width': s * 0.12 }, gg);
  lin.forEach((l, i) => T(gg, s * 0.7, -h / 2 + s * (1.3 + i * 1.25), s, OUT, l, { stroke: 'none' }));
  const cs = ['#ffd27d', '#ffb3c8', '#b6f2b0', '#b6d4ff', '#e2c4ff', '#ffe99a'], ops = (p.opcoes || []).map(o => typeof o === 'string' ? { texto: o } : o);
  ops.forEach((o, i) => { const t0 = o.t0 != null ? o.t0 : p.t0 + 0.6 + i * 0.35, k = E.back(clamp((t - t0) / 0.25)); if (t < t0) return; const x = (i % 2 ? 1 : -1) * w * (0.12 + rnd(i + 5) * 0.14), y = h / 2 + s * (1.6 + i * 1.5), pw = String(o.texto).length * s * 0.62 + s * 1.3;
    const b = el('g', { transform: `translate(${x} ${y}) rotate(${(rnd(i + 2) - 0.5) * 9}) scale(${Math.max(0.01, k)})` }, gg); el('rect', { x: -pw / 2, y: -s * 0.65, width: pw, height: s * 1.3, rx: s * 0.3, fill: cs[i % cs.length], stroke: OUT, 'stroke-width': s * 0.1 }, b); T(b, 0, s * 0.3, s * 0.85, OUT, String(o.texto), { stroke: 'none' }); });
};
['calendario', 'grade', 'relogio', 'termometro', 'placar', 'tela_celular', 'linha_do_tempo', 'lista', 'enquete'].forEach(k => {
  const f = FX[k]; FX[k] = (g, p, t, c) => { const n0 = g.childNodes.length; f(g, p, t, c); const gg = g.childNodes[n0]; if (gg && gg.__q) fit(gg, c); };
});
G.HUMOR_ELEMENTOS = ['calendario', 'grade', 'relogio', 'nivel', 'termometro', 'placar', 'manchete', 'tela_celular', 'linha_do_tempo', 'lista', 'balao', 'titulo', 'cartao', 'enquete'];
})(window);
