/* personagens.js - Motor Humor, etapa 1
 * 4 personagens (A,B,C,D) com o MESMO esqueleto: qualquer expressao/pose serve para todos.
 * Origem do personagem = centro dos pes no chao; Y negativo = para cima. Altura ~ 570.
 * API: HUMOR.criar(paiSVG, 'A') -> ch ; HUMOR.aplicar(ch, {expr, pose, olhar, piscar, prop})
 */
(function (G) {
const NS = 'http://www.w3.org/2000/svg', OUT = '#2a1a3a', SW = 9, DARK = '#1d1230';
let UID = 0;
function el(tag, a, p) { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; }
function sh(tag, a, p) { return el(tag, Object.assign({ stroke: OUT, 'stroke-width': SW, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, a), p); }
function ln(d, p, w = 8, c = OUT) { return el('path', { d, fill: 'none', stroke: c, 'stroke-width': w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, p); }
const rad = d => d * Math.PI / 180;
const lerp = (a, b, t) => a + (b - a) * t;

/* ------------------------------------------------------------------ especificacoes */
const SPECS = {
  A: { id: 'A', nome: 'Extrovertido', pele: '#e0a068', cabelo: '#4f2c1e', cabeloLuz: '#6b3d2a', estilo: 'cacheado', nariz: false, cilios: false, oculos: false,
       torso: 'moletom', roupa: '#ff8a1f', roupa2: '#e8660c', manga: '#ff8a1f', punho: null, calca: '#1f4aa8', barra: null,
       sapato: 'branco', sapatoCor: '#ffffff', sola: '#3fc9b8', prop: null },
  B: { id: 'B', nome: 'Criativa', pele: '#f8cfa8', cabelo: '#d2622e', cabeloLuz: '#e8793b', estilo: 'rabo', nariz: true, cilios: true, oculos: true,
       torso: 'jaqueta', roupa: '#6a97ca', roupa2: '#ffd23a', manga: '#6a97ca', punho: '#4f7bb0', calca: '#8fb7de', barra: '#c4dcf0',
       sapato: 'vermelho', sapatoCor: '#d93a35', sola: '#ffffff', prop: null },
  C: { id: 'C', nome: 'Apresentador', pele: '#f5c590', cabelo: '#1f1f2e', cabeloLuz: '#3a3a52', estilo: 'espetado', nariz: true, cilios: false, oculos: false,
       torso: 'blazer', roupa: '#2b3f6b', roupa2: '#d6403a', manga: '#2b3f6b', punho: '#ffffff', calca: '#4a4d58', barra: null,
       sapato: 'social', sapatoCor: '#1f1f28', sola: '#0e0e14', prop: { tipo: 'microfone', braco: 'L' },
       ajustes: { parado: { aL: [22, -118], mL: 'punho' } } },
  D: { id: 'D', nome: 'Descontraida', pele: '#f6cfae', cabelo: '#8a5a3b', cabeloLuz: '#a8704a', estilo: 'chanel', nariz: true, cilios: true, oculos: false,
       torso: 'moletomVerde', roupa: '#2f6b3a', roupa2: '#245530', manga: '#2f6b3a', punho: null, calca: '#c8b48a', barra: null,
       sapato: 'preto', sapatoCor: '#222230', sola: '#ffffff', prop: { tipo: 'caneca', braco: 'R' },
       ajustes: { parado: { aR: [30, -105], mR: 'punho' } } },
};

/* ------------------------------------------------------------------ expressoes (catalogo) */
// olhos: aberto, arregalado, pequeno, feliz, calmo, meio, x, estrela, coracao, espiral, apertado
// sobrancelhas: neutra, alta, brava, triste, preocupada, reta, um_alto
// bocas: reta, sorriso, sorrisao, gargalhada, o, grito, tristeza, malicia, ondulada, dentes, lingua, gatinho
const EXPRESSOES = {
  neutro:      { olhos: 'aberto',     sobr: 'neutra',     boca: 'reta' },
  feliz:       { olhos: 'aberto',     sobr: 'alta',       boca: 'sorrisao' },
  sorrindo:    { olhos: 'aberto',     sobr: 'neutra',     boca: 'sorriso' },
  rindo:       { olhos: 'feliz',      sobr: 'alta',       boca: 'gargalhada' },
  surpreso:    { olhos: 'arregalado', sobr: 'alta',       boca: 'o' },
  chocado:     { olhos: 'arregalado', sobr: 'alta',       boca: 'grito', extras: ['brilho'] },
  bravo:       { olhos: 'aberto',     sobr: 'brava',      boca: 'dentes', extras: ['veia'] },
  triste:      { olhos: 'aberto',     sobr: 'triste',     boca: 'tristeza', olhar: [0, 0.6] },
  chorando:    { olhos: 'calmo',      sobr: 'triste',     boca: 'ondulada', extras: ['lagrimas'] },
  nervoso:     { olhos: 'pequeno',    sobr: 'preocupada', boca: 'ondulada', extras: ['suor'] },
  medo:        { olhos: 'pequeno',    sobr: 'preocupada', boca: 'o', extras: ['suor'] },
  convencido:  { olhos: 'meio',       sobr: 'um_alto',    boca: 'malicia' },
  entediado:   { olhos: 'meio',       sobr: 'reta',       boca: 'reta' },
  apaixonado:  { olhos: 'coracao',    sobr: 'alta',       boca: 'sorriso' },
  deslumbrado: { olhos: 'estrela',    sobr: 'alta',       boca: 'sorrisao', extras: ['brilho'] },
  zonzo:       { olhos: 'espiral',    sobr: 'neutra',     boca: 'ondulada' },
  morto:       { olhos: 'x',          sobr: 'reta',       boca: 'lingua' },
  dor:         { olhos: 'apertado',   sobr: 'brava',      boca: 'dentes' },
  pensativo:   { olhos: 'aberto',     sobr: 'um_alto',    boca: 'gatinho', olhar: [0.8, -0.8] },
  cansado:     { olhos: 'meio',       sobr: 'triste',     boca: 'tristeza', extras: ['suor'] },
  determinado: { olhos: 'aberto',     sobr: 'brava',      boca: 'malicia' },
  confuso:     { olhos: 'aberto',     sobr: 'um_alto',    boca: 'ondulada', olhar: [-0.6, -0.3] },
  sonolento:   { olhos: 'calmo',      sobr: 'reta',       boca: 'gatinho' },
  malandro:    { olhos: 'meio',       sobr: 'brava',      boca: 'malicia' },
  linguinha:   { olhos: 'feliz',      sobr: 'alta',       boca: 'lingua' },
};

/* ------------------------------------------------------------------ poses (catalogo) */
// aL/aR = [ombro, cotovelo] em graus (+ = para fora/cima). mL/mR = mao. lL/lR = [rotacao, elevacao].
const POSES = {
  parado:         { tr: 0, ty: 0, hr: 0, hy: 0, aL: [8, -8], aR: [8, -8], mL: 'solta', mR: 'solta', lL: [3, 0], lR: [-3, 0], frente: '' },
  acenando:       { aR: [75, 112], mR: 'aberta', hr: 4 },
  polegar:        { aL: [28, -112], mL: 'polegar', hr: -3 },
  apontando:      { aL: [96, 4], mL: 'indicador', tr: -2 },
  apontando_cima: { aL: [172, 0], mL: 'indicador', hr: -4 },
  comemorando:    { aL: [160, 14], aR: [160, 14], mL: 'aberta', mR: 'aberta', lL: [9, 0], lR: [-9, 0], hr: 0 },
  maos_cintura:   { aL: [36, -104], aR: [36, -104], mL: 'punho', mR: 'punho' },
  bracos_cruzados:{ aL: [12, -128], aR: [12, -128], mL: 'punho', mR: 'punho' },
  ombros:         { aL: [48, 78], aR: [48, 78], mL: 'aberta', mR: 'aberta', hr: 8, hy: 6 },
  facepalm:       { aR: [96, 130], mR: 'aberta', hr: 7, frente: 'R' },
  pensando:       { aR: [22, -150], mR: 'punho', hr: -5, frente: 'R' },
  correndo:       { aL: [52, -92], aR: [14, -38], mL: 'punho', mR: 'punho', tr: 9, ty: -8, lL: [20, 14], lR: [-6, -24] },
  caminhando:     { aL: [26, -40], aR: [-4, -10], tr: 3, lL: [10, 6], lR: [-3, -10] },
  caindo:         { aL: [150, 26], aR: [158, 18], mL: 'aberta', mR: 'aberta', tr: 7, hr: -6, lL: [22, -22], lR: [-14, -12] },
  flutuando:      { aL: [72, 10], aR: [72, 10], mL: 'aberta', mR: 'aberta', lL: [12, -34], lR: [-8, -46], ty: -6 },
  encolhido:      { aL: [24, -152], aR: [24, -152], mL: 'aberta', mR: 'aberta', hy: 10, hr: 0, lL: [-6, 0], lR: [6, 0], frente: 'LR' },
};

/* ------------------------------------------------------------------ construcao */
function olho(p, lado, S, ctx) {
  const g = el('g', { transform: `translate(${lado * 52} -438)` }, p);
  const V = {};
  // aberto
  const ab = el('g', {}, g); V.aberto = ab;
  sh('ellipse', { cx: 0, cy: 0, rx: 34, ry: 39, fill: '#fff', 'stroke-width': 7 }, ab);
  const pu = el('g', {}, ab); ctx.pupilas.push(pu);
  el('circle', { cx: 0, cy: 2, r: 21, fill: DARK }, pu);
  el('circle', { cx: -7, cy: -8, r: 8.5, fill: '#fff' }, pu);
  el('circle', { cx: 8, cy: 9, r: 3.5, fill: '#fff' }, pu);
  if (S.cilios) { [[-30 * lado, -22, -12 * lado, -8], [-34 * lado, -8, -14 * lado, -2]].forEach(([x, y, dx, dy]) => ln(`M${x} ${y} l${dx} ${dy}`, ab, 6)); }
  V.abOutline = ab;
  // feliz (arco para cima)
  V.feliz = ln('M-30 10 Q0 -32 30 10', g, 10);
  // calmo (arco para baixo)
  V.calmo = ln('M-30 -6 Q0 24 30 -6', g, 10);
  // meio (palpebra)
  const me = el('g', {}, g); V.meio = me;
  sh('ellipse', { cx: 0, cy: 0, rx: 34, ry: 39, fill: '#fff', 'stroke-width': 7 }, me);
  const pu2 = el('g', {}, me); ctx.pupilas.push(pu2);
  el('circle', { cx: 0, cy: 10, r: 21, fill: DARK }, pu2);
  el('circle', { cx: -7, cy: 3, r: 7, fill: '#fff' }, pu2);
  el('path', { d: 'M-42 -2 L42 -2 L42 -52 L-42 -52 Z', fill: S.pele }, me);
  ln('M-36 -2 L36 -2', me, 9);
  // x
  const x = el('g', {}, g); V.x = x; ln('M-24 -24 L24 24 M24 -24 L-24 24', x, 10);
  // estrela
  const es = el('g', {}, g); V.estrela = es;
  const pts = []; for (let i = 0; i < 10; i++) { const r = i % 2 ? 15 : 36, a = rad(-90 + i * 36); pts.push(`${(Math.cos(a) * r).toFixed(1)},${(Math.sin(a) * r).toFixed(1)}`); }
  sh('polygon', { points: pts.join(' '), fill: '#ffd23a', 'stroke-width': 6 }, es);
  // coracao
  const co = el('g', {}, g); V.coracao = co;
  sh('path', { d: 'M0 30 C-48 -2 -34 -38 -16 -34 C-6 -33 0 -26 0 -20 C0 -26 6 -33 16 -34 C34 -38 48 -2 0 30 Z', fill: '#ff3d63', 'stroke-width': 6 }, co);
  // espiral
  const sp = el('g', {}, g); V.espiral = sp;
  sh('circle', { cx: 0, cy: 0, r: 34, fill: '#fff', 'stroke-width': 7 }, sp);
  let d = 'M0 0'; for (let i = 1; i <= 40; i++) { const a = i * 0.45, r = i * 0.8; d += ` L${(Math.cos(a) * r).toFixed(1)} ${(Math.sin(a) * r).toFixed(1)}`; }
  ln(d, sp, 5, DARK);
  // apertado > <
  V.apertado = ln(lado < 0 ? 'M-26 -24 L20 0 L-26 24' : 'M26 -24 L-20 0 L26 24', g, 10);
  // pupila pequena (medo)
  const pq = el('g', {}, g); V.pequeno = pq;
  sh('ellipse', { cx: 0, cy: 0, rx: 36, ry: 41, fill: '#fff', 'stroke-width': 7 }, pq);
  const pu3 = el('g', {}, pq); ctx.pupilas.push(pu3);
  el('circle', { cx: 0, cy: 0, r: 11, fill: DARK }, pu3); el('circle', { cx: -3, cy: -4, r: 4, fill: '#fff' }, pu3);
  // arregalado
  const ar = el('g', {}, g); V.arregalado = ar;
  sh('ellipse', { cx: 0, cy: 0, rx: 38, ry: 44, fill: '#fff', 'stroke-width': 7 }, ar);
  const pu4 = el('g', {}, ar); ctx.pupilas.push(pu4);
  el('circle', { cx: 0, cy: 0, r: 15, fill: DARK }, pu4); el('circle', { cx: -5, cy: -6, r: 6, fill: '#fff' }, pu4);
  return { g, V };
}

const BROW = {
  neutra:      (s) => `M-28 3 Q0 -9 28 3`,
  alta:        (s) => `M-28 4 Q0 -16 28 4`,
  brava:       (s) => s < 0 ? `M-30 -12 L28 10` : `M30 -12 L-28 10`,
  triste:      (s) => s < 0 ? `M-30 10 L28 -10` : `M30 10 L-28 -10`,
  preocupada:  (s) => s < 0 ? `M-30 12 Q0 4 28 -14` : `M30 12 Q0 4 -28 -14`,
  reta:        (s) => `M-28 0 L28 0`,
};

function cabelo(S, head, camada) {
  const c = S.cabelo, lz = S.cabeloLuz;
  const H = (d, extra) => sh('path', Object.assign({ d, fill: c }, extra || {}), head);
  if (S.estilo === 'cacheado') {
    if (camada === 'tras') { for (let k = 0; k < 12; k++) { const a = Math.PI * (1 + k / 11); sh('circle', { cx: Math.cos(a) * 122, cy: -462 + Math.sin(a) * 104, r: 50, fill: c }, head); } }
    else { for (let k = 0; k < 7; k++) { const cx = -108 + k * 36; sh('circle', { cx, cy: -556 + Math.abs(k - 3) * 8, r: 36, fill: c }, head); }
      [[-70, -566], [20, -574], [84, -560]].forEach(([x, y]) => ln(`M${x - 12} ${y} q12 -14 24 0`, head, 5, lz)); }
  } else if (S.estilo === 'rabo') {
    if (camada === 'tras') {
      H('M-96 -540 C-200 -566 -262 -470 -246 -372 C-238 -322 -200 -282 -156 -276 C-196 -334 -190 -420 -124 -472 Z');
      ln('M-200 -470 C-210 -420 -196 -372 -168 -330', head, 6, lz);
      sh('ellipse', { cx: 0, cy: -468, rx: 140, ry: 118, fill: c }, head);
    } else {
      H('M-134 -440 Q-140 -574 0 -578 Q140 -574 134 -450 Q96 -512 22 -520 Q-60 -522 -108 -474 Q-124 -458 -134 -440 Z');
      ln('M-60 -552 Q-10 -540 40 -520', head, 6, lz);
      sh('rect', { x: -138, y: -526, width: 54, height: 36, rx: 14, fill: '#3fbf5a', transform: 'rotate(-30 -112 -508)' }, head);
    }
  } else if (S.estilo === 'espetado') {
    if (camada === 'tras') {
      let d = 'M-130 -430'; const n = 9;
      for (let i = 0; i < n; i++) { const a0 = rad(190 + i * (160 / n)), a1 = rad(190 + (i + 0.5) * (160 / n)), a2 = rad(190 + (i + 1) * (160 / n));
        const P = (a, r) => `${(Math.cos(a) * 128 * r).toFixed(1)} ${(-456 + Math.sin(a) * 118 * r).toFixed(1)}`;
        d += ` L${P(a0, 1.0)} L${P(a1, 1.38 + (i % 2) * 0.1)} L${P(a2, 1.0)}`; }
      d += ' L130 -430 Z'; H(d);
    } else {
      H('M-134 -446 Q-138 -572 0 -576 Q138 -572 134 -446 L116 -520 L90 -494 L64 -542 L34 -506 L4 -548 L-28 -510 L-58 -542 L-86 -502 L-114 -524 Z');
      ln('M-50 -566 L-30 -542 M30 -570 L50 -544', head, 5, lz);
    }
  } else if (S.estilo === 'chanel') {
    if (camada === 'tras') { H('M-158 -318 C-182 -480 -150 -586 0 -588 C150 -586 182 -480 158 -318 Q100 -296 0 -296 Q-100 -296 -158 -318 Z'); }
    else {
      H('M-136 -440 Q-142 -576 0 -580 Q142 -576 136 -440 L136 -494 Q70 -518 0 -514 Q-70 -518 -136 -494 Z');
      H('M-136 -480 Q-156 -400 -134 -330 Q-108 -338 -112 -400 Q-116 -440 -128 -470 Z');
      H('M136 -480 Q156 -400 134 -330 Q108 -338 112 -400 Q116 -440 128 -470 Z');
      ln('M-60 -552 Q0 -566 60 -552', head, 6, lz);
    }
  }
}

function boca(p, tipo, ctx) {
  const g = el('g', { transform: 'translate(0 -368)' }, p);
  const id = 'mc' + (++UID);
  const defs = el('defs', {}, g);
  const interior = (forma, tongueY, tongueRx, teeth) => {
    const cp = el('clipPath', { id }, defs); el('path', { d: forma }, cp);
    const gg = el('g', {}, g);
    el('path', { d: forma, fill: '#6b1d2e' }, gg);
    const cl = el('g', { 'clip-path': `url(#${id})` }, gg);
    el('ellipse', { cx: 0, cy: tongueY, rx: tongueRx, ry: tongueRx * 0.55, fill: '#ff6b81' }, cl);
    if (teeth) el('rect', { x: -60, y: -14, width: 120, height: teeth, fill: '#fff' }, cl);
    sh('path', { d: forma, fill: 'none', 'stroke-width': 7 }, gg);
    return gg;
  };
  const M = {};
  M.reta = ln('M-22 0 Q0 5 22 0', g, 7);
  M.sorriso = ln('M-36 -4 Q0 30 36 -4', g, 8);
  M.sorrisao = interior('M-46 -8 Q0 8 46 -8 Q42 40 0 42 Q-42 40 -46 -8 Z', 34, 22, 11);
  M.gargalhada = interior('M-54 -10 Q0 10 54 -10 Q52 54 0 56 Q-52 54 -54 -10 Z', 42, 26, 13);
  M.o = sh('ellipse', { cx: 0, cy: 6, rx: 17, ry: 22, fill: '#6b1d2e', 'stroke-width': 7 }, g);
  M.grito = interior('M-36 -14 Q0 -22 36 -14 Q44 46 0 54 Q-44 46 -36 -14 Z', 40, 24, 10);
  M.tristeza = ln('M-28 14 Q0 -16 28 14', g, 8);
  M.malicia = el('g', {}, g); ln('M-30 6 Q4 16 34 -12', M.malicia, 8); ln('M38 -12 q6 2 8 10', M.malicia, 6);
  M.ondulada = ln('M-38 0 q9.5 -13 19 0 t19 0 t19 0 t19 0', g, 8);
  M.dentes = el('g', {}, g); sh('rect', { x: -40, y: -14, width: 80, height: 32, rx: 13, fill: '#fff', 'stroke-width': 7 }, M.dentes);
  ln('M-20 -12 L-20 16 M0 -12 L0 16 M20 -12 L20 16 M-38 2 L38 2', M.dentes, 4);
  M.lingua = el('g', {}, g); sh('path', { d: 'M-14 8 Q-14 40 0 40 Q14 40 14 8 Z', fill: '#ff6b81', 'stroke-width': 6 }, M.lingua); ln('M0 12 L0 28', M.lingua, 4, '#d94a63'); ln('M-36 -4 Q0 30 36 -4', M.lingua, 8);
  M.gatinho = ln('M-26 0 Q-13 17 0 0 Q13 17 26 0', g, 7);
  return M;
}

function extras(p) {
  const X = {};
  X.suor = sh('path', { d: 'M104 -540 C84 -508 84 -490 104 -490 C124 -490 124 -508 104 -540 Z', fill: '#7fd3ff', 'stroke-width': 6 }, p);
  X.lagrimas = el('g', {}, p);
  [-1, 1].forEach(s => { sh('path', { d: `M${s * 62} -404 C${s * 50} -370 ${s * 50} -336 ${s * 66} -330 C${s * 84} -336 ${s * 80} -370 ${s * 72} -404 Z`, fill: '#7fd3ff', 'stroke-width': 6 }, X.lagrimas); });
  X.veia = el('g', {}, p);
  ln('M92 -556 q-14 -2 -16 -16 M92 -556 q14 -2 16 -16 M92 -556 q-14 2 -16 16 M92 -556 q14 2 16 16', X.veia, 8, '#e63946');
  X.brilho = el('g', {}, p);
  [[-146, -540, 22], [150, -500, 16]].forEach(([x, y, r]) => sh('path', { d: `M${x} ${y - r} Q${x} ${y} ${x + r} ${y} Q${x} ${y} ${x} ${y + r} Q${x} ${y} ${x - r} ${y} Q${x} ${y} ${x} ${y - r} Z`, fill: '#ffe45c', 'stroke-width': 4 }, X.brilho));
  return X;
}

function maos(p, S) {
  const M = {};
  const pele = S.pele;
  const base = (g) => sh('circle', { cx: 0, cy: 0, r: 27, fill: pele }, g);
  M.solta = el('g', {}, p); base(M.solta);
  M.punho = el('g', {}, p); base(M.punho); ln('M-12 6 Q0 14 12 6', M.punho, 5); ln('M-14 -4 L14 -4', M.punho, 5);
  M.aberta = el('g', {}, p);
  [[-36, 40], [-13, 50], [13, 50], [36, 40]].forEach(([a, h]) => { const f = el('g', { transform: `rotate(${a * 0.7}) translate(0 10)` }, M.aberta); sh('rect', { x: -8.5, y: 0, width: 17, height: h, rx: 8.5, fill: pele, 'stroke-width': 7 }, f); });
  { const f = el('g', { transform: 'rotate(-78) translate(0 8)' }, M.aberta); sh('rect', { x: -9, y: 0, width: 18, height: 34, rx: 9, fill: pele, 'stroke-width': 7 }, f); }
  base(M.aberta);
  M.polegar = el('g', {}, p); sh('rect', { x: 8, y: -13, width: 54, height: 26, rx: 13, fill: pele, transform: 'rotate(-14 8 0)' }, M.polegar); base(M.polegar); ln('M-14 -2 L12 -2 M-12 9 L12 9', M.polegar, 5);
  M.indicador = el('g', {}, p); sh('rect', { x: -10, y: 8, width: 20, height: 74, rx: 10, fill: pele }, M.indicador); base(M.indicador); ln('M-14 -6 L14 -6', M.indicador, 5);
  Object.values(M).forEach(g => g.setAttribute('display', 'none'));
  return M;
}

function prop(p, tipo) {
  const g = el('g', {}, p);
  if (tipo === 'microfone') {
    sh('rect', { x: -10, y: -40, width: 20, height: 78, rx: 9, fill: '#2b2b33' }, g);
    sh('rect', { x: -15, y: -62, width: 30, height: 24, rx: 5, fill: '#d93a35' }, g);
    el('rect', { x: -15, y: -54, width: 30, height: 8, fill: '#ffd23a' }, g);
    sh('ellipse', { cx: 0, cy: -88, rx: 27, ry: 31, fill: '#5a5a68' }, g);
    ln('M-18 -96 Q0 -86 18 -96 M-20 -84 Q0 -74 20 -84 M0 -116 L0 -60', g, 4, '#2a2a36');
  } else if (tipo === 'caneca') {
    sh('path', { d: 'M28 -18 Q64 -18 64 6 Q64 30 28 30', fill: 'none', 'stroke-width': 14 }, g);
    el('path', { d: 'M28 -18 Q64 -18 64 6 Q64 30 28 30', fill: 'none', stroke: '#fff', 'stroke-width': 6, 'stroke-linecap': 'round' }, g);
    sh('rect', { x: -34, y: -42, width: 66, height: 76, rx: 10, fill: '#fff' }, g);
    sh('circle', { cx: -1, cy: -4, r: 21, fill: '#ffd23a', 'stroke-width': 5 }, g);
    el('circle', { cx: -9, cy: -10, r: 3, fill: OUT }, g); el('circle', { cx: 7, cy: -10, r: 3, fill: OUT }, g); ln('M-11 2 Q-1 14 9 2', g, 4);
  }
  return g;
}

function braco(root, S, lado, ctx) {
  const mir = lado > 0;
  const w = el('g', {}, root);
  const rot = el('g', {}, w);
  const fore = el('g', {}, rot);               // antebraco dentro do cotovelo (criado depois)
  const upper = el('g', {}, rot);
  sh('rect', { x: -23, y: -8, width: 46, height: 96, rx: 23, fill: S.manga }, upper);
  const elb = el('g', { transform: 'translate(0 80)' }, rot);
  rot.insertBefore(elb, upper);                // cotovelo atras do braco, antebraco dentro dele
  elb.appendChild(fore);
  sh('rect', { x: -21, y: -6, width: 42, height: 90, rx: 21, fill: S.manga }, fore);
  if (S.punho) el('rect', { x: -22, y: 62, width: 44, height: 20, rx: 6, fill: S.punho, stroke: OUT, 'stroke-width': 6 }, fore);
  el('rect', { x: -17, y: -12, width: 34, height: 26, fill: S.manga }, fore);   // remenda a emenda
  const hand = el('g', { transform: 'translate(0 94)' }, fore);
  const H = maos(hand, S);
  let pr = null;
  if (S.prop && S.prop.braco === (mir ? 'R' : 'L')) { pr = prop(hand, S.prop.tipo); }
  return { w, rot, elb, hand, H, pr, mir, side: lado };
}

function criar(pai, chave) {
  const S = SPECS[chave];
  const ctx = { pupilas: [] };
  const g = el('g', {}, pai);
  const inner = el('g', {}, g);                  // translate/scale/flip aplicados pelo chamador em g
  const root = el('g', {}, inner);
  // --- pernas
  const pernas = [-1, 1].map(lado => {
    const lg = el('g', {}, root);
    const leg = el('g', {}, lg);
    sh('rect', { x: -25, y: -6, width: 50, height: 158, rx: 24, fill: S.calca }, leg);
    if (S.barra) el('rect', { x: -27, y: 112, width: 54, height: 30, rx: 8, fill: S.barra, stroke: OUT, 'stroke-width': 6 }, leg);
    sh('ellipse', { cx: lado * 6, cy: 172, rx: 54, ry: 28, fill: S.sola, 'stroke-width': 8 }, leg);
    sh('ellipse', { cx: lado * 6, cy: 164, rx: 52, ry: 24, fill: S.sapatoCor, 'stroke-width': 8 }, leg);
    if (S.sapato === 'vermelho') el('ellipse', { cx: lado * 30, cy: 166, rx: 20, ry: 14, fill: '#fff', opacity: .95 }, leg);
    if (S.sapato === 'branco') el('path', { d: `M${lado * 6 - 34} 176 Q${lado * 6} 190 ${lado * 6 + 34} 176`, fill: 'none', stroke: S.sola, 'stroke-width': 8, 'stroke-linecap': 'round' }, leg);
    return { lg, leg, lado };
  });
  // --- parte de cima (gira no quadril): bracos atras, torso, bracos na frente do torso, cabeca, bracos na frente da cabeca
  const upper = el('g', {}, root);
  const slotAtras = el('g', {}, upper);
  const torso = el('g', {}, upper);
  const T = (tag, a) => sh(tag, a, torso);
  if (S.torso === 'moletom' || S.torso === 'moletomVerde') {
    if (S.torso === 'moletomVerde') T('path', { d: 'M-80 -350 Q0 -296 80 -350 Q70 -392 0 -392 Q-70 -392 -80 -350 Z', fill: S.roupa2 });
    T('rect', { x: -98, y: -348, width: 196, height: 178, rx: 66, fill: S.roupa });
    T('rect', { x: -60, y: -250, width: 120, height: 54, rx: 24, fill: S.roupa2 });
    ln('M-42 -346 Q0 -304 42 -346', torso, 7);
    if (S.torso === 'moletomVerde') { ln('M-18 -318 L-22 -270 M18 -318 L22 -270', torso, 6, '#fff'); }
  } else if (S.torso === 'jaqueta') {
    T('rect', { x: -98, y: -348, width: 196, height: 178, rx: 66, fill: S.roupa2 });
    T('path', { d: 'M-98 -290 Q-98 -348 -40 -348 L-30 -300 L-22 -170 L-70 -170 Q-98 -170 -98 -230 Z', fill: S.roupa });
    T('path', { d: 'M98 -290 Q98 -348 40 -348 L30 -300 L22 -170 L70 -170 Q98 -170 98 -230 Z', fill: S.roupa });
    const st = []; for (let i = 0; i < 10; i++) { const r = i % 2 ? 11 : 26, a = rad(-90 + i * 36); st.push(`${(Math.cos(a) * r).toFixed(1)},${(-262 + Math.sin(a) * r).toFixed(1)}`); }
    el('polygon', { points: st.join(' '), fill: '#f5a623', stroke: OUT, 'stroke-width': 4, 'stroke-linejoin': 'round' }, torso);
    T('rect', { x: -84, y: -260, width: 34, height: 30, rx: 6, fill: S.punho }); T('rect', { x: 50, y: -260, width: 34, height: 30, rx: 6, fill: S.punho });
    ln('M-40 -346 L-26 -306 M40 -346 L26 -306', torso, 6);
  } else if (S.torso === 'blazer') {
    T('rect', { x: -98, y: -348, width: 196, height: 178, rx: 60, fill: S.roupa2 });
    T('path', { d: 'M-98 -290 Q-98 -348 -34 -348 L-18 -270 L-14 -170 L-72 -170 Q-98 -170 -98 -230 Z', fill: S.roupa });
    T('path', { d: 'M98 -290 Q98 -348 34 -348 L18 -270 L14 -170 L72 -170 Q98 -170 98 -230 Z', fill: S.roupa });
    T('path', { d: 'M-34 -348 L0 -312 L34 -348 L22 -352 L0 -330 L-22 -352 Z', fill: '#fff' });
    ln('M-34 -348 L-16 -262 M34 -348 L16 -262', torso, 6, '#16233f');
  }
  // --- bracos (em dois slots)
  const slotTorso = el('g', {}, upper);
  const head = el('g', {}, upper);
  const slotCabeca = el('g', {}, upper);
  const bL = braco(slotAtras, S, -1, ctx), bR = braco(slotAtras, S, 1, ctx);
  // --- cabeca
  cabelo(S, head, 'tras');
  [-1, 1].forEach(s => { if (S.estilo !== 'chanel') sh('circle', { cx: s * 128, cy: -444, r: 25, fill: S.pele }, head); });
  sh('ellipse', { cx: 0, cy: -452, rx: 128, ry: 114, fill: S.pele }, head);
  [-1, 1].forEach(s => el('ellipse', { cx: s * 84, cy: -394, rx: 27, ry: 16, fill: '#ff7f8e', opacity: .55 }, head));
  const olhos = [-1, 1].map(s => olho(head, s, S, ctx));
  if (S.nariz) ln('M-6 -402 Q0 -394 8 -402', head, 5);
  if (S.oculos) {
    [-1, 1].forEach(s => { el('circle', { cx: s * 52, cy: -438, r: 50, fill: '#fff', opacity: .16 }, head); el('circle', { cx: s * 52, cy: -438, r: 50, fill: 'none', stroke: OUT, 'stroke-width': 8 }, head); });
    ln('M-6 -440 Q0 -448 6 -440', head, 7); ln('M-100 -440 L-126 -446 M100 -440 L126 -446', head, 7);
    ln('M-76 -468 q10 -8 22 -8 M28 -468 q10 -8 22 -8', head, 5, '#fff');
  }
  cabelo(S, head, 'frente');
  const sobr = [-1, 1].map(s => sh('path', { d: 'M-28 0 L28 0', fill: 'none', 'stroke-width': 10 }, head));
  const bocas = boca(head, null, ctx);
  const ex = extras(head);
  return { g, inner, root, upper, S, pernas, torso, slotAtras, slotTorso, slotCabeca, head, bL, bR, olhos, sobr, bocas, ex, ctx, chave };
}

/* ------------------------------------------------------------------ aplicar estado */
function poseDe(S, nome) {
  const base = POSES.parado, p = Object.assign({}, base);
  if (S.ajustes && S.ajustes.parado) Object.assign(p, S.ajustes.parado);
  if (nome !== 'parado') Object.assign(p, POSES[nome] || {});
  if (S.ajustes && S.ajustes[nome] && nome !== 'parado') Object.assign(p, S.ajustes[nome]);
  return p;
}
function misturar(a, b, k) {
  const o = {};
  for (const key in a) {
    const va = a[key], vb = b[key];
    if (typeof va === 'number') o[key] = lerp(va, vb, k);
    else if (Array.isArray(va)) o[key] = va.map((x, i) => lerp(x, vb[i], k));
    else o[key] = k < 0.5 ? va : vb;
  }
  return o;
}

function aplicar(ch, st) {
  const S = ch.S;
  let P;
  if (!st.pose || typeof st.pose === 'string') P = poseDe(S, st.pose || 'parado');
  else P = misturar(poseDe(S, st.pose.a), poseDe(S, st.pose.b), st.pose.k);
  const E = typeof st.expr === 'object' ? st.expr : (EXPRESSOES[st.expr || 'neutro'] || EXPRESSOES.neutro);
  // corpo
  ch.upper.setAttribute('transform', `rotate(${P.tr} 0 -180) translate(0 ${P.ty})`);
  ch.head.setAttribute('transform', `translate(0 ${P.hy}) rotate(${P.hr} 0 -345)`);
  ch.pernas.forEach(p => {
    const arr = p.lado < 0 ? P.lL : P.lR;
    p.lg.setAttribute('transform', `translate(${p.lado * 44} -186)`);
    p.leg.setAttribute('transform', `translate(0 ${arr[1]}) rotate(${(p.lado < 0 ? 1 : -1) * arr[0]})`);
  });
  // bracos
  [[ch.bL, P.aL, P.mL], [ch.bR, P.aR, P.mR]].forEach(([b, a, m]) => {
    b.w.setAttribute('transform', `translate(${b.side * 90} -312) scale(${b.mir ? -1 : 1} 1)`);
    b.rot.setAttribute('transform', `rotate(${a[0]})`);
    b.elb.setAttribute('transform', `translate(0 80) rotate(${a[1]})`);
    for (const k in b.H) b.H[k].setAttribute('display', k === m ? 'inline' : 'none');
    if (b.pr) {
      b.pr.setAttribute('display', st.prop === false ? 'none' : 'inline');
      b.pr.setAttribute('transform', `rotate(${-(a[0] + a[1])}) scale(${b.mir ? -1 : 1} 1) rotate(${b.mir ? 8 : -8})`);
      b.H[m].setAttribute('display', 'inline');
    }
    const lado = b.mir ? 'R' : 'L';
    (String(P.frente || '').includes(lado) ? ch.slotCabeca : (a[1] < -60 ? ch.slotTorso : ch.slotAtras)).appendChild(b.w);
  });
  // olhos
  const look = st.olhar || E.olhar || [0, 0];
  ch.olhos.forEach(({ g, V }, i) => {
    for (const k in V) { const n = V[k]; if (n.setAttribute && k !== 'abOutline') n.setAttribute('display', k === E.olhos ? 'inline' : 'none'); }
    const pis = st.piscar || 0;
    g.setAttribute('transform', `translate(${(i ? 1 : -1) * 52} -438) scale(1 ${(1 - 0.9 * pis).toFixed(3)})`);
  });
  ch.ctx.pupilas.forEach(p => p.setAttribute('transform', `translate(${(look[0] * 11).toFixed(1)} ${(look[1] * 9).toFixed(1)})`));
  // sobrancelhas
  const bn = E.sobr, bc = S.cabelo === '#d2622e' || S.cabelo === '#8a5a3b' ? '#3b2316' : OUT;
  ch.sobr.forEach((b, i) => {
    const s = i ? 1 : -1; let kind = bn, ty = -502;
    if (bn === 'um_alto') { kind = i ? 'alta' : 'reta'; if (i) ty -= 10; }
    b.setAttribute('d', BROW[kind](s)); b.setAttribute('stroke', bc);
    b.setAttribute('transform', `translate(${s * 52} ${ty})`);
  });
  // boca
  for (const k in ch.bocas) ch.bocas[k].setAttribute('display', k === E.boca ? 'inline' : 'none');
  // extras
  const xs = E.extras || [];
  for (const k in ch.ex) ch.ex[k].setAttribute('display', xs.includes(k) ? 'inline' : 'none');
}

G.HUMOR = { SPECS, EXPRESSOES, POSES, criar, aplicar,
  catalogo() { return { personagens: Object.values(SPECS).map(s => ({ id: s.id, nome: s.nome })), expressoes: Object.keys(EXPRESSOES), poses: Object.keys(POSES),
    olhos: ['aberto', 'arregalado', 'pequeno', 'feliz', 'calmo', 'meio', 'x', 'estrela', 'coracao', 'espiral', 'apertado'],
    maos: ['solta', 'punho', 'aberta', 'polegar', 'indicador'], extras: ['suor', 'lagrimas', 'veia', 'brilho'] }; } };
})(window);
