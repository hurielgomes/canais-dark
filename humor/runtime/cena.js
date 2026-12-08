/* cena.js - compositor da cena do motor humor. HUMOR_CENA.carregar(plano) monta tudo; HUMOR_CENA.seek(t) desenha o quadro.
 * Todos os tempos do plano estao em segundos desde o inicio da cena (a Python ja resolveu palavras -> segundos). */
(function (G) {
const NS = 'http://www.w3.org/2000/svg', OUT = '#2a1a3a';
const { FX, E, clamp, lerp, rnd, el, cor, texto, FONT } = G.HUMOR_FX;
let S = null;
const FX_GRUPO = { aura: 'tras', raios: 'tras', texto: 'hud', selo: 'hud', contador: 'hud', medidor: 'hud', barra: 'hud', comentario: 'hud', seta: 'hud' };
const CAUDA = { texto: 0.3, contador: 4, medidor: 4, barra: 4, comentario: 4, seta: 0.3, selo: 0.3 };
const SLOT_X = { ext_esq: 0.1, esq: 0.25, centro: 0.5, dir: 0.75, ext_dir: 0.9 };
function bounce(x) { const n1 = 7.5625, d1 = 2.75; if (x < 1 / d1) return n1 * x * x; if (x < 2 / d1) return n1 * (x -= 1.5 / d1) * x + 0.75; if (x < 2.5 / d1) return n1 * (x -= 2.25 / d1) * x + 0.9375; return n1 * (x -= 2.625 / d1) * x + 0.984375; }

function slot(nome, W, H, chaoY, ancoraPadrao) {
  let cls = ancoraPadrao || 'chao', x = 0.5;
  const m = /^(chao|ar|meio|topo)_(.+)$/.exec(nome || '');
  if (m) { cls = m[1]; x = SLOT_X[m[2]] != null ? SLOT_X[m[2]] : 0.5; } else if (SLOT_X[nome] != null) x = SLOT_X[nome]; else if (['chao', 'ar', 'meio', 'topo'].includes(nome)) cls = nome;
  const y = { chao: chaoY, ar: H * 0.34, meio: H * 0.46, topo: H * 0.2 }[cls];
  return { x: x * W, y, ancora: cls === 'chao' ? 'base' : 'centro' };
}

async function carregar(plano) {
  const root = document.getElementById('raiz'); root.innerHTML = '';
  if (plano.fonte_uri && !document.fonts.check("12px HumorFont")) { try { const ff = new FontFace('HumorFont', `url(${plano.fonte_uri})`, { weight: '900' }); await ff.load(); document.fonts.add(ff); } catch (e) { } }
  const W = plano.W, H = plano.H, k = Math.min(W, H) / 1080, horiz = W > H;
  const svg = el('svg', { width: W, height: H, viewBox: `0 0 ${W} ${H}`, xmlns: NS }, root);
  const cam = el('g', {}, svg);
  const cen = G.HUMOR_CEN.criar(plano.cenario.id || 'rua', plano.cenario.hora || 'dia', plano.cenario.cor || 'azul', W, H, cam);
  const chaoY = cen.chao * H;
  const gTras = el('g', {}, cam), gSombra = el('g', {}, cam), gProp0 = el('g', {}, cam), gChars = el('g', {}, cam), gProp1 = el('g', {}, cam), gProp2 = el('g', {}, cam), gFx = el('g', {}, cam);
  const gHud = el('g', {}, svg), gChip = el('g', {}, svg), gCap = el('g', {}, svg);
  const flash = el('rect', { width: W, height: H, fill: '#fff', opacity: 0 }, svg);
  const ents = [];
  const nCh = Math.min(3, Math.max(1, (plano.personagens || []).length)), multCh = [1, 0.9, 0.78][nCh - 1];
  const escChar = (H * (horiz ? 0.54 : 0.34)) / 570 * multCh;
  (plano.personagens || []).forEach((p, i) => {
    const g = el('g', {}, gChars); const ch = G.HUMOR.criar(g, p.quem || 'A'); const s = slot(p.slot || (i ? 'dir' : 'centro'), W, H, chaoY, 'chao');
    const e = { tipo: 'char', id: p.id || ('personagem' + (i + 1)), g, ch, x: s.x, y: s.y + (p.dy || 0) * H, sc: escChar * (p.tam || 1), flip: p.espelhar ? -1 : 1, acoes: p.acoes || [], eventos: (p.eventos || []).slice().sort((a, b) => a.t - b.t), pose0: p.pose || 'parado', expr0: p.expr || 'neutro', olhar0: p.olhar, prop: p.prop !== false, altura: 570 * escChar * (p.tam || 1), sombra: el('ellipse', { fill: '#000', opacity: .25 }, gSombra) };
    ents.push(e);
  });
  const refH = H * (horiz ? 0.54 : 0.34) * multCh, M = refH / 1.7;          // px por metro: o personagem mede 1,7 m
  const foco = plano.foco || 'personagem', focoObj = foco === 'objeto' || foco === 'ambiente';
  (plano.props || []).forEach((p, i) => {
    const alvoG = p.junto_de ? gProp2 : p.z === 'fundo' ? gProp0 : gProp1; const g = el('g', {}, alvoG); const local = p.local || null;
    let s = p.junto_de ? { x: W / 2, y: H * 0.4, ancora: 'centro' } : p.pos && Array.isArray(p.pos) ? { x: p.pos[0] * W, y: p.pos[1] * H, ancora: p.ancora || 'centro' } : slot(p.slot || 'chao_dir', W, H, chaoY, 'chao');
    if (!p.junto_de && (local === 'parede' || local === 'ar')) s = { x: s.x, y: Math.max(0.1 * H, chaoY - (p.y_m != null ? p.y_m : (local === 'parede' ? 1.4 : 2.3)) * M), ancora: 'centro' };
    let alt = (p.tam || 0.22) * H;
    if (p.m) { const m = +p.m, ef = m >= 0.5 ? m : 0.5 * Math.pow(m / 0.5, 0.5); alt = ef * M; if (p.destaque) alt = Math.max(alt, 0.55 * refH); }   // escala real (objetos pequenos sao realcados)
    const r = G.HUMOR_PROPS.inserir(g, p.svg, { h: alt, ancora: s.ancora });
    const e = { tipo: 'prop', id: p.id, g, inner: r.inner, r, x: s.x, y: s.y, sc: 1, flip: p.espelhar ? -1 : 1, acoes: p.acoes || [], altura: r.h, alt0: alt, real: !!p.m, hero: !!p.destaque, local, ancora: s.ancora, gigante: !!p.gigante, z: p.z || 'frente',
      yFixo: p.junto_de && p.y_m != null ? chaoY - p.y_m * M : null, movel: (p.acoes || []).some(a => a.tipo === 'atravessar'), juntoDe: p.junto_de || null, lado: p.lado || 'cima', sombra: s.ancora === 'base' ? el('ellipse', { fill: '#000', opacity: .22 }, gSombra) : null, frag: null };
    ents.push(e);
  });
  layout(ents, W, H, chaoY, gProp0, { refH, focoObj });
  // chip
  let chip = null;
  if (plano.chip && plano.chip.texto) { const s = (horiz ? H : W) * 0.036, w = String(plano.chip.texto).length * s * 0.72 + s * 2.6; chip = el('g', {}, gChip);
    el('rect', { x: -w / 2, y: -s * 1.15, width: w, height: s * 2.3, rx: s * 1.15, fill: '#14102e', stroke: '#fff', 'stroke-width': s * 0.12 }, chip);
    el('circle', { cx: -w / 2 + s * 1.2, cy: 0, r: s * 0.38, fill: cor(plano.chip.cor, '#ff4d6d') }, chip); chip._dot = chip.lastChild;
    texto(chip, s * 0.6, s * 0.36, s, '#fff', { stroke: 'none' }).textContent = String(plano.chip.texto).toUpperCase(); }
  S = { plano, W, H, k, horiz, svg, cam, cen, chaoY, gTras, gFx, gHud, gCap, gChip, flash, ents, chip, gSombra };
  G.HUMOR_CENA.pronto = true;
}


/* layout: escala real dos objetos (so limitada para caber na tela), objeto principal no lugar, personagens saem da frente dele,
   demais objetos em posicoes livres; objetos de parede ficam atras dos personagens na altura certa */
function layout(ents, W, H, chaoY, gProp0, ctx) {
  const chars = ents.filter(e => e.tipo === 'char'), props = ents.filter(e => e.tipo === 'prop'), charH = chars.length ? Math.max(...chars.map(c => c.altura)) : ctx.refH;
  const ov = (a, b) => Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)) * Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));
  const area = r => Math.max(1, (r.x1 - r.x0) * (r.y1 - r.y0)), margem = 0.04 * W;
  const rectP = (p, x, y) => p.ancora === 'base' ? { x0: x - p.r.w / 2, x1: x + p.r.w / 2, y0: y - p.r.h, y1: y } : { x0: x - p.r.w / 2, x1: x + p.r.w / 2, y0: y - p.r.h / 2, y1: y + p.r.h / 2 };
  const rectC = c => ({ x0: c.x - c.altura * 0.3, x1: c.x + c.altura * 0.3, y0: c.y - c.altura, y1: c.y });
  const cx = (p, x) => Math.min(W - margem - p.r.w / 2, Math.max(margem + p.r.w / 2, x));
  props.forEach(p => {   // 1) tamanho
    const bb = p.r.bb, maxd = p.r.maxd;
    let alt = p.real ? p.alt0 : Math.min(p.alt0, p.gigante ? 0.66 * H : Math.min(chars.length ? 0.85 * charH : 0.42 * H, 0.42 * H));
    alt = Math.min(alt, 0.74 * H);
    const wmax = (p.gigante || p.local === 'parede' ? 0.9 : 0.5) * W; if (alt * bb.width / maxd > wmax) alt = wmax * maxd / bb.width;
    p.r.ajustar(alt); p.altura = p.r.h;
  });
  const placed = [];
  const livres = props.filter(p => !p.juntoDe && !p.movel);
  let hero = null;
  if (ctx.focoObj) hero = livres.slice().sort((a, b) => ((b.hero ? 1 : 0) - (a.hero ? 1 : 0)) || (b.r.h * b.r.w - a.r.h * a.r.w))[0] || null;
  const colar = p => {   // objeto colado em outro (campainha ao lado da porta, ondas no celular, coracao acima do personagem)
    const alvo = ents.find(e => e.id === p.juntoDe || (p.juntoDe === 'personagem' && e === chars[0])); p._colado = true;
    if (!alvo) { p.x = W * 0.5; p.y = H * 0.3; p.altura = p.r.h; return; }
    const tw = alvo.tipo === 'char' ? alvo.altura * 0.6 : alvo.r.w, th = alvo.tipo === 'char' ? alvo.altura : alvo.r.h;
    const cxa = alvo.x, cya = alvo.ancora === 'centro' && alvo.tipo === 'prop' ? alvo.y : alvo.y - th / 2, m = 0.01 * H;
    let x = cxa, y = cya;
    if (p.lado === 'cima') y = cya - th / 2 - p.r.h / 2 - m; else if (p.lado === 'baixo') y = cya + th / 2 + p.r.h / 2 + m;
    else if (p.lado === 'dir') x = cxa + tw / 2 + p.r.w / 2 + m; else x = cxa - tw / 2 - p.r.w / 2 - m;
    if (p.yFixo != null) y = p.yFixo;
    p.x = Math.min(W - margem - p.r.w / 2, Math.max(margem + p.r.w / 2, x)); p.y = Math.max(p.r.h / 2 + 0.02 * H, y); p.altura = p.r.h;
    if (p.local === 'parede' && alvo.tipo === 'prop') gProp0.appendChild(p.g);   // objeto de parede fica atras dos personagens, acima da porta/parede
  };
  if (hero) {   // 2) objeto principal fica no lugar pedido, atras dos personagens; os personagens se acomodam
    hero.x = cx(hero, hero.x); placed.push(rectP(hero, hero.x, hero.y)); gProp0.appendChild(hero.g); hero.z = 'fundo';
    const anexos = props.filter(e => e.juntoDe === hero.id); anexos.forEach(colar);
    const bloqueios = () => [[rectP(hero, hero.x, hero.y), 0.25]].concat(anexos.map(p => [rectP(p, p.x, p.y), 1]));
    const custo = (r, movidos) => bloqueios().reduce((s, [q, w]) => s + w * ov(r, q) / Math.min(area(r), area(q)), 0) + movidos.reduce((s, m) => s + ov(r, m) / Math.min(area(r), area(m)), 0);
    const movidos = [];
    chars.forEach(c => {
      let melhor = c.x, mo = 1e9;
      [c.x, 0.26 * W, 0.74 * W, 0.5 * W, 0.38 * W, 0.62 * W, 0.18 * W, 0.82 * W].forEach(x => { const r = { x0: x - c.altura * 0.3, x1: x + c.altura * 0.3, y0: c.y - c.altura, y1: c.y }; const o = custo(r, movidos); if (o < mo - 1e-6) { mo = o; melhor = x; } });
      c.x = melhor; movidos.push(rectC(c));
    });
    anexos.forEach(p => {   // se um personagem ainda cobre o objeto colado, tenta o outro lado do objeto principal
      const cob = () => chars.reduce((s, c) => s + ov(rectP(p, p.x, p.y), rectC(c)) / area(rectP(p, p.x, p.y)), 0);
      if (cob() > 0.2 && (p.lado === 'dir' || p.lado === 'esq')) { const x0 = p.x, y0 = p.y, l0 = p.lado, c0 = cob(); p.lado = l0 === 'dir' ? 'esq' : 'dir'; colar(p); if (cob() >= c0) { p.lado = l0; p.x = x0; p.y = y0; } }
    });
    anexos.forEach(p => placed.push(rectP(p, p.x, p.y)));
  }
  const charR = chars.map(rectC);
  livres.filter(p => p !== hero).sort((a, b) => b.alt0 - a.alt0).forEach(p => {   // 3) demais objetos
    const parede = p.local === 'parede', chao = p.ancora === 'base';
    const xs = [0.25, 0.75, 0.1, 0.9, 0.5].map(f => cx(p, f * W)).sort((a, b) => Math.abs(a - p.x) - Math.abs(b - p.x));
    const cands = [[cx(p, p.x), p.y]]; xs.forEach(x => cands.push([x, p.y]));
    if (!chao && !parede && chars.length) { const yt = chaoY - charH - p.r.h / 2 - 0.03 * H; cands.push([cx(p, p.x), yt]); xs.forEach(x => cands.push([x, yt])); }
    const pesoChar = (p.z === 'fundo' || parede) ? 0.1 : 1;
    let melhor = null, mo = 1e18;
    for (const [x, y] of cands) {
      const r = rectP(p, x, y); let o = 0; charR.forEach(c => { o += ov(r, c) * pesoChar; }); placed.forEach(q => { o += ov(r, q) * 0.8; });
      const rel = o / area(r); if (rel < mo) { mo = rel; melhor = [x, y]; } if (rel < 0.04) break;
    }
    p.x = melhor[0]; p.y = melhor[1];
    if (mo >= 0.12 && chars.length && p.z !== 'fundo') { gProp0.appendChild(p.g); p.z = 'fundo'; }   // nao coube sem cobrir: vai para tras (sem encolher: escala real)
    p.altura = p.r.h; placed.push(rectP(p, p.x, p.y));
  });
  // 4) objetos colados em outros objetos/personagens (os do hero ja foram colados acima)
  props.filter(e => e.juntoDe && !e._colado).forEach(colar);
}

function estado(e, t, S) {
  const { W, H, k } = S; let dx = 0, dy = 0, sx = 1, sy = 1, rot = 0, op = 1, vis = true, flip = e.flip, quebrado = null;
  for (const a of e.acoes) {
    const d = Math.max(a.dur || 0.4, 0.01), u = (t - a.t0) / d, uc = clamp(u);
    switch (a.tipo) {
      case 'entra_pop': if (t < a.t0) { vis = false; break; } { const de = a.de != null ? a.de : (e.tipo === 'char' ? 0.8 : 0); const kk = Math.max(0.001, de + (1 - de) * E.back(uc)); sx *= kk; sy *= kk; } break;
      case 'entra_cai': if (t < a.t0) { vis = false; break; } dy -= (1 - bounce(uc)) * (a.h || 0.8) * H; break;
      case 'entra_esq': if (t < a.t0) { vis = false; break; } dx -= (1 - E.out(uc)) * 0.75 * W; break;
      case 'entra_dir': if (t < a.t0) { vis = false; break; } dx += (1 - E.out(uc)) * 0.75 * W; break;
      case 'entra_sobe': if (t < a.t0) { vis = false; break; } dy += (1 - E.out(uc)) * 0.6 * H; break;
      case 'entra_fade': if (t < a.t0) { vis = false; break; } op *= uc; break;
      case 'sai_esq': if (t >= a.t0) { dx -= E.inout(uc) * 0.85 * W; if (uc >= 1) vis = false; } break;
      case 'sai_dir': if (t >= a.t0) { dx += E.inout(uc) * 0.85 * W; if (uc >= 1) vis = false; } break;
      case 'sai_cima': if (t >= a.t0) { dy -= E.inout(uc) * 1.1 * H; if (uc >= 1) vis = false; } break;
      case 'sai_pop': if (t >= a.t0) { const kk = Math.max(0.001, 1 - E.inout(uc)); sx *= kk; sy *= kk; if (uc >= 1) vis = false; } break;
      case 'sumir': if (t >= a.t0) { op *= 1 - uc; if (uc >= 1) vis = false; } break;
      case 'pular': if (u > 0 && u < 1) { dy -= (a.altura || 0.12) * H * 4 * uc * (1 - uc); sy *= 1 + 0.06 * Math.sin(uc * Math.PI); sx *= 1 - 0.04 * Math.sin(uc * Math.PI); } break;
      case 'queda': if (t < a.t0) { vis = false; break; } if (u <= 1) dy -= (1 - uc * uc) * (a.h || 1.0) * H; else if (u < 1.3) { const q = (u - 1) / 0.3; sy *= 1 - 0.22 * Math.sin(q * Math.PI); sx *= 1 + 0.18 * Math.sin(q * Math.PI); } break;
      case 'flutuar': if (t >= a.t0) { dy -= (a.altura || 0.16) * H * E.out(uc); if (u > 1) { dy += Math.sin((t - a.t0) * 2.2) * 0.01 * H; rot += Math.sin((t - a.t0) * 1.7) * 3; } else rot += Math.sin(uc * 6) * 4 * (1 - uc); } break;
      case 'tremer': if (u >= 0 && u <= 1) { const am = (a.amp || 8) * k; dx += Math.sin(t * 70) * am; dy += Math.cos(t * 91) * am * 0.6; } break;
      case 'crescer': if (t >= a.t0) { const kk = lerp(1, a.k || 1.6, E.back(uc)); sx *= kk; sy *= kk; } break;
      case 'encolher': if (t >= a.t0) { const kk = lerp(1, a.k || 0.5, E.out(uc)); sx *= kk; sy *= kk; } break;
      case 'pulsar': if (u >= 0 && u <= 1) { const kk = 1 + 0.1 * Math.sin(uc * Math.PI * (a.vezes || 4)); sx *= kk; sy *= kk; } break;
      case 'girar': if (t >= a.t0) rot += 360 * (a.voltas || 1) * E.inout(uc); break;
      case 'balancar': if (u >= 0 && u <= 1) rot += Math.sin((t - a.t0) * 11) * (a.graus || 8); break;
      case 'atravessar': { const dir = a.dir === 'esq' ? -1 : 1; if (t < a.t0 || t > a.t0 + d) { vis = false; break; } const x0 = dir > 0 ? -0.25 * W : 1.25 * W, x1 = dir > 0 ? 1.25 * W : -0.25 * W; dx += lerp(x0, x1, uc) - e.x; if (a.pulinhos !== false) dy -= Math.abs(Math.sin((t - a.t0) * 9)) * 0.025 * H; if (dir < 0) flip *= -1; } break;
      case 'virar': if (t >= a.t0) flip *= -1; break;
      case 'estilhacar': if (t >= a.t0) { vis = false; quebrado = t - a.t0; } break;
    }
  }
  if (e.tipo === 'char' && S.plano.batidas) for (const bt of S.plano.batidas) { const u = (t - bt) / 0.2; if (u >= 0 && u <= 1) { const q = Math.sin(u * Math.PI); sx *= 1 - 0.025 * q; sy *= 1 + 0.045 * q; } }
  return { dx, dy, sx, sy, rot, op, vis, flip, quebrado };
}

function atualizarChar(e, t, st) {
  let pose = e.pose0, ant = e.pose0, tp = -9, expr = e.expr0, olhar = e.olhar0;
  for (const ev of e.eventos) { if (ev.t > t) break; if (ev.pose) { ant = pose; pose = ev.pose; tp = ev.t; } if (ev.expr) expr = ev.expr; if (ev.olhar) olhar = ev.olhar; }
  const kk = clamp((t - tp) / 0.28), piscar = ((t + e.x * 0.013) % 2.7) < 0.13 ? 1 : 0;
  G.HUMOR.aplicar(e.ch, { expr, pose: kk >= 1 ? pose : { a: ant, b: pose, k: E.inout(kk) }, piscar, olhar: olhar || [Math.sin(t * 0.8) * 0.6, 0], prop: e.prop });
}

function fragmentos(e, S) { // monta pecas do prop (uma vez)
  const r = e.r, bb = r.bb, N = 4, pol = [], pts = [];
  const x0 = bb.x - bb.width * 0.03, y0 = bb.y - bb.height * 0.03, w = bb.width * 1.06, h = bb.height * 1.06;
  for (let j = 0; j <= N; j++) { pts[j] = []; for (let i = 0; i <= N; i++) { const jit = (i > 0 && i < N && j > 0 && j < N) ? 0.35 : 0; pts[j][i] = [x0 + (i + (rnd(i * 7 + j * 13) - 0.5) * jit) * w / N, y0 + (j + (rnd(i * 11 + j * 5) - 0.5) * jit) * h / N]; } }
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const a = pts[j][i], b = pts[j][i + 1], c = pts[j + 1][i + 1], d = pts[j + 1][i]; pol.push([a, b, c], [a, c, d]); }
  const sc = r.s, cx = r.inner.getBBox ? bb.x + bb.width / 2 : 0, cyA = e.ancora === 'base' ? bb.y + bb.height : bb.y + bb.height / 2;
  const defs = el('defs', {}, e.g); const out = [];
  pol.forEach((tri, n) => {
    const id = 'cp' + Math.floor(Math.random() * 1e9) + '_' + n; const cp = el('clipPath', { id }, defs); el('polygon', { points: tri.map(p => p.join(',')).join(' ') }, cp);
    const mx = (tri[0][0] + tri[1][0] + tri[2][0]) / 3, my = (tri[0][1] + tri[1][1] + tri[2][1]) / 3, CX = (mx - cx) * sc, CY = (my - cyA) * sc;
    const gg = el('g', {}, e.g); const inn = r.inner.cloneNode(true); inn.setAttribute('clip-path', `url(#${id})`); gg.appendChild(inn);
    const ang = Math.atan2(CY + e.altura * 0.4, CX), v = (260 + rnd(n + 3) * 620) * S.k;
    out.push({ gg, CX, CY, vx: Math.cos(ang) * v + (rnd(n) - 0.5) * 200 * S.k, vy: -(300 + rnd(n + 9) * 800) * S.k + Math.sin(ang) * v * 0.4, spin: (rnd(n + 5) - 0.5) * 900 });
  });
  e.frag = out; r.inner.setAttribute('data-orig', '1');
}

function seek(t) {
  const { W, H, k, plano } = S;
  S.cen.atualizar(t);
  ['gTras', 'gFx', 'gHud'].forEach(n => { S[n].textContent = ''; });
  // entidades
  const posMap = {};
  S.ents.forEach(e => {
    const st = estado(e, t, S); e.st = st;
    const bx = e.x + st.dx, by = e.y + st.dy;
    if (e.tipo === 'char') {
      e.g.setAttribute('display', st.vis ? 'inline' : 'none');
      if (st.vis) { atualizarChar(e, t, st); const bob = (!st.dy && st.vis) ? Math.sin(t * 2.4 + e.x) * 0.004 * H : 0; e.g.setAttribute('transform', `translate(${bx} ${by + bob}) rotate(${st.rot}) scale(${e.sc * st.sx * st.flip} ${e.sc * st.sy}) `); e.g.style.opacity = st.op; }
    } else {
      if (st.quebrado != null) {
        if (!e.frag) fragmentos(e, S);
        e.g.setAttribute('display', 'inline'); e.r.inner.setAttribute('display', 'none'); e.g.setAttribute('transform', `translate(${e.x} ${e.y})`); const u = st.quebrado, gr = 2300 * k;
        e.frag.forEach(f => { f.gg.setAttribute('transform', `translate(${f.CX + f.vx * u} ${f.CY + f.vy * u + 0.5 * gr * u * u}) rotate(${f.spin * u}) translate(${-f.CX} ${-f.CY})`); f.gg.style.opacity = clamp((1.6 - u) / 0.6); });
      } else {
        if (e.frag) { e.r.inner.removeAttribute('display'); e.frag.forEach(f => f.gg.remove()); e.frag = null; }
        e.g.setAttribute('display', st.vis ? 'inline' : 'none'); e.g.setAttribute('transform', `translate(${bx} ${by}) rotate(${st.rot}) scale(${st.sx * st.flip} ${st.sy})`); e.g.style.opacity = st.op;
      }
    }
    const larg = e.tipo === 'char' ? e.altura * 0.34 : e.r.w * 0.5;
    { const hh = e.altura * st.sy, yb = e.ancora === 'centro' ? by + e.altura / 2 : by; e.cur = { x: bx, y: yb, h: hh, w: larg, cy: yb - hh / 2, top: yb - hh }; }
    posMap[e.id] = e.cur;
    if (e.sombra) { const lift = clamp(-st.dy / (0.5 * H)); e.sombra.setAttribute('cx', bx); e.sombra.setAttribute('cy', S.chaoY + 6 * k); e.sombra.setAttribute('rx', larg * 0.8 * (1 - 0.55 * lift) * st.sx); e.sombra.setAttribute('ry', larg * 0.8 * 0.2 * (1 - 0.55 * lift)); e.sombra.setAttribute('opacity', st.vis ? 0.25 * (1 - lift) * st.op : 0); }
  });
  const primeiro = S.ents.find(e => e.tipo === 'char');
  const ctx = { W, H, k, U: Math.min(W, H), pos(alvo, p, soAlvo) {
    let q = null; if (alvo === 'personagem' || alvo === 'personagem1') q = primeiro && primeiro.cur; else if (alvo && posMap[alvo]) q = posMap[alvo];
    if (!q && alvo === 'tela') q = { x: W / 2, y: H * 0.55, h: H * 0.5, w: W * 0.5, cy: H * 0.3, top: H * 0.05 };
    if (!q && p && p.x != null) q = { x: p.x * W, y: (p.y != null ? p.y : 0.5) * H, h: H * 0.3, w: W * 0.3, cy: (p.y != null ? p.y : 0.5) * H - H * 0.15, top: (p.y != null ? p.y : 0.5) * H - H * 0.3 };
    if (!q && !soAlvo) q = primeiro ? primeiro.cur : { x: W / 2, y: S.chaoY, h: H * 0.3, w: W * 0.3, cy: S.chaoY - H * 0.15, top: S.chaoY - H * 0.3 };
    return q; } };
  // camera
  let z = 1 + 0.025 * clamp(t / Math.max(plano.dur, 1)), sx = 0, sy = 0, fl = 0, flCor = '#fff';
  const tr = plano.transicao;
  if (tr === 'zoom') z *= 1 + 0.12 * (1 - E.out(clamp(t / 0.3))); if (tr === 'flash') fl = Math.max(fl, 0.9 * (1 - clamp(t / 0.25)));
  (plano.gags || []).forEach(g => {
    const cauda = CAUDA[g.tipo] || 0.1;
    if (g.tipo === 'zoom_punch') { const u = (t - g.t0) / 0.38; if (u >= 0 && u <= 1) z *= 1 + (g.amp || 0.1) * Math.sin(u * Math.PI) ; }
    else if (g.tipo === 'zoom_lento') { const u = clamp((t - g.t0) / Math.max(0.1, g.t1 - g.t0)); if (t >= g.t0) z *= 1 + (g.amp || 0.12) * E.inout(u); }
    else if (g.tipo === 'shake') { if (t >= g.t0 && t <= g.t1) { const a = (g.amp || 14) * k * clamp(Math.min((t - g.t0) / 0.05, (g.t1 - t) / 0.2)); sx += Math.sin(t * 83) * a; sy += Math.cos(t * 97) * a; } }
    else if (g.tipo === 'flash') { const u = (t - g.t0) / (g.dur || 0.3); if (u >= 0 && u <= 1) { fl = Math.max(fl, (g.forca || 0.95) * (1 - u)); flCor = cor(g.cor, '#fff'); } }
    else if (FX[g.tipo] && t >= g.t0 - 0.001 && t <= g.t1 + cauda) { const grp = FX_GRUPO[g.tipo] || 'fx'; const alvo = grp === 'tras' ? S.gTras : grp === 'hud' ? S.gHud : S.gFx; FX[g.tipo](alvo, g, t, ctx); }
  });
  S.cam.setAttribute('transform', `translate(${sx} ${sy}) translate(${W / 2} ${H * 0.5}) scale(${z.toFixed(4)}) translate(${-W / 2} ${-H * 0.5})`);
  S.flash.setAttribute('opacity', fl.toFixed(3)); S.flash.setAttribute('fill', flCor);
  // chip
  if (S.chip) { const s = (S.horiz ? H : W) * 0.036, c = E.back(clamp((t - 0.2) / 0.35)); S.chip.setAttribute('transform', `translate(${W / 2} ${H * (S.horiz ? 0.08 : 0.072)}) scale(${Math.max(0.01, c)})`); if (S.chip._dot && plano.chip.pisca !== false) S.chip._dot.setAttribute('opacity', Math.sin(t * 6) > -0.3 ? 1 : 0.4); }
  // legenda
  S.gCap.textContent = '';
  const ch = (plano.legenda || []).find(c => t >= c.t0 - 0.02 && t < c.t1);
  if (ch) {
    const fs = S.horiz ? H * 0.075 : W * 0.078, y = H * (S.horiz ? 0.89 : 0.855), age = t - ch.t0, pop = 1 + 0.16 * Math.max(0, 1 - age / 0.14);
    const gg = el('g', {}, S.gCap); const tx = texto(gg, 0, 0, fs, '#fff', { 'stroke-width': fs * 0.19 });
    ch.palavras.forEach((w, i) => { const ts = el('tspan', { fill: w.d ? '#ffd21f' : '#ffffff' }, tx); ts.textContent = w.p + (i < ch.palavras.length - 1 ? ' ' : ''); });
    const len = tx.getComputedTextLength(), lim = W * 0.92, fit = len > lim ? lim / len : 1;
    gg.setAttribute('transform', `translate(${W / 2} ${y}) scale(${(fit * pop).toFixed(3)})`);
  }
}
G.HUMOR_CENA = { carregar, seek, pronto: false };
})(window);
