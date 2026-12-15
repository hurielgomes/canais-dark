import * as THREE from "three";
import { ExplainerStage } from "/core/runtime/stage.js";
import { createPhysicalWorld, PhysicalMaterials } from "/core/runtime/physical-world.js";
import { TAU, clamp, lerp, smoothstep, smootherstep, createRng, noise2D, formatNumber } from "/core/runtime/motion.js";

// ───────────────────────── Dados do vídeo (scene.json) ─────────────────────────
const params = new URLSearchParams(location.search);
const SC = await (await fetch(params.get("scene") || "/packs/corkboard/example_scene.json")).json();
const meta = SC.meta || {};
const acts = SC.acts;
const N = acts.length;
const total = meta.duration || acts[N - 1].end;
const pt = String(meta.lang || "en").toLowerCase().startsWith("pt");
const fmt = n => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, pt ? "." : ",");
const PROPS = pt
  ? { memo: ["ARQ. 409", "DOC. 02", "PROC. 17", "00:00:17", "REG. 31"],
      carbon: ["DIÁRIO", "REGISTRO", "ACIONISTAS", "LIVRO-CAIXA", "PAGAMENTOS"], tag: "ARQ." }
  : { memo: ["BOX 409", "FILE 02", "CASE 17", "00:00:17", "REG 31"],
      carbon: ["JOURNAL", "REGISTER", "SHAREHOLDERS", "BANK LEDGER", "PAYMENT LOG"], tag: "FILE" };

// Normaliza janelas de tempo: cada ato precisa de pelo menos 3 s e os atos são contíguos.
acts[0].start = 0;
acts.forEach((a, i) => {
  if (i) a.start = acts[i - 1].end;
  if (a.end - a.start < 3) a.end = a.start + 3;
});
acts[N - 1].end = Math.max(acts[N - 1].end, total);

async function loadImg(url) {
  return new Promise(res => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = url; });
}
for (const a of acts) {
  const ex = a.exhibit || {};
  if (ex.image) ex._img = await loadImg(ex.image);
  if (ex.photo && ex.photo.image) ex.photo._img = await loadImg(ex.photo.image);
}

// Eventos sonoros (Foley procedural do motor) derivados da estrutura dos atos.
const events = [];
const stamps = [];
acts.forEach((a, i) => {
  const ex = a.exhibit || {};
  events.push({ t: a.start + 0.12, sfx: i ? "whoosh" : "click", gain: 0.62 });
  if (i) events.push({ t: a.start + 0.5, sfx: "paper_flip", gain: 0.6 });
  if (ex.circle) events.push({ t: a.start + (ex.circle.at ?? 2.2), sfx: "marker", gain: 0.6 });
  if (ex.highlight) events.push({ t: a.start + (ex.highlight.at ?? 2.2), sfx: "marker", gain: 0.6 });
  if (ex.stamp) { const ts = a.start + (ex.stamp.at ?? 4); events.push({ t: ts, sfx: "stamp", gain: 0.78 }); stamps.push(ts); }
  if (a.metric) {
    const d = a.end - a.start, m0 = a.start + (a.metric.t0 ?? 0.18 * d), m1 = a.start + (a.metric.t1 ?? 0.62 * d);
    for (let k = 0; k < 5; k++) events.push({ t: m0 + (m1 - m0) * k / 4, sfx: "data_tick", gain: 0.42 });
  }
});
events.push({ t: Math.max(0, total - 2.4), sfx: "riser", gain: 0.5 });
events.sort((x, y) => x.t - y.t);

const stage = new ExplainerStage({
  id: meta.id || "corkboard",
  title: meta.title || "Evidence board",
  duration: total,
  fps: 30,
  chapters: acts.map((a, i) => ({ title: a.title, start: a.start, end: a.end })),
  captions: acts.map(a => ({ start: a.start, end: a.end, text: a.text || "" })),
  events,
});
stage.meta.narration = acts.map(a => a.text || "").join(" ");
stage.meta.bgm = meta.bgm || "docu_drone";
stage.meta.lang = pt ? "pt" : "en";

const world = createPhysicalWorld("noir-maquette", { floor: false, fogDensity: 0, exposure: 1.04 });
const { scene, camera, renderer, sun, hemi, rim } = world;
const V = THREE.Vector3;
const serif = 'Georgia, "Times New Roman", serif';
const sans = '"Helvetica Neue", Arial, sans-serif';
const mono = '"Courier New", Courier, monospace';
const ink = "#201f1e", oxblood = "#a51522", ivory = "#fff4dc";
const pitch = 6.4;
const wallCenter = (N - 1) * pitch / 2 + 0.5 * pitch;
const boardW = (N - 1) * pitch + 3.4 * pitch;
const deskY = -2.24;
const centers = acts.map((_, i) => new V(pitch * i, [0.08, 0.24, 0.03, 0.16][i % 4], 0.18));

scene.background = new THREE.Color("#171213");
scene.environmentIntensity = 0.24;
hemi.intensity = 0.44;
hemi.color.set("#a9cbff");
hemi.groundColor.set("#66504d");
sun.castShadow = false;
sun.position.set(4, 3, 7);
sun.color.set("#ffe7c5");
sun.intensity = 0.19;
rim.position.set(7, 2, 0.9);
rim.color.set("#9ecaff");
rim.intensity = 1.08;
const key = new THREE.SpotLight(0xffdfb8, 178, 18, 0.69, 0.79, 2);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
key.shadow.camera.near = 1;
key.shadow.camera.far = 16;
key.shadow.bias = -0.00011;
key.shadow.normalBias = 0.005;
key.shadow.intensity = 0.86;
scene.add(key, key.target);

/*@@HELPERS@@*/
/*@@CITY@@*/
/*@@INSTANT@@*/
/*@@MARKS@@*/
/*@@PROPCARDS@@*/
/*@@CORK@@*/
/*@@MATERIALS@@*/

// Mesa e parede de cortiça dimensionadas pelo número de provas.
cork.repeat.set(8 * boardW / 40, 2);
mesh(new THREE.PlaneGeometry(boardW, 10), new THREE.MeshStandardMaterial({
  map: cork, bumpMap: cork, bumpScale: 0.007, roughness: 0.96,
}), wallCenter, deskY + 5, 0, false);
block(wood, wallCenter, deskY - 0.22, 5.88, boardW, 0.44, 12);
block(wood, wallCenter, deskY + 0.14, 0.08, boardW, 0.28, 0.29);
block(brass, wallCenter, deskY + 0.25, 0.232, boardW, 0.018, 0.014);
block(wood, wallCenter, deskY + 0.28, 0.102, boardW, 0.046, 0.206);
block(darkMetal, wallCenter, deskY + 0.217, 0.232, boardW, 0.018, 0.025);
block(darkMetal, wallCenter, deskY + 0.04, 0.24, boardW, 0.047, 0.028);

/*@@MOUNTS@@*/

// ───────────────────────── Provas (uma por ato) ─────────────────────────
function wrapLines(g, str, font, maxW) {
  g.font = font;
  const words = String(str).split(/\s+/).filter(Boolean);
  const lines = [];
  let cur = "";
  for (const w of words) {
    const c = cur ? cur + " " + w : w;
    if (g.measureText(c).width <= maxW || !cur) cur = c; else { lines.push(cur); cur = w; }
  }
  if (cur) lines.push(cur);
  return lines;
}
function photoCanvas(ex, seed) {
  if (ex && ex._img) {
    const g = surface(960, 700);
    const r = Math.max(960 / ex._img.width, 700 / ex._img.height);
    const w = ex._img.width * r, h = ex._img.height * r;
    g.drawImage(ex._img, (960 - w) / 2, (700 - h) / 2, w, h);
    const burn = g.createRadialGradient(470, 252, 164, 460, 320, 617);
    burn.addColorStop(0, "#070e1700");
    burn.addColorStop(1, "#010711ba");
    rect(g, 0, 0, 960, 700, burn);
    grain(g, seed, 31);
    return g.canvas;
  }
  return city(seed, !!(ex && ex.bank));
}
// Fração de progresso empacotada num número, para o repintor só atualizar quando algo muda.
const pack2 = (a, b) => Math.round(a * 200) + 1000 * Math.round(b * 20);
const unpack2 = p => [(p % 1000) / 200, Math.floor(p / 1000) / 20];

function photoPrint(act, i) {
  const ex = act.exhibit;
  const g = instant(photoCanvas(ex, 11 + i * 7), String(ex.caption || act.title).toUpperCase(), i + 1);
  return { mat: plate(g, true), w: 3.65, h: 3.35 };
}
function documentPrint(act, i) {
  const ex = act.exhibit, t0 = act.start;
  const g = stock(800, 920, ex.heading || "doc" + i, "#f1e2c1");
  type(g, String(ex.heading || (pt ? "DOCUMENTO" : "DOCUMENT")).toUpperCase(), 400, 120, 54, serif, ink, "center", 700, 700);
  rule(g, 56, 146, 744, 146, ink, 5);
  if (ex.subtitle) type(g, ex.subtitle, 400, 196, 30, mono, "#4a3b2c", "center", 500, 690);
  const rows = (ex.rows || []).slice(0, 8);
  const y0 = 270, step = Math.min(78, 560 / Math.max(rows.length, 1));
  rows.forEach(([a, b], k) => {
    const y = y0 + k * step;
    rule(g, 56, y + 22, 744, y + 22, "#604832a0", 2);
    type(g, a, 62, y, 34, mono, ink, "left", 700, 380);
    if ((ex.redact || []).includes(k)) redaction(g, 470, y - 30, 270, 36);
    else type(g, b, 738, y, 34, mono, ink, "right", 700, 320);
  });
  if (ex.seal) seal(g, 150, 836, 70, ex.seal === true ? "A" : String(ex.seal)[0], "#304b61");
  const cAt = t0 + (ex.circle ? (ex.circle.at ?? 2.2) : 9e9), sAt = t0 + (ex.stamp ? (ex.stamp.at ?? 4) : 9e9);
  const crow = ex.circle ? (ex.circle.row ?? 0) : 0;
  const mat = annotated(g,
    t => pack2(clamp((t - cAt) / 0.75), smoothstep(sAt, sAt + 0.12, t)),
    (g, p) => {
      const [pc, ps] = unpack2(p);
      if (ex.circle) circleMark(g, 400, y0 + crow * step - 10, 310, 46, pc);
      if (ex.stamp && ps > 0) imprint(g, String(ex.stamp.text).toUpperCase(), 540, 800, 340, 100, -0.11, ps);
    });
  return { mat, w: 3.5, h: 4.03 };
}
function ledgerPrint(act, i) {
  const ex = act.exhibit, t0 = act.start;
  const g = stock(630, 840, ex.heading || "ledger" + i, "#c1ac88");
  type(g, String(ex.heading || (pt ? "LIVRO-CAIXA" : "LEDGER")).toUpperCase(), 46, 83, 43, serif, ink, "left", 700, 530);
  rule(g, 40, 100, 588, 100, ink, 4);
  const rows = (ex.rows || []).slice(0, 14);
  const step = Math.min(46, 640 / Math.max(rows.length, 1));
  rows.forEach(([a, b], k) => {
    const y = 152 + k * step;
    rule(g, 40, y + 10, 588, y + 10, "#604832a0");
    type(g, a, 54, y, 24, mono, ink, "left", 700, 330);
    type(g, b, 572, y, 25, mono, ink, "right", 700, 200);
  });
  rule(g, 377, 115, 377, 150 + rows.length * step - 18);
  if (ex.total) {
    const y = 152 + rows.length * step + 22;
    rule(g, 40, y - 30, 588, y - 30, ink, 5);
    type(g, ex.total[0], 54, y + 12, 28, mono, ink, "left", 800, 320);
    type(g, ex.total[1], 572, y + 12, 30, mono, oxblood, "right", 800, 220);
  }
  const hAt = t0 + (ex.highlight ? (ex.highlight.at ?? 2.2) : 9e9);
  const hrow = ex.highlight ? (ex.highlight.row ?? 0) : 0;
  const mat = annotated(g, t => pack2(clamp((t - hAt) / 0.75), 0), (g, p) => {
    const [pc] = unpack2(p);
    if (ex.highlight) circleMark(g, 315, 152 + hrow * step - 8, 290, 28, pc);
  });
  return { mat, w: 3.15, h: 4.2 };
}
function newspaperPrint(act, i) {
  const ex = act.exhibit;
  const g = stock(1000, 940, "news" + i, "#eee4cd");
  type(g, ex.masthead || (pt ? "O Jornal da Manhã" : "The Morning Record"), 500, 149, 87, serif, ink, "center", 700, 918);
  rule(g, 43, 170, 957, 170, ink, 7);
  type(g, pt ? "EDIÇÃO DA MANHÃ" : "MORNING EDITION", 47, 209, 27);
  type(g, ex.section || (pt ? "NEGÓCIOS    /    MERCADOS" : "BUSINESS    /    MARKETS"), 957, 209, 27, mono, ink, "right");
  rule(g, 43, 227, 957, 227);
  const head = String(ex.headline || act.title);
  let py = 392, ph = 465;
  if (head.length > 20) {
    const lines = wrapLines(g, head, "700 92px " + serif, 900).slice(0, 2);
    lines.forEach((ln, k) => type(g, ln, 500, 318 + k * 92, 92, serif, ink, "center", 700, 922));
    py = 430; ph = 427;
  } else type(g, head, 500, 349, 113, serif, ink, "center", 700, 922);
  g.save();
  g.filter = "grayscale(1) contrast(1.23)";
  const ph0 = photoCanvas(ex.photo || {}, 96 + i);
  const sh = Math.min(700, 960 * ph / 908);
  g.drawImage(ph0, 0, (700 - sh) / 2, 960, sh, 45, py, 908, ph);
  g.restore();
  for (let y = py; y < py + ph; y += 4) rect(g, 45, y, 908, 1.2, "#f1e6c933");
  type(g, ex.caption || "", 47, 900, 30, serif, ink, "left", 700, 900);
  const crease = g.createLinearGradient(456, 0, 526, 0);
  for (const [u, c] of [[0, "#41332a00"], [.5, "#5344372d"], [.55, "#fff5d748"], [1, "#fff5d700"]]) crease.addColorStop(u, c);
  rect(g, 456, 0, 70, 940, crease);
  return { mat: plate(g), w: 3.7, h: 3.48 };
}
function notePrint(act, i) {
  const ex = act.exhibit;
  const g = stock(720, 540, "note" + i, "#f0df8a");
  const font = "700 italic 46px " + mono;
  const lines = wrapLines(g, ex.text || act.title, font, 620).slice(0, 7);
  lines.forEach((ln, k) => type(g, ln, 48, 96 + k * 62, 46, mono, "#2a2418", "left", 700, 640));
  rule(g, 48, 108 + (lines.length - 1) * 62, 48 + Math.min(620, g.measureText(lines[lines.length - 1]).width), 112 + (lines.length - 1) * 62, oxblood, 6);
  return { mat: plate(g), w: 3.2, h: 2.4 };
}
function buildPrint(act, i) {
  act.exhibit = act.exhibit || { kind: "note", text: act.title };
  switch (act.exhibit.kind) {
    case "photo": return photoPrint(act, i);
    case "document": return documentPrint(act, i);
    case "ledger": return ledgerPrint(act, i);
    case "newspaper": return newspaperPrint(act, i);
    default: return notePrint(act, i);
  }
}

// ───────────────────────── Montagem do mural ─────────────────────────
const ledgers = Array.from({ length: 5 }, (_, i) => plate(carbon(i)));
const indexCards = Array.from({ length: 10 }, (_, i) => plate(memo(i)));
const heroes = acts.map((act, i) => {
  const { x, y } = centers[i];
  const P = buildPrint(act, i);
  const sign = i % 2 ? 1 : -1;
  const angle = sign * (0.04 + 0.04 * ((i * 37) % 5) / 4);
  block(kraft, x - 0.19 * sign, y + 0.02, 0.045, P.w * 1.052, P.h * 1.036, 0.048, -angle * 0.76);
  mount(ledgers[i % 5], x + 0.27 * sign, y + 0.01, 0.098, P.w * 0.94, P.h * 1.01, -angle * 1.34);
  const hero = mount(P.mat, x, y, 0.185, P.w, P.h, angle);
  const top = tack(hero, -0.2 * sign, 1.08);
  const high = tack(mount(indexCards[(i + 5) % 10], x + 0.44 * sign, y + P.h / 2 + 0.78, 0.095, 2.54, 1.34, -sign * 0.109), 0, 0.93);
  return { top, high, x, y, w: P.w, h: P.h, angle };
});
const mids = acts.slice(0, -1).map((act, i) => {
  const sign = i % 2 ? 1 : -1;
  const x = pitch * i + pitch * 0.5 + [0.18, -0.08, -0.22, 0.16][i % 4], y = [0.31, 0.18, 0.37, 0.19][i % 4];
  mount(ledgers[(i + 1) % 5], x + sign * 0.22, y, 0.04, 2.34, 3.15, sign * 0.09);
  const tag = PROPS.tag + " 0" + ((i + 1) % 10);
  const print = mount(plate(instant(city(40 + i * 13, i % 2 === 1), tag, i + 20), true), x, y, 0.129, 2.31, 2.08, sign * 0.117);
  const top = tack(print, -0.13 * sign, 0.87, 0.047);
  const low = tack(mount(indexCards[(i + 2) % 10], x - 0.13 * sign, -1.3, 0.153, 1.78, 0.85, -sign * 0.068), 0, 0.76, 0.042);
  return { top, low };
});

/*@@YARN@@*/
// Fio principal: entra pelo lado esquerdo e salta de prova em prova, um pouco antes da câmera.
thread(pin(-pitch * 0.62, 2.66), heroes[0].top, 0.1, 0.9, true);
for (let i = 0; i < N - 1; i++) {
  const endT = acts[i].end;
  thread(heroes[i].top, mids[i].top, endT - 1.8, 0.7, true);
  thread(mids[i].top, heroes[i + 1].top, endT - 1.2, 0.9, true);
  thread(heroes[i].high, mids[i].low);
  thread(mids[i].low, heroes[i + 1].high);
  thread(heroes[i].high, heroes[i + 1].high);
}
thread(heroes[N - 1].high, pin(centers[N - 1].x + 3.4, 2.4));
installPins();
/*@@TRACE@@*/
/*@@DUST@@*/
/*@@OPTICS@@*/
/*@@EXPOSE@@*/

// ───────────────────────── Câmera ─────────────────────────
// Chaves: [tempo, X do alvo, Y do alvo, altura (wide), largura (retrato), yaw, elevação, roll].
function makePath(portrait) {
  const path = [];
  acts.forEach((a, i) => {
    const h = heroes[i], d = a.end - a.start, s = a.start, e = a.end, sg = i % 2 ? 1 : -1;
    const wide = clamp(h.h * 2.05, 6.0, 8.6), tall = clamp(h.w * 1.38, 4.2, 5.6);
    const t2 = s + 0.4 * d, t3 = Math.max(t2 + 0.3, e - 1.05);
    path.push([s,  h.x - 0.10, h.y + 0.05, wide * 1.04, tall * 1.03, -0.17, 0.12, 0.03 * sg]);
    path.push([t2, h.x + 0.02, h.y + 0.00, wide * 0.97, tall * 0.97, -0.03, 0.09, -0.01 * sg]);
    path.push([t3, h.x + 0.10, h.y + 0.02, wide,        tall,         0.14, 0.085, -0.02 * sg]);
  });
  const L = heroes[N - 1];
  path.push([total, L.x - (portrait ? 0.06 : 2.6), L.y + 0.1, 8.6, 6.0, 0.02, 0.125, 0.0]);
  return path;
}
const dollyPaths = [makePath(false), makePath(true)];
function shot(t, portrait) {
  const path = dollyPaths[Number(portrait)];
  let i = 0;
  while (i < path.length - 2 && t > path[i + 1][0]) i++;
  const a = path[i], b = path[i + 1], dt = b[0] - a[0];
  const u = clamp((t - a[0]) / dt);
  function sample(k) {
    const slope = (p, q) => (q[k] - p[k]) / (q[0] - p[0]);
    const d = slope(a, b);
    const tangent = s => d * s > 0 ? 2 * d * s / (d + s) : 0;
    const m0 = i ? tangent(slope(path[i - 1], a)) : d;
    const m1 = i + 2 < path.length ? tangent(slope(b, path[i + 2])) : d;
    return lerp(a[k], b[k], u * u * (3 - 2 * u)) + dt * u * (1 - u) * ((1 - u) * m0 - u * m1);
  }
  return { x: sample(1), y: sample(2), span: sample(portrait ? 4 : 3),
    yaw: sample(5) * (portrait ? 0.7 : 1), tilt: sample(6), bank: sample(7) };
}
/*@@IMPACT@@*/
function direct(t, st) {
  const portrait = st.isPortrait;
  const { x, y, span, yaw, tilt, bank } = shot(t, portrait);
  const hit = stamps.reduce((s, ts) => s + impact(t, ts), 0);
  const target = new V(x, y + 0.034 * hit, 0.2);
  camera.aspect = st.W / st.H;
  camera.fov = portrait ? 49 : 33;
  const distance = span / ((portrait ? camera.aspect : 1) * 2 * Math.tan(camera.fov * Math.PI / 360));
  camera.position.set(Math.sin(yaw) * Math.cos(tilt), Math.sin(tilt), Math.cos(yaw) * Math.cos(tilt))
    .multiplyScalar(distance).add(target);
  camera.lookAt(target);
  camera.rotateZ(bank + 0.005 * hit);
  camera.setViewOffset(st.W, st.H, 0, st.H * (portrait ? 0.099 : 0.114), st.W, st.H);

  // A lâmpada antecipa cada descoberta e se abre no final.
  const ahead = shot(Math.min(total, t + 0.19), portrait).x - x;
  const pan = Math.sin(t * 1.07 - 1.21);
  const travel = Math.cos(t * 0.68 + 0.3);
  const pull = smootherstep(total - 2.4, total, t);
  key.position.set(x - 3.18 + 1.1 * pan + ahead, y + 4.35, 5.68);
  key.target.position.set(x + 0.69 * pan + ahead, y + 0.38 * travel - 0.3, 0);
  key.angle = 0.635 + (portrait ? 0.05 : 0.245) * pull;
  key.intensity = (179 + 5 * travel) * (1 + 0.13 * pull) * (1 - 0.112 * pan);
  optics.focus.value = distance - 0.035;
  optics.sweep.value = 0.1 + pan * 0.13 + ahead * 0.084;
  optics.pull.value = portrait ? 0 : pull;
}

// ───────────────────────── Terço inferior ─────────────────────────
function actIndex(t) {
  let i = 0;
  while (i < N - 1 && t >= acts[i + 1].start) i++;
  return i;
}
function lowerThird(t, st) {
  const { ctx: g, W, H, safe, isPortrait: p } = st;
  const i = actIndex(t), act = acts[i], age = t - act.start, dur = act.end - act.start;
  const l = safe.left + 12, r = safe.right - 12, width = r - l;
  const base = safe.bottom - (p ? 48 : 40);
  const m = act.metric || null;
  const top = safe.top + (p ? 44 : 34);
  const veil = g.createLinearGradient(0, 0, 0, H);
  for (const [stop, alpha] of [[0, 0.84], [0.097, 0.60], [0.21, 0], [p ? 0.59 : 0.60, 0],
    [p ? 0.674 : 0.735, 0.69], [p ? 0.8 : 0.87, 0.91], [1, 0.98]])
    veil.addColorStop(stop, "rgba(7,8,13," + alpha + ")");
  rect(g, 0, 0, W, H, veil);

  const scarlet = "#f32238";
  const label = (str, x, y, size, limit, opts = {}) => st.drawText(str, x, y, {
    size, family: sans, weight: 700, color: ivory, maxWidth: limit,
    shadowColor: "#000a", shadowBlur: 8, ...opts,
  });
  for (let j = 0; j < 3; j++) rect(g, l, top - 22 + j * 9, [34, 24, 30][j], 6, scarlet);
  label(String(meta.brand || "").toUpperCase(), l + 51, top, p ? 29 : 23, width * 0.6,
    { letterSpacing: p ? 4 : 4.6, role: "masthead" });
  label(String(i + 1).padStart(2, "0") + "  /  " + String(N).padStart(2, "0"), r, top, p ? 28 : 23, width * 0.27,
    { align: "right", family: mono, role: "chapter" });

  // Legenda em até duas linhas, sem encolher a fonte até ficar ilegível.
  const capSize = p ? 40 : 36, capLH = p ? 48 : 44;
  const capW = p ? width - 8 : (m ? width * 0.595 : width * 0.8);
  const capLines = wrapLines(g, act.caption || act.text || "", "500 " + capSize + "px " + sans, capW).slice(0, 2);
  const capBase = p ? base - 179 : base;
  const titleY = p ? base - 270 : base - 83 - (capLines.length - 1) * capLH;
  const inBeat = i ? smootherstep(0, 0.35, age) : 1;
  const outBeat = i < N - 1 ? smootherstep(dur - 0.3, dur, age) : 0;
  const rise = 7 * (1 - inBeat) - 6 * outBeat;
  const titleLimit = p ? width - 44 : (m ? width * 0.585 : width * 0.8);
  g.save();
  g.globalAlpha = 1 - 0.13 * outBeat;
  rect(g, l, titleY - 72 + rise, 8, 73, scarlet);
  label(act.title, l + 31, titleY + rise, p ? 103 : 101, titleLimit,
    { family: serif, letterSpacing: -1.6, role: "headline", shadowBlur: 18 });
  capLines.forEach((ln, k) => label(ln, l, capBase + rise + k * capLH - (capLines.length - 1) * capLH * (p ? 0 : 1), capSize,
    capW, { weight: 500, color: "#f2e7d3", role: "caption" }));
  g.restore();

  if (m) {
    const mp = smootherstep(m.t0 ?? 0.18 * dur, m.t1 ?? 0.62 * dur, age);
    const value = lerp(m.from ?? 0, m.to, mp);
    const metricY = p ? base - 13 : base - 84;
    if (p) {
      rect(g, l, base - 111, width, 2, "#f7eacd66");
      rect(g, l, base - 111, 102, 4, scarlet);
    } else {
      rect(g, r - 65, metricY - 40, 65, 5, scarlet);
    }
    label(String(m.label || "").toUpperCase(), p ? l : r, metricY, p ? 24 : 23, width * (p ? 0.5 : 0.31),
      { letterSpacing: 2.8, align: p ? "left" : "right", color: "#edd2a6", role: "metric" });
    label((m.prefix || "") + fmt(value) + (m.suffix || ""), r, base, p ? 65 : 69, width * (p ? 0.63 : 0.36),
      { align: "right", family: mono, letterSpacing: -2, color: m.alert ? "#ff4351" : ivory, role: "counter" });
  }
}

stage.start((t, st) => {
  direct(t, st);
  for (const update of inkTracks) update(t);
  trace(t);
  expose(t, st);
  lowerThird(t, st);
});
