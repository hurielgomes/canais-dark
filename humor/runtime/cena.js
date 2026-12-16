/* cena.js - compositor da cena do motor humor. HUMOR_CENA.carregar(plano) monta tudo; HUMOR_CENA.seek(t) desenha o quadro.
 * Todos os tempos do plano estao em segundos desde o inicio da cena (a Python ja resolveu palavras -> segundos). */
(function (G) {
const NS = 'http://www.w3.org/2000/svg', OUT = '#2a1a3a';
const { FX, E, clamp, lerp, rnd, el, cor, texto, FONT } = G.HUMOR_FX;
let S = null;
const FX_GRUPO = { aura: 'tras', raios: 'tras', texto: 'hud', selo: 'hud', contador: 'hud', medidor: 'hud', barra: 'hud', comentario: 'hud', seta: 'hud', calendario: 'hud', grade: 'hud', relogio: 'hud', termometro: 'hud', placar: 'hud', manchete: 'hud', tela_celular: 'hud', linha_do_tempo: 'hud', lista: 'hud', titulo: 'hud', cartao: 'hud', enquete: 'hud', nivel: 'fx', balao: 'hud' };
const CAUDA = { texto: 0.3, contador: 4, medidor: 4, barra: 4, comentario: 4, seta: 0.3, selo: 0.3, calendario: 4, grade: 4, relogio: 4, termometro: 4, placar: 4, manchete: 0.7, tela_celular: 3, linha_do_tempo: 4, lista: 4, titulo: 0.4, cartao: 0.5, enquete: 4, nivel: 4, balao: 0.5 };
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
  const nCh = Math.min(3, Math.max(1, (plano.personagens || []).length)), multCh = (horiz ? [1, 0.9, 0.78] : [1, 0.88, 0.8])[nCh - 1];
  const escChar = (H * (horiz ? 0.54 : 0.44)) / 570 * multCh;
  (plano.personagens || []).forEach((p, i) => {
    const g = el('g', {}, gChars); const ch = G.HUMOR.criar(g, p.quem || 'A'); const s = slot(p.slot || (i ? 'dir' : 'centro'), W, H, chaoY, 'chao');
    const e = { tipo: 'char', id: p.id || ('personagem' + (i + 1)), g, ch, x: s.x, y: s.y + (p.dy || 0) * H, sc: escChar * (p.tam || 1), flip: p.espelhar ? -1 : 1, acoes: p.acoes || [], eventos: (p.eventos || []).slice().sort((a, b) => a.t - b.t), pose0: p.pose || 'parado', expr0: p.expr || 'neutro', olhar0: p.olhar, prop: p.prop !== false, altura: 570 * escChar * (p.tam || 1), sombra: el('ellipse', { fill: '#000', opacity: .25 }, gSombra) };
    ents.push(e);
  });
  { const cs = ents.filter(e => e.tipo === 'char');
    if (cs.length === 3) {   // triangulo: o mais central vai para a frente (maior e mais baixo); os laterais ficam um pouco atras
      const ord = cs.slice().sort((a, b) => Math.abs(a.x - W / 2) - Math.abs(b.x - W / 2));
      ord.forEach((e, i) => { if (i === 0) { e.sc *= 1.06; e.y += 0.012 * H; } else { e.sc *= 0.93; e.y -= 0.012 * H; } e.altura = 570 * e.sc; });
      [ord[1], ord[2], ord[0]].forEach(e => gChars.appendChild(e.g));
    } }
  const refH = H * (horiz ? 0.54 : 0.44) * multCh, M = refH / 1.7;          // px por metro: o personagem mede 1,7 m
  const foco = plano.foco || 'personagem', focoObj = foco === 'objeto' || foco === 'ambiente';
  (plano.props || []).forEach((p, i) => {
    const alvoG = p.junto_de ? gProp2 : p.z === 'fundo' ? gProp0 : gProp1; const g = el('g', {}, alvoG); const local = p.local || null;
    let s = p.junto_de ? { x: W / 2, y: H * 0.4, ancora: 'centro' } : p.pos && Array.isArray(p.pos) ? { x: p.pos[0] * W, y: p.pos[1] * H, ancora: p.ancora || 'centro' } : slot(p.slot || 'chao_dir', W, H, chaoY, 'chao');
    if (!p.junto_de && (local === 'parede' || local === 'ar')) s = { x: s.x, y: Math.max(0.1 * H, chaoY - (p.y_m != null ? p.y_m : (local === 'parede' ? 1.4 : 1.9)) * M), ancora: 'centro' };
    let alt = (p.tam || 0.22) * H;
    if (p.m) { const m = +p.m, ef = m >= 0.5 ? m : 0.5 * Math.pow(m / 0.5, 0.5); alt = ef * M; if (p.destaque) alt = Math.max(alt, 0.55 * refH); }   // escala real (objetos pequenos sao realcados)
    const r = G.HUMOR_PROPS.inserir(g, p.svg, { h: alt, ancora: s.ancora });
    const e = { tipo: 'prop', id: p.id, g, inner: r.inner, r, x: s.x, y: s.y, sc: 1, flip: p.espelhar ? -1 : 1, acoes: p.acoes || [], altura: r.h, alt0: alt, real: !!p.m, hero: !!p.destaque, local, ancora: s.ancora, gigante: !!p.gigante, z: p.z || 'frente',
      yFixo: p.junto_de && p.y_m != null ? chaoY - p.y_m * M : null, movel: (p.acoes || []).some(a => a.tipo === 'atravessar'), juntoDe: p.junto_de || null, lado: p.lado || 'cima', sombra: s.ancora === 'base' ? el('ellipse', { fill: '#000', opacity: .22 }, gSombra) : null, frag: null };
    ents.push(e);
  });
  layout(ents, W, H, chaoY, gProp0, { refH, focoObj, horiz });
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
  const clampChar = c => { const m = 0.33 * c.altura + 0.015 * W; c.x = Math.min(W - m, Math.max(m, c.x)); };
  chars.forEach(clampChar);
  const livres0 = props.filter(p => !p.juntoDe && !p.movel);
  const hero0 = ctx.focoObj ? livres0.slice().sort((a, b) => ((b.hero ? 1 : 0) - (a.hero ? 1 : 0)) || (b.alt0 - a.alt0))[0] || null : null;
  props.forEach(p => {   // 1) tamanho
    const bb = p.r.bb, maxd = p.r.maxd;
    let alt = p.real ? p.alt0 : Math.min(p.alt0, p.gigante ? 0.66 * H : Math.min(chars.length ? 0.85 * charH : 0.42 * H, 0.42 * H));
    if (p === hero0) { alt = Math.max(alt, (ctx.horiz ? 0.5 : 0.36) * H); if (p.ancora === 'centro' && !p.juntoDe) p.y = 0.40 * H; }     // o objeto-estrela preenche a tela e fica no palco (centro da imagem), nao no teto
    alt = Math.min(alt, 0.74 * H);
    const wmax = (p.gigante || p.local === 'parede' ? 0.9 : 0.5) * W; if (alt * bb.width / maxd > wmax) alt = wmax * maxd / bb.width;
    p.r.ajustar(alt); p.altura = p.r.h;
    if (p.ancora === 'centro' && !p.juntoDe) p.y = Math.min(chaoY - p.r.h / 2 - 0.03 * H, Math.max(0.07 * H + p.r.h / 2, p.y));
  });
  const placed = [];
  const livres = props.filter(p => !p.juntoDe && !p.movel);
  const hero = hero0;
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
  chars.forEach(clampChar);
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


/* camera: segmentos {t0,t1,z0,z1, alvo | fx,fy (fracoes) [, fx1,fy1 para panoramica]} vindos do ritmo automatico; mistura suave entre segmentos */
function camState(t, plano, posMap, W, H) {
  const seg = plano.camera, base = { z: 1, x: W / 2, y: H / 2 };
  if (!seg || !seg.length) return { z: 1 + 0.025 * clamp(t / Math.max(plano.dur, 1)), x: W / 2, y: H / 2 };
  const caixa = id => { const a = posMap[id]; return a ? { x0: a.x - a.w * 1.05, x1: a.x + a.w * 1.05, y0: a.y - a.h, y1: a.y } : null; };
  const foco = (s, fim) => {
    const a = s.alvo && posMap[s.alvo];
    if (a) {
      const rs = [s.alvo].concat(s.inclui || []).map(caixa).filter(Boolean);
      if (rs.length > 1) {   // aproxima do assunto SEM cortar o personagem: enquadra todos e limita o zoom ao que cabe
        const x0 = Math.min(...rs.map(r => r.x0)), x1 = Math.max(...rs.map(r => r.x1)), y0 = Math.min(...rs.map(r => r.y0)), y1 = Math.max(...rs.map(r => r.y1));
        return { x: (x0 + x1) / 2, y: (y0 + y1) / 2, zcap: Math.min(W / ((x1 - x0) * 1.14), H / ((y1 - y0) * 1.14)) };
      }
      return { x: a.x, y: a.cy != null ? a.cy : a.y, zcap: 9 };
    }
    return { x: (fim && s.fx1 != null ? s.fx1 : (s.fx != null ? s.fx : 0.5)) * W, y: (fim && s.fy1 != null ? s.fy1 : (s.fy != null ? s.fy : 0.5)) * H, zcap: 9 };
  };
  const est = (s, u) => { const e = E.inout(clamp(u)), f0 = foco(s, false), f1 = foco(s, true), zc = Math.max(1, Math.min(f0.zcap, f1.zcap)); return { z: Math.min(lerp(s.z0, s.z1, e), zc), x: lerp(f0.x, f1.x, e), y: lerp(f0.y, f1.y, e) }; };
  let i = -1; for (let k = 0; k < seg.length; k++) if (t >= seg[k].t0) i = k;
  if (i < 0) return base;
  const s = seg[i]; let st = est(s, (t - s.t0) / Math.max(0.05, s.t1 - s.t0));
  const bl = 0.4;
  if (t < s.t0 + bl) { const prev = i > 0 ? est(seg[i - 1], 1) : base, m = E.inout(clamp((t - s.t0) / bl)); st = { z: lerp(prev.z, st.z, m), x: lerp(prev.x, st.x, m), y: lerp(prev.y, st.y, m) }; }
  return st;
}

/* area segura: nada da camada fixa (elementos, textos, chip) sai da tela nem invade a faixa da legenda; se for maior, encolhe */
const SEG = { lado: 0.03, topo: 0.025, base: 0.80 };
function seguro(nd, W, H, chip) {
  if (!nd.getBoundingClientRect) return; const r = nd.getBoundingClientRect(); if (!r.width || !r.height) return;
  const ml = SEG.lado * W, top = SEG.topo * H, bot = chip ? 0.2 * H : SEG.base * H, sw = W - 2 * ml, sh = bot - top;
  const s = Math.min(1, sw / (r.width + 4), sh / (r.height + 4)), w2 = (r.width + 4) * s, h2 = (r.height + 4) * s, cx = r.left + r.width / 2, cy = r.top + r.height / 2;
  const nx = Math.min(W - ml - w2 / 2, Math.max(ml + w2 / 2, cx)), ny = Math.min(bot - h2 / 2, Math.max(top + h2 / 2, cy));
  if (s === 1 && Math.abs(nx - cx) < 0.5 && Math.abs(ny - cy) < 0.5) return;
  const wr = document.createElementNS(NS, 'g'); wr.setAttribute('transform', `translate(${nx} ${ny}) scale(${s}) translate(${-cx} ${-cy})`);
  nd.parentNode.insertBefore(wr, nd); wr.appendChild(nd);
}
/* guarda de enquadramento: limita o zoom e move o foco para que personagens e objetos visiveis fiquem sempre inteiros na tela */
function guarda(st, posMap, W, H) {
  const rs = Object.values(posMap).filter(a => a.vis && !a.movel && a.x > -0.05 * W && a.x < 1.05 * W).map(a => { const f = a.tipo === 'char' ? 1.3 : 1.05; return { x0: a.x - a.w * f, x1: a.x + a.w * f, y0: a.y - a.h, y1: a.y }; });
  if (!rs.length) return st;
  const x0 = Math.min(...rs.map(r => r.x0)), x1 = Math.max(...rs.map(r => r.x1)), y0 = Math.min(...rs.map(r => r.y0)), y1 = Math.max(...rs.map(r => r.y1));
  const z = Math.min(st.z, Math.max(1, Math.min(W / ((x1 - x0) * 1.08), H / ((y1 - y0) * 1.08)))), hw = W / (2 * z), hh = H / (2 * z);
  let x = st.x, y = st.y; const lo = x1 - hw, hi = x0 + hw, loy = y1 - hh, hiy = y0 + hh;
  if (lo <= hi) x = Math.min(hi, Math.max(lo, x)); if (loy <= hiy) y = Math.min(hiy, Math.max(loy, y));
  return { z, x, y };
}
/* teste: devolve o que esta fora da tela agora (camada fixa) */
function entidades() { return (S ? S.ents : []).filter(e => e.cur && e.cur.vis).map(e => ({ id: e.id, tipo: e.tipo, x0: e.cur.x - e.cur.w * (e.tipo === 'char' ? 1.0 : 1.0), x1: e.cur.x + e.cur.w * 1.0, y0: e.cur.y - e.cur.h, y1: e.cur.y })); }
function verificar() {
  const out = [], W = S.W, H = S.H;
  [S.gHud, S.gChip, S.gCap].forEach(gr => Array.from(gr.childNodes).forEach(nd => { if (!nd.getBoundingClientRect) return; const r = nd.getBoundingClientRect(); if (r.width && (r.left < -1 || r.top < -1 || r.right > W + 1 || r.bottom > H + 1)) out.push({ l: Math.round(r.left), t: Math.round(r.top), r: Math.round(r.right), b: Math.round(r.bottom) }); }));
  return out;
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
    { const hh = e.altura * st.sy, yb = e.ancora === 'centro' ? by + e.altura / 2 : by; e.cur = { x: bx, y: yb, h: hh, w: larg, cy: yb - hh / 2, top: yb - hh, tipo: e.tipo, movel: !!e.movel, vis: st.vis && st.op > 0.2 }; }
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
  // camera (passada 1: zoom/tremor/flash)
  let zm = 1, sx = 0, sy = 0, fl = 0, flCor = '#fff';
  const tr = plano.transicao;
  if (tr === 'zoom') zm *= 1 + 0.12 * (1 - E.out(clamp(t / 0.3))); if (tr === 'flash') fl = Math.max(fl, 0.9 * (1 - clamp(t / 0.25)));
  (plano.gags || []).forEach(g => {
    if (g.tipo === 'zoom_punch') { const u = (t - g.t0) / 0.38; if (u >= 0 && u <= 1) zm *= 1 + (g.amp || 0.1) * Math.sin(u * Math.PI); }
    else if (g.tipo === 'zoom_lento') { const u = clamp((t - g.t0) / Math.max(0.1, g.t1 - g.t0)); if (t >= g.t0) zm *= 1 + (g.amp || 0.12) * E.inout(u); }
    else if (g.tipo === 'shake') { if (t >= g.t0 && t <= g.t1) { const a = (g.amp || 14) * k * clamp(Math.min((t - g.t0) / 0.05, (g.t1 - t) / 0.2)); sx += Math.sin(t * 83) * a; sy += Math.cos(t * 97) * a; } }
    else if (g.tipo === 'flash') { const u = (t - g.t0) / (g.dur || 0.3); if (u >= 0 && u <= 1) { fl = Math.max(fl, (g.forca || 0.95) * (1 - u)); flCor = cor(g.cor, '#fff'); } }
  });
  const cs0 = camState(t, plano, posMap, W, H), cs = guarda({ z: Math.min(1.6, cs0.z * zm), x: cs0.x, y: cs0.y }, posMap, W, H), z = cs.z;   // a camera nunca corta quem esta em cena
  const cxp = Math.min(W - W / (2 * z), Math.max(W / (2 * z), cs.x)), cyp = Math.min(H - H / (2 * z), Math.max(H / (2 * z), cs.y));   // nem mostra fora do cenario
  S.cam.setAttribute('transform', `translate(${sx} ${sy}) translate(${W / 2} ${H / 2}) scale(${z.toFixed(4)}) translate(${-cxp.toFixed(1)} ${-cyp.toFixed(1)})`);
  ctx.zoom = z; ctx.tela = (x, y) => ({ x: sx + W / 2 + z * (x - cxp), y: sy + H / 2 + z * (y - cyp) });   // mundo -> tela (para peças desenhadas na camada fixa)
  // passada 2: efeitos, elementos e textos (os da camada fixa passam pela area segura)
  (plano.gags || []).forEach(g => {
    if (!FX[g.tipo] || g.tipo === 'zoom_punch' || g.tipo === 'zoom_lento' || g.tipo === 'shake' || g.tipo === 'flash') return;
    const cauda = CAUDA[g.tipo] || 0.1;
    if (t >= g.t0 - 0.001 && t <= g.t1 + cauda) {
      const grp = FX_GRUPO[g.tipo] || 'fx', alvo = grp === 'tras' ? S.gTras : grp === 'hud' ? S.gHud : S.gFx, n0 = alvo.childNodes.length;
      FX[g.tipo](alvo, g, t, ctx);
      if (grp === 'hud') Array.from(alvo.childNodes).slice(n0).forEach(nd => seguro(nd, W, H));
    }
  });
  S.flash.setAttribute('opacity', fl.toFixed(3)); S.flash.setAttribute('fill', flCor);
  // chip
  if (S.chip) { const s = (S.horiz ? H : W) * 0.036, c = E.back(clamp((t - 0.2) / 0.35)); S.chip.setAttribute('transform', `translate(${W / 2} ${H * (S.horiz ? 0.08 : 0.072)}) scale(${Math.max(0.01, c)})`); if (S.chip._dot && plano.chip.pisca !== false) S.chip._dot.setAttribute('opacity', Math.sin(t * 6) > -0.3 ? 1 : 0.4); }
  if (S.chip) seguro(S.chip, W, H, true);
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
G.HUMOR_CENA = { carregar, seek, verificar, entidades, pronto: false };
})(window);
