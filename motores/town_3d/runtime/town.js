/* Town 3D — runtime fixo orientado a dados (Three.js r128 + Canvas 2D).
 * Le ./spec.json (gerado por criar_town.py) e expoe window.renderAtTime(t), uma funcao PURA do tempo:
 * a mesma imagem para o mesmo t, sem relogio, sem estado acumulado, sem Math.random.
 * Nada aqui depende do tema: o tema entra so pelos dados do spec (regra, cenas, objetos, tempos). */
(function () {
"use strict";

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
const backOut = (t) => { t = clamp(t); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); };
function rng(seed) { // mulberry32
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const FONT = '"TownFont","Fredoka","Fredoka One","Baloo 2","Nunito","Trebuchet MS","Segoe UI",Arial,sans-serif';
const sa = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "");

const TOWN = window.TOWN = { ready: null, errors: [], stepTimes: () => [], info: {} };
window.addEventListener("error", (e) => TOWN.errors.push(String(e.message || e)));

TOWN.ready = (async function main() {
  const SPEC = await (await fetch("./spec.json?" + Date.now())).json();
  const W = SPEC.W, H = SPEC.H, P = H > W;
  document.documentElement.style.setProperty("--W", W + "px");
  document.documentElement.style.setProperty("--H", H + "px");
  const stage = document.getElementById("stage");
  stage.style.width = W + "px"; stage.style.height = H + "px";
  const glCanvas = document.getElementById("glCanvas"), hudCanvas = document.getElementById("hudCanvas");
  for (const c of [glCanvas, hudCanvas]) { c.width = W; c.height = H; c.style.width = W + "px"; c.style.height = H + "px"; }
  const hud = hudCanvas.getContext("2d");
  try { await document.fonts.load('800 40px "TownFont"'); await document.fonts.ready; } catch (e) { /* fonte opcional */ }

  // ------------------------------------------------------------------ paleta
  const ACCENTS = { coral: 0xff5a4f, laranja: 0xff9a1f, roxo: 0x8e5bff, magenta: 0xe83fa8, turquesa: 0x14c2b2 };
  const ACC = ACCENTS[SPEC.cor_regra] || ACCENTS.coral;
  const accCss = "#" + ACC.toString(16).padStart(6, "0");
  const PAL = {
    sky: 0x8fd3ff, dusk: 0xffb48a, grass: 0x7ec26b, grassDark: 0x69ae5a, asphalt: 0x3c4150, pave: 0xdcd8cc, paveEdge: 0xc7c2b4,
    line: 0xf4f1e6, ink: 0x1d1c2b, glass: 0x4a6a8a, door: 0x6b4a3a, trunk: 0x8b5e3c, crown: [0x4fa35a, 0x62b768, 0x3f9250],
    walls: [0xf6e7c8, 0xf2c9c0, 0xbfe0ea, 0xcfe3b5, 0xf3d9a0, 0xe3d0ef, 0xf9f1de],
    roofs: [0xc8634a, 0x7d8aa5, 0x8a6f5b, 0x5f8f7a, 0xa05a7a],
    lamp: 0xffe9a8, metal: 0x5a5f6b, white: 0xffffff, skin: [0xf2c9a0, 0xd9a070, 0x9c6b45, 0xf6d7b8],
    shirts: [0x3d7be0, 0xe0b43d, 0x44b36b, 0xb06ae0, 0xe07a3d, 0x3dc2c2, 0xe05a8a], pants: [0x2f3a5a, 0x4a4a55, 0x5b4636, 0x24435a],
  };
  const color = (c) => new THREE.Color(c);

  // ------------------------------------------------------------------ renderer / cena
  const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(W, H, false);
  renderer.setPixelRatio(1);
  const scene = new THREE.Scene();
  const skyDay = color(PAL.sky), skyDusk = color(PAL.dusk);
  scene.background = skyDay.clone();
  scene.fog = new THREE.Fog(skyDay.clone(), 48, 150);
  const cam = new THREE.PerspectiveCamera(P ? 58 : 44, W / H, 0.1, 500);
  scene.add(new THREE.AmbientLight(0xffffff, 0.5));
  const sun = new THREE.DirectionalLight(0xffffff, 0.62);
  sun.position.set(-0.55, 1.0, 0.62);
  scene.add(sun);
  const gradData = new Uint8Array([30, 30, 30, 150, 150, 150, 255, 255, 255]);
  const gradientMap = new THREE.DataTexture(gradData, 3, 1, THREE.RGBFormat);
  gradientMap.minFilter = gradientMap.magFilter = THREE.NearestFilter;
  gradientMap.needsUpdate = true;
  const toonMat = new THREE.MeshToonMaterial({ vertexColors: true, gradientMap });
  const inkMat = new THREE.MeshBasicMaterial({ color: PAL.ink, side: THREE.BackSide, fog: false });

  // ------------------------------------------------------------------ lote de caixas (corpo + contorno de tinta)
  const FACES = [
    [[0, 0, 1], [[-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]]],
    [[0, 0, -1], [[1, -1, -1], [-1, -1, -1], [-1, 1, -1], [1, 1, -1]]],
    [[1, 0, 0], [[1, -1, 1], [1, -1, -1], [1, 1, -1], [1, 1, 1]]],
    [[-1, 0, 0], [[-1, -1, -1], [-1, -1, 1], [-1, 1, 1], [-1, 1, -1]]],
    [[0, 1, 0], [[-1, 1, 1], [1, 1, 1], [1, 1, -1], [-1, 1, -1]]],
    [[0, -1, 0], [[-1, -1, -1], [1, -1, -1], [1, -1, 1], [-1, -1, 1]]],
  ];
  class Batch {
    constructor() { this.b = { p: [], n: [], c: [], i: [] }; this.h = { p: [], n: [], c: [], i: [] }; }
    box(cx, cy, cz, w, h, d, col, ry = 0, hull = true, e = 0.05) {
      this._box(this.b, cx, cy, cz, w, h, d, ry, color(col));
      if (hull) this._box(this.h, cx, cy, cz, w + 2 * e, h + 2 * e, d + 2 * e, ry, null);
      return this;
    }
    _box(t, cx, cy, cz, w, h, d, ry, c) {
      const hw = w / 2, hh = h / 2, hd = d / 2, cs = Math.cos(ry), sn = Math.sin(ry);
      for (const [nrm, cor] of FACES) {
        const base = t.p.length / 3;
        for (const [sx, sy, sz] of cor) {
          const x = sx * hw, y = sy * hh, z = sz * hd;
          t.p.push(cx + x * cs + z * sn, cy + y, cz - x * sn + z * cs);
          t.n.push(nrm[0] * cs + nrm[2] * sn, nrm[1], -nrm[0] * sn + nrm[2] * cs);
          if (c) t.c.push(c.r, c.g, c.b);
        }
        t.i.push(base, base + 1, base + 2, base, base + 2, base + 3);
      }
    }
    _geo(t, withColor) {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.Float32BufferAttribute(t.p, 3));
      g.setAttribute("normal", new THREE.Float32BufferAttribute(t.n, 3));
      if (withColor) g.setAttribute("color", new THREE.Float32BufferAttribute(t.c, 3));
      g.setIndex(new THREE.Uint32BufferAttribute(t.i, 1));
      return g;
    }
    group() {
      const grp = new THREE.Group();
      if (this.b.p.length) grp.add(new THREE.Mesh(this._geo(this.b, true), toonMat));
      if (this.h.p.length) grp.add(new THREE.Mesh(this._geo(this.h, false), inkMat));
      return grp;
    }
  }

  // ------------------------------------------------------------------ texturas de texto / icones
  function canvasTex(w, h, draw) {
    const c = document.createElement("canvas"); c.width = w; c.height = h;
    const g = c.getContext("2d"); draw(g, w, h);
    const t = new THREE.CanvasTexture(c); t.anisotropy = 4; t.needsUpdate = true; return t;
  }
  function fitText(g, text, maxW, size, weight = 800) {
    let s = size;
    g.font = `${weight} ${s}px ${FONT}`;
    while (g.measureText(text).width > maxW && s > 14) { s -= 2; g.font = `${weight} ${s}px ${FONT}`; }
    return s;
  }
  function wrapLines(g, text, maxW, size, maxLines = 2) {
    let s = size, lines = [];
    for (let k = 0; k < 8; k++) {
      g.font = `800 ${s}px ${FONT}`;
      const words = String(text).split(/\s+/); lines = []; let cur = "";
      for (const w of words) {
        const tryL = cur ? cur + " " + w : w;
        if (g.measureText(tryL).width <= maxW || !cur) cur = tryL; else { lines.push(cur); cur = w; }
      }
      if (cur) lines.push(cur);
      if (lines.length <= maxLines && lines.every((l) => g.measureText(l).width <= maxW)) break;
      s = Math.round(s * 0.88);
    }
    return { lines, size: s };
  }
  function drawIcon(g, name, cx, cy, r, col) {
    g.save(); g.translate(cx, cy); g.lineCap = "round"; g.lineJoin = "round";
    g.strokeStyle = col; g.fillStyle = col; g.lineWidth = r * 0.2;
    const arrow = (dx, dy) => {
      g.save(); g.rotate(Math.atan2(dy, dx));
      g.beginPath(); g.moveTo(-r * 0.8, 0); g.lineTo(r * 0.2, 0); g.stroke();
      g.beginPath(); g.moveTo(r * 0.85, 0); g.lineTo(r * 0.15, -r * 0.6); g.lineTo(r * 0.15, r * 0.6); g.closePath(); g.fill(); g.restore();
    };
    if (name === "proibido") {
      g.beginPath(); g.arc(0, 0, r * 0.85, 0, Math.PI * 2); g.stroke();
      g.beginPath(); g.moveTo(-r * 0.6, r * 0.6); g.lineTo(r * 0.6, -r * 0.6); g.stroke();
    } else if (name === "seta_esq") arrow(-1, 0);
    else if (name === "seta_dir") arrow(1, 0);
    else if (name === "seta_cima") arrow(0, -1);
    else if (name === "exclamacao") {
      g.font = `900 ${r * 2.1}px ${FONT}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("!", 0, r * 0.08);
    } else if (name === "interrogacao") {
      g.font = `900 ${r * 2.1}px ${FONT}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("?", 0, r * 0.08);
    } else if (name === "dinheiro") {
      g.beginPath(); g.arc(0, 0, r * 0.85, 0, Math.PI * 2); g.stroke();
      g.font = `900 ${r * 1.4}px ${FONT}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("$", 0, r * 0.06);
    } else if (name === "relogio") {
      g.beginPath(); g.arc(0, 0, r * 0.85, 0, Math.PI * 2); g.stroke();
      g.beginPath(); g.moveTo(0, 0); g.lineTo(0, -r * 0.55); g.moveTo(0, 0); g.lineTo(r * 0.4, r * 0.18); g.stroke();
    } else if (name === "estrela") {
      g.beginPath();
      for (let k = 0; k < 10; k++) { const a = -Math.PI / 2 + k * Math.PI / 5, rr = k % 2 ? r * 0.42 : r * 0.95; g.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); }
      g.closePath(); g.fill();
    } else if (name === "coracao") {
      g.beginPath(); g.moveTo(0, r * 0.75);
      g.bezierCurveTo(-r * 1.2, -r * 0.1, -r * 0.7, -r * 0.95, 0, -r * 0.35);
      g.bezierCurveTo(r * 0.7, -r * 0.95, r * 1.2, -r * 0.1, 0, r * 0.75); g.fill();
    } else if (name === "mais") {
      g.beginPath(); g.moveTo(-r * 0.7, 0); g.lineTo(r * 0.7, 0); g.moveTo(0, -r * 0.7); g.lineTo(0, r * 0.7); g.stroke();
    } else { // padrao: ponto de exclamacao em circulo
      g.beginPath(); g.arc(0, 0, r * 0.85, 0, Math.PI * 2); g.stroke();
      g.font = `900 ${r * 1.3}px ${FONT}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("!", 0, r * 0.06);
    }
    g.restore();
  }
  // placa: icone grande + texto
  function signTexture(icone, rotulo, bg, fg, accent) {
    return canvasTex(512, 640, (g, w, h) => {
      g.fillStyle = bg; g.fillRect(0, 0, w, h);
      const hasText = !!rotulo;
      if (icone && icone !== "nenhum") drawIcon(g, icone, w / 2, hasText ? h * 0.36 : h / 2, w * (hasText ? 0.3 : 0.36), accent);
      if (hasText) {
        const { lines, size } = wrapLines(g, rotulo, w * 0.86, 88, 3);
        g.fillStyle = fg; g.textAlign = "center"; g.textBaseline = "middle";
        const y0 = (icone && icone !== "nenhum") ? h * 0.72 : h * 0.5;
        lines.forEach((l, k) => g.fillText(l, w / 2, y0 + (k - (lines.length - 1) / 2) * size * 1.08));
      }
    });
  }
  function bannerTexture(texto, bg, fg, w = 1024, h = 256) {
    return canvasTex(w, h, (g) => {
      g.fillStyle = bg; g.fillRect(0, 0, w, h);
      const s = fitText(g, texto, w * 0.9, 150);
      g.fillStyle = fg; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(texto, w / 2, h / 2 + s * 0.04);
    });
  }
  function textPlane(tex, pw, ph) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(pw, ph), new THREE.MeshBasicMaterial({ map: tex, fog: false }));
    return m;
  }
  function labelSprite(texto, accentCss) { // etiqueta que sempre encara a camera
    const w = 512, h = 160;
    const tex = canvasTex(w, h, (g) => {
      const r = 44; g.fillStyle = "#1d1c2b";
      g.beginPath(); g.moveTo(r, 0); g.arcTo(w, 0, w, h, r); g.arcTo(w, h, 0, h, r); g.arcTo(0, h, 0, 0, r); g.arcTo(0, 0, w, 0, r); g.fill();
      g.fillStyle = accentCss; const m = 8;
      g.beginPath(); g.moveTo(r, m); g.arcTo(w - m, m, w - m, h - m, r - 6); g.arcTo(w - m, h - m, m, h - m, r - 6); g.arcTo(m, h - m, m, m, r - 6); g.arcTo(m, m, w - m, m, r - 6); g.fill();
      const { lines, size } = wrapLines(g, texto, w * 0.84, 84, 2);
      g.fillStyle = "#fff"; g.textAlign = "center"; g.textBaseline = "middle";
      lines.forEach((l, k) => g.fillText(l, w / 2, h / 2 + (k - (lines.length - 1) / 2) * size * 1.05 + 3));
    });
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, fog: false, depthTest: false }));
    sp.renderOrder = 20; sp.scale.set(2.8, 0.875, 1);
    return sp;
  }
  const shadowTex = canvasTex(128, 128, (g, w) => {
    const gr = g.createRadialGradient(w / 2, w / 2, 4, w / 2, w / 2, w / 2);
    gr.addColorStop(0, "rgba(20,20,40,0.55)"); gr.addColorStop(0.6, "rgba(20,20,40,0.28)"); gr.addColorStop(1, "rgba(20,20,40,0)");
    g.fillStyle = gr; g.fillRect(0, 0, w, w);
  });
  function blob(r) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(r * 2, r * 2), new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false, fog: false }));
    m.rotation.x = -Math.PI / 2; m.position.y = 0.2; m.renderOrder = 1; return m;
  }

  // ------------------------------------------------------------------ cenas, tempo e caminho
  const SC = SPEC.cenas;
  const DUR = SPEC.duracao;
  const idx = (tp) => SC.findIndex((c) => c.tipo === tp);
  const iMis = idx("missao"), iCh = idx("chegada"), iPun = idx("punchline");
  const tWalk0 = (iMis >= 0 ? SC[iMis].t0 : (SC[0] ? SC[0].t1 : 0)) + 0.2;
  const tWalk1 = iCh >= 0 ? SC[iCh].t0 + 0.74 * SC[iCh].dur : (iPun >= 0 ? SC[iPun].t0 - 0.2 : DUR - 1);
  const tPun = iPun >= 0 ? SC[iPun].t0 : DUR - 3;
  // pausas de reacao (o personagem para e reage a algo que acabou de aparecer)
  const REACT_LEN = 1.25;
  const reacts = [];
  for (const c of SC) {
    if (c.tipo === "degrau" && c.reacao && c.reacao !== "nenhuma") {
      const a = clamp(c.t_reacao || c.t0 + 0.5, c.t0 + 0.2, c.t1 - 0.5);
      reacts.push({ a, b: Math.min(a + REACT_LEN, c.t1 - 0.1), tipo: c.reacao, scene: c });
    }
    if (c.tipo === "punchline" && c.reacao && c.reacao !== "nenhuma") {
      reacts.push({ a: c.t_virada || c.t0 + 0.6, b: c.t1 + 5, tipo: c.reacao, scene: c });
    }
  }
  const pauses = reacts.filter((r) => r.scene.tipo === "degrau").map((r) => [r.a, r.b]);

  // portao de velocidade (0..1) em funcao do tempo, com rampas de 0,28 s nas arrancadas e paradas
  function gate(t) {
    if (t < tWalk0 || t > tWalk1) return 0;
    let g = smooth((t - tWalk0) / 0.28) * smooth((tWalk1 - t) / 0.4);
    for (const [a, b] of pauses) g *= 1 - smooth((t - a) / 0.22) * (1 - smooth((t - (b - 0.1)) / 0.3));
    return g;
  }
  const STEP = 1 / 60, NT = Math.ceil((DUR + 2) / STEP);
  const cum = new Float64Array(NT + 1);
  for (let i = 1; i <= NT; i++) cum[i] = cum[i - 1] + gate((i - 0.5) * STEP) * STEP;
  const CUM_TOTAL = cum[NT] || 1;

  // caminho: cruzamentos da grade; a rota e uma escada de quarteiroes
  const B = 16, RW = 5.2, NG = 4;
  const GP = [[-3, -3], [-1, -3], [-1, -1], [1, -1], [1, 1], [3, 1], [3, 3], [-1, 3], [-1, 1], [-3, 1], [-3, -1]].map(([a, b]) => [a * B, b * B]);
  const SEG = []; let totalLen = 0;
  for (let i = 1; i < GP.length; i++) {
    const [ax, az] = GP[i - 1], [bx, bz] = GP[i], len = Math.hypot(bx - ax, bz - az);
    SEG.push({ ax, az, bx, bz, s0: totalLen, len, fx: (bx - ax) / len, fz: (bz - az) / len }); totalLen += len;
  }
  function pointAt(s) {
    let sg = SEG[0];
    if (s >= totalLen) sg = SEG[SEG.length - 1];
    else if (s > 0) sg = SEG.find((g) => s <= g.s0 + g.len) || SEG[SEG.length - 1];
    const k = s - sg.s0; // extrapola em linha reta antes do inicio / depois do fim
    return { x: sg.ax + sg.fx * k, z: sg.az + sg.fz * k };
  }
  function headingAt(s, span = 1.0) {
    const a = pointAt(s - span), b = pointAt(s + span);
    return Math.atan2(b.x - a.x, b.z - a.z);
  }
  const fwdOf = (h) => ({ x: Math.sin(h), z: Math.cos(h) });
  const rightOf = (h) => ({ x: -Math.cos(h), z: Math.sin(h) });   // direita de quem olha para a frente (eixo +y para cima)
  // destino no meio de um quarteirao (nunca no cruzamento); velocidade resultante ~1,9 u/s
  const Tw = Math.max(4, tWalk1 - tWalk0 - pauses.reduce((a, [x, y]) => a + (y - x) * 0.85, 0));
  let kBlk = Math.max(0, Math.round((1.9 * Tw - B / 2) / B));
  let L_USED = kBlk * B + B / 2;
  L_USED = Math.min(L_USED, totalLen - B * 0.75);
  const D = (t) => { // distancia percorrida em t
    const x = clamp(t / STEP, 0, NT); const i = Math.min(NT - 1, Math.floor(x));
    return L_USED * (cum[i] + (cum[i + 1] - cum[i]) * (x - i)) / CUM_TOTAL;
  };
  const speedAt = (t) => (D(t + 0.03) - D(t - 0.03)) / 0.06;
  const VMAX = Math.max(0.5, L_USED / Math.max(1, Tw));
  const tOfDist = (s) => { // inverso de D (busca binaria): para passos e marcos
    let lo = 0, hi = DUR + 1.9;
    for (let k = 0; k < 28; k++) { const m = (lo + hi) / 2; if (D(m) < s) lo = m; else hi = m; }
    return hi;
  };
  const STRIDE = 1.5;
  TOWN.stepTimes = () => {
    const out = []; const n = Math.floor(L_USED / (STRIDE / 2));
    for (let k = 1; k <= n; k++) { const t = tOfDist(k * STRIDE / 2); if (speedAt(t) > 0.35) out.push(Math.round(t * 1000) / 1000); }
    return out;
  };

  // ------------------------------------------------------------------ pessoas (caminhante, fila, multidao)
  function buildPerson(o) {
    const g = new THREE.Group();
    const mk = (cx, cy, cz, w, h, d, col) => new Batch().box(cx, cy, cz, w, h, d, col, 0, true, 0.035).group();
    const LEG = 0.62, TOR = 0.68, HEAD = 0.5, hipY = LEG, shY = LEG + TOR - 0.06;
    const body = new THREE.Group(); g.add(body);
    body.add(mk(0, LEG + TOR / 2, 0, 0.78, TOR, 0.42, o.shirt));
    const head = new THREE.Group(); head.position.set(0, LEG + TOR + 0.02, 0); body.add(head);
    head.add(mk(0, HEAD / 2, 0, HEAD, HEAD, HEAD, o.skin));
    const fb = new Batch(); // rosto
    fb.box(-0.12, HEAD * 0.58, HEAD / 2 + 0.005, 0.07, 0.09, 0.03, 0x1d1c2b, 0, false);
    fb.box(0.12, HEAD * 0.58, HEAD / 2 + 0.005, 0.07, 0.09, 0.03, 0x1d1c2b, 0, false);
    fb.box(0, HEAD * 0.3, HEAD / 2 + 0.005, 0.2, 0.05, 0.03, 0x7a3b2e, 0, false);
    head.add(fb.group());
    head.add(mk(0, HEAD + 0.06, -0.02, HEAD + 0.06, 0.14, HEAD + 0.04, o.hair));
    const arm = (sx) => {
      const p = new THREE.Group(); p.position.set(sx * 0.5, shY, 0); body.add(p);
      p.add(mk(0, -0.29, 0, 0.2, 0.62, 0.22, o.shirt)); p.add(mk(0, -0.6, 0, 0.19, 0.1, 0.21, o.skin)); return p;
    };
    const leg = (sx) => {
      const p = new THREE.Group(); p.position.set(sx * 0.2, hipY, 0); body.add(p);
      p.add(mk(0, -LEG / 2, 0, 0.34, LEG, 0.34, o.pants)); p.add(mk(0, -LEG + 0.05, 0.04, 0.36, 0.1, 0.42, 0x2a2a35)); return p;
    };
    const parts = { body, head, armL: arm(-1), armR: arm(1), legL: leg(-1), legR: leg(1) };
    if (o.item && o.item !== "nenhum") {
      const it = new THREE.Group(); it.position.set(0.02, -0.66, 0.1); parts.armR.add(it);
      if (o.item === "sacola") { it.add(mk(0, -0.22, 0, 0.42, 0.46, 0.2, 0xe8c58a)); it.add(mk(0, 0.02, 0, 0.18, 0.06, 0.04, 0xa68250, 0, false)); }
      else if (o.item === "carta") it.add(mk(0, -0.05, 0, 0.34, 0.24, 0.04, 0xffffff));
      else it.add(mk(0, -0.2, 0, 0.4, 0.34, 0.34, 0xb98a56)); // caixa
      parts.item = it;
    }
    g.userData.parts = parts;
    return g;
  }
  function posePerson(g, ph, amp, react, k, aux) {
    const p = g.userData.parts; const A = 0.72 * amp;
    const sw = Math.sin(ph) * A;
    p.legL.rotation.x = sw; p.legR.rotation.x = -sw;
    p.armL.rotation.x = -sw * 0.9; p.armR.rotation.x = sw * 0.9;
    p.armL.rotation.z = 0.04; p.armR.rotation.z = -0.04;
    p.body.position.y = -0.62 * (1 - Math.cos(sw)) * 1.0;
    p.head.rotation.set(0, 0, 0);
    if (react && k > 0.001) {
      const kk = k;
      if (react === "duvida") { p.head.rotation.z = lerp(0, 0.28, kk); p.armR.rotation.x = lerp(p.armR.rotation.x, -2.1, kk); p.armR.rotation.z = lerp(-0.04, 0.3, kk); }
      else if (react === "susto") { p.armL.rotation.x = lerp(p.armL.rotation.x, -2.7, kk); p.armR.rotation.x = lerp(p.armR.rotation.x, -2.7, kk); p.body.position.y += 0.16 * Math.sin(kk * Math.PI) * (1 - 0) + 0.0; p.head.rotation.x = lerp(0, -0.2, kk); }
      else if (react === "encolher") { p.armL.rotation.x = lerp(p.armL.rotation.x, -0.9, kk); p.armR.rotation.x = lerp(p.armR.rotation.x, -0.9, kk); p.armL.rotation.z = lerp(0.04, 0.95, kk); p.armR.rotation.z = lerp(-0.04, -0.95, kk); p.head.rotation.z = lerp(0, -0.12, kk); }
      else if (react === "olhar") { p.head.rotation.y = lerp(0, aux || 0, kk); }
      else if (react === "alegria") { p.armL.rotation.x = lerp(p.armL.rotation.x, -3.0, kk); p.armR.rotation.x = lerp(p.armR.rotation.x, -3.0, kk); p.body.position.y += 0.14 * Math.abs(Math.sin(kk * 9)); }
    }
  }
  const mkPerson = (r, extra = {}) => buildPerson(Object.assign({
    shirt: PAL.shirts[Math.floor(r() * PAL.shirts.length)], pants: PAL.pants[Math.floor(r() * PAL.pants.length)],
    skin: PAL.skin[Math.floor(r() * PAL.skin.length)], hair: [0x3a2a1f, 0x1f1f25, 0x6b4a2f, 0xc9a24a][Math.floor(r() * 4)],
  }, extra));

  // ------------------------------------------------------------------ cidade estatica
  const rt = rng(SPEC.cidade && SPEC.cidade.seed ? SPEC.cidade.seed : 7);
  const town = new Batch();
  const plots = []; // retangulos de predios (minimapa)
  const sEnd = L_USED, pEnd = pointAt(sEnd), hEnd = headingAt(sEnd, 1.0), rEnd = rightOf(hEnd);
  const DEST_LAT = RW / 2 + 2.9;
  const dest = { x: pEnd.x + rEnd.x * DEST_LAT, z: pEnd.z + rEnd.z * DEST_LAT, h: Math.atan2(-rEnd.x, -rEnd.z), w: 5.6, d: 4.4 };
  const overlapsDest = (x, z, r) => Math.abs(x - dest.x) < dest.w / 2 + r + 0.8 && Math.abs(z - dest.z) < dest.w / 2 + r + 0.8;
  // chao e ruas
  town.box(0, -0.6, 0, 900, 1.2, 900, PAL.grass, 0, false);
  const span = NG * B + RW / 2;
  for (let i = -NG; i <= NG; i++) {
    town.box(i * B, 0.0, 0, RW, 0.06, span * 2, PAL.asphalt, 0, false);
    town.box(0, 0.0, i * B, span * 2, 0.06, RW, PAL.asphalt, 0, false);
  }
  for (let i = -NG; i <= NG; i++) { // faixa central tracejada
    for (let u = -span + 2; u < span - 2; u += 3.4) {
      const m = ((u % B) + B) % B; if (m < RW / 2 + 0.6 || m > B - RW / 2 - 0.6) continue;
      town.box(i * B, 0.055, u + 0.8, 0.16, 0.025, 1.7, PAL.line, 0, false);
      town.box(u + 0.8, 0.055, i * B, 1.7, 0.025, 0.16, PAL.line, 0, false);
    }
  }
  const BW = B - RW;
  const treeAt = (x, z, r) => {
    const tr = 0.9 + r() * 0.5; town.box(x, 0.16 + tr / 2, z, 0.34, tr, 0.34, PAL.trunk, 0, true, 0.04);
    const c1 = PAL.crown[Math.floor(r() * 3)];
    town.box(x, 0.16 + tr + 0.55, z, 1.7, 1.1, 1.7, c1, r() * 1.5, true, 0.05);
    town.box(x, 0.16 + tr + 1.35, z, 1.1, 0.9, 1.1, c1, r() * 1.5, true, 0.05);
  };
  for (let bi = -NG; bi < NG; bi++) for (let bj = -NG; bj < NG; bj++) {
    const bx = (bi + 0.5) * B, bz = (bj + 0.5) * B;
    town.box(bx, 0.08, bz, BW, 0.16, BW, PAL.pave, 0, true, 0.045);
    const yard = BW - 2.8;
    town.box(bx, 0.165, bz, yard, 0.02, yard, PAL.grassDark, 0, false);
    const park = rt() < 0.16;
    const sub = yard / 2;
    for (const [ox, oz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
      const px = bx + ox * sub / 2, pz = bz + oz * sub / 2;
      if (overlapsDest(px, pz, 1.8)) continue;
      const roll = rt();
      if (park) { if (roll < 0.7) treeAt(px + (rt() - 0.5), pz + (rt() - 0.5), rt); else if (roll < 0.85) { town.box(px, 0.4, pz, 1.6, 0.14, 0.5, 0x8b5e3c, ox ? 0 : 0, true, 0.03); town.box(px, 0.2, pz, 1.4, 0.2, 0.4, PAL.metal, 0, false); } continue; }
      if (roll < 0.12) { treeAt(px, pz, rt); continue; }
      const w = 2.6 + rt() * 0.8, d = 2.6 + rt() * 0.8;
      const h = [3.0, 4.2, 4.2, 5.4, 7.0, 9.4][Math.floor(rt() * 6)];
      const wall = PAL.walls[Math.floor(rt() * PAL.walls.length)], roof = PAL.roofs[Math.floor(rt() * PAL.roofs.length)];
      town.box(px, 0.16 + h / 2, pz, w, h, d, wall);
      town.box(px, 0.16 + h + 0.15, pz, w + 0.34, 0.3, d + 0.34, roof);
      if (rt() < 0.35) town.box(px + (rt() - 0.5) * 0.8, 0.16 + h + 0.7, pz + (rt() - 0.5) * 0.8, 0.5, 0.8, 0.5, PAL.metal, 0, true, 0.03);
      plots.push({ x: px, z: pz, w, d });
      // janelas e porta nas duas faces voltadas para as ruas
      const nx = ox > 0 ? 1 : -1, nz = oz > 0 ? 1 : -1;
      const rows = Math.max(1, Math.floor((h - 1.0) / 1.35));
      for (let r = 0; r < rows; r++) for (const c of [-0.7, 0.7]) {
        const wy = 0.16 + 1.5 + r * 1.35;
        if (wy > 0.16 + h - 0.5) continue;
        town.box(px + nx * (w / 2 + 0.02), wy, pz + c * (d / 2) * 0.62, 0.06, 0.62, 0.5, PAL.glass, 0, false);
        if (!(r === 0 && c < 0)) town.box(px + c * (w / 2) * 0.62, wy, pz + nz * (d / 2 + 0.02), 0.5, 0.62, 0.06, PAL.glass, 0, false);
      }
      town.box(px - (w / 2) * 0.55, 0.16 + 0.8, pz + nz * (d / 2 + 0.03), 0.7, 1.5, 0.08, PAL.door, 0, false);
    }
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) { // postes de luz nos cantos
      if ((bi + bj + (sx > 0 ? 1 : 0)) % 2) continue;
      const lx = bx + sx * (BW / 2 - 0.45), lz = bz + sz * (BW / 2 - 0.45);
      town.box(lx, 0.16 + 1.6, lz, 0.14, 3.2, 0.14, PAL.metal, 0, true, 0.03);
      town.box(lx, 0.16 + 3.3, lz, 0.5, 0.3, 0.5, PAL.lamp, 0, true, 0.03);
    }
  }
  scene.add(town.group());

  // destino (aparece como predio comum; a bandeirinha entra na cena "missao")
  const DEST_STYLES = {
    padaria: { wall: 0xf3d9a0, awn: 0xe07a3d, prop: "chamine" }, mercado: { wall: 0xcfe3b5, awn: 0x44b36b, prop: "caixa" },
    farmacia: { wall: 0xf9f1de, awn: 0x14b8a6, prop: "cruz" }, banco: { wall: 0xdcd8cc, awn: 0x4a5d8a, prop: "colunas" },
    escola: { wall: 0xd9876b, awn: 0xe0b43d, prop: "bandeira" }, correio: { wall: 0xbfe0ea, awn: 0x3d7be0, prop: "caixa" },
    cafe: { wall: 0xe3d0ef, awn: 0x8a5a3c, prop: "xicara" }, biblioteca: { wall: 0xe3d0ef, awn: 0x8e5bff, prop: "colunas" },
    loja: { wall: 0xf2c9c0, awn: 0xe05a8a, prop: "caixa" },
  };
  const dst = DEST_STYLES[SPEC.destino && SPEC.destino.tipo] || DEST_STYLES.loja;
  const destGroup = new THREE.Group();
  {
    const b = new Batch(), w = dest.w, d = dest.d, h = 3.9;
    b.box(0, 0.16 + h / 2, 0, w, h, d, dst.wall);
    b.box(0, 0.16 + h + 0.18, 0, w + 0.4, 0.36, d + 0.4, 0x8a6f5b);
    b.box(0, 0.16 + 0.95, d / 2 + 0.03, 1.1, 1.75, 0.1, PAL.door, 0, false);
    b.box(-1.7, 0.16 + 1.5, d / 2 + 0.03, 1.2, 1.1, 0.08, PAL.glass, 0, false);
    b.box(1.7, 0.16 + 1.5, d / 2 + 0.03, 1.2, 1.1, 0.08, PAL.glass, 0, false);
    for (let k = 0; k < 7; k++) b.box(-w / 2 + 0.4 + k * (w - 0.8) / 6, 0.16 + 2.5, d / 2 + 0.55, (w - 0.8) / 6 + 0.02, 0.14, 1.15, k % 2 ? 0xffffff : dst.awn, 0, true, 0.03);
    if (dst.prop === "chamine") b.box(1.6, 0.16 + h + 1.0, -0.8, 0.7, 1.4, 0.7, 0xa05a4a);
    if (dst.prop === "cruz") { b.box(0, 0.16 + h + 0.95, 0, 0.5, 1.3, 0.25, 0x14b8a6); b.box(0, 0.16 + h + 0.95, 0, 1.3, 0.5, 0.25, 0x14b8a6); }
    if (dst.prop === "colunas") for (const sx of [-2.0, -0.7, 0.7, 2.0]) b.box(sx, 0.16 + 1.7, d / 2 + 0.9, 0.3, 3.1, 0.3, 0xf4f1e6, 0, true, 0.03);
    if (dst.prop === "bandeira") { b.box(-2.2, 0.16 + h + 1.2, 0, 0.1, 2.4, 0.1, PAL.metal, 0, false); b.box(-1.8, 0.16 + h + 2.0, 0, 0.8, 0.5, 0.05, 0xe05a4f, 0, false); }
    if (dst.prop === "xicara") { b.box(0, 0.16 + h + 0.9, 0, 0.8, 0.6, 0.8, 0xffffff); b.box(0.5, 0.16 + h + 0.9, 0, 0.25, 0.3, 0.1, 0xffffff, 0, false); }
    if (dst.prop === "caixa") b.box(-1.6, 0.16 + h + 0.55, 0, 1.2, 0.7, 0.9, 0xb98a56);
    destGroup.add(b.group());
    const nome = (SPEC.destino && SPEC.destino.nome) || "DESTINO";
    const sign = textPlane(bannerTexture(nome, "#1d1c2b", "#ffffff", 1024, 256), 4.6, 1.05);
    sign.position.set(0, 0.16 + 3.05, d / 2 + 0.07); destGroup.add(sign);
    const plat = new Batch(); plat.box(0, 0.08, 0, w + 1.2, 0.16, d + 1.6, PAL.pave, 0, true, 0.04); destGroup.add(plat.group());
    const flag = new THREE.Group(); flag.position.set(0, 0.16 + h + 0.4, 0); destGroup.add(flag);
    const fb = new Batch(); fb.box(0, 1.2, 0, 0.12, 2.4, 0.12, PAL.metal, 0, true, 0.03); fb.box(0.5, 2.1, 0, 1.0, 0.6, 0.06, 0xffd84a, 0, true, 0.03);
    flag.add(fb.group()); destGroup.userData.flag = flag;
  }
  destGroup.position.set(dest.x, 0, dest.z); destGroup.rotation.y = dest.h;
  scene.add(destGroup);
  const tFlag = (iMis >= 0 ? SC[iMis].t0 + 0.35 : 0.5);

  // ------------------------------------------------------------------ objetos (consequencias da regra)
  const OBJ = []; // {g, t, kind, x, z, pop, base}
  const rObj = rng(991);
  function oPlaca(o) {
    const g = new THREE.Group(), b = new Batch();
    b.box(0, 1.6, 0, 0.16, 3.2, 0.16, PAL.metal, 0, true, 0.04);
    b.box(0, 3.55, 0, 2.5, 3.1, 0.16, ACC, 0, true, 0.05);
    b.box(0, 3.55, 0.05, 2.2, 2.8, 0.14, 0xffffff, 0, false);
    g.add(b.group());
    const t = textPlane(signTexture(o.icone || "proibido", o.rotulo, "#ffffff", "#1d1c2b", accCss), 2.2, 2.75); t.position.set(0, 3.55, 0.13); g.add(t);
    return g;
  }
  function oLoja(o) {
    const g = new THREE.Group(), b = new Batch();
    const wall = PAL.walls[Math.floor(rObj() * PAL.walls.length)];
    b.box(0, 1.5, 0, 3.8, 3.0, 3.0, wall);
    b.box(0, 3.15, 0, 4.1, 0.3, 3.3, ACC);
    b.box(0, 1.0, 1.52, 1.0, 1.8, 0.1, PAL.door, 0, false);
    b.box(-1.3, 1.5, 1.52, 0.9, 1.0, 0.08, PAL.glass, 0, false);
    b.box(1.3, 1.5, 1.52, 0.9, 1.0, 0.08, PAL.glass, 0, false);
    for (let k = 0; k < 6; k++) b.box(-1.9 + 0.38 + k * 0.76, 2.3, 2.05, 0.76, 0.14, 1.1, k % 2 ? 0xffffff : ACC, 0, true, 0.03);
    g.add(b.group());
    const t = textPlane(bannerTexture(o.rotulo || "LOJA", accCss, "#ffffff"), 3.5, 0.88); t.position.set(0, 2.78, 1.57); g.add(t);
    return g;
  }
  function oBarreira(o) {
    const g = new THREE.Group(), b = new Batch();
    for (const sx of [-1.35, 1.35]) {
      for (let k = 0; k < 6; k++) b.box(sx - 1.0 + 0.2 + k * 0.4, 0.85, 0, 0.4, 0.5, 0.14, k % 2 ? 0xffffff : ACC, 0, true, 0.03);
      for (const lx of [-0.9, 0.9]) b.box(sx + lx, 0.4, 0, 0.14, 0.8, 0.14, PAL.metal, 0, true, 0.03);
    }
    g.add(b.group());
    if (o.rotulo) { const l = labelSprite(o.rotulo, accCss); l.position.set(0, 2.1, 0); g.add(l); }
    return g;
  }
  function oFila(o) {
    const g = new THREE.Group(), r = rng(31);
    for (let k = 0; k < 5; k++) { const p = mkPerson(r); p.position.set((k - 2) * 0.95, 0, 0); p.rotation.y = 0.15 * (k % 2 ? 1 : -1); posePerson(p, 0, 0, null, 0); g.add(p); }
    const b = new Batch(); b.box(0, 0.05, 0, 5.0, 0.1, 1.3, ACC, 0, false); g.add(b.group());
    if (o.rotulo) { const l = labelSprite(o.rotulo, accCss); l.position.set(0, 3.1, 0); g.add(l); }
    return g;
  }
  function oArco(o) {
    const g = new THREE.Group(), b = new Batch(), half = RW / 2 + 0.5;
    for (const sx of [-1, 1]) b.box(sx * half, 2.6, 0, 0.45, 5.2, 0.45, PAL.metal, 0, true, 0.04);
    b.box(0, 5.5, 0, half * 2 + 0.9, 1.3, 0.5, ACC, 0, true, 0.05);
    g.add(b.group());
    const t = textPlane(bannerTexture(o.rotulo || "NOVA REGRA", "#ffffff", "#1d1c2b", 1024, 256), half * 2 - 0.2, 1.05); t.position.set(0, 5.5, 0.28); g.add(t);
    return g;
  }
  function oEstatua(o) {
    const g = new THREE.Group(), b = new Batch();
    b.box(0, 0.6, 0, 1.9, 1.2, 1.9, PAL.paveEdge);
    b.box(0, 1.35, 0, 2.2, 0.3, 2.2, 0xb3ae9f);
    g.add(b.group());
    const p = mkPerson(rObj, { shirt: 0xe8b830, pants: 0xe8b830, skin: 0xf0c545, hair: 0xe8b830 }); p.scale.setScalar(1.5); p.position.y = 1.5; posePerson(p, 0, 0, "alegria", 1); g.add(p);
    if (o.rotulo) { const l = labelSprite(o.rotulo, accCss); l.position.set(0, 5.2, 0); g.add(l); }
    return g;
  }
  function oCones(o) {
    const g = new THREE.Group(), b = new Batch();
    for (let k = 0; k < 6; k++) {
      const x = (k - 2.5) * 0.85, z = (k % 2) * 0.5;
      b.box(x, 0.06, z, 0.62, 0.12, 0.62, 0x2a2a35, 0, true, 0.03);
      b.box(x, 0.44, z, 0.42, 0.62, 0.42, 0xff7a1a, 0, true, 0.03);
      b.box(x, 0.46, z, 0.46, 0.12, 0.46, 0xffffff, 0, false);
      b.box(x, 0.8, z, 0.24, 0.2, 0.24, 0xff7a1a, 0, true, 0.03);
    }
    g.add(b.group());
    if (o.rotulo) { const l = labelSprite(o.rotulo, accCss); l.position.set(0, 2.0, 0); g.add(l); }
    return g;
  }
  function oOutdoor(o) {
    const g = new THREE.Group(), b = new Batch();
    for (const sx of [-1.7, 1.7]) b.box(sx, 1.6, 0, 0.24, 3.2, 0.24, PAL.metal, 0, true, 0.04);
    b.box(0, 4.0, 0, 5.0, 2.6, 0.3, ACC, 0, true, 0.05);
    b.box(0, 4.0, 0.06, 4.6, 2.2, 0.3, 0xffffff, 0, false);
    g.add(b.group());
    const t = textPlane(signTexture(o.icone || "estrela", o.rotulo, "#ffffff", "#1d1c2b", accCss), 2.2, 2.75 * 0.8); t.position.set(0, 4.0, 0.22); t.scale.set(1.0, 0.8, 1); g.add(t);
    return g;
  }
  function oFonte(o) {
    const g = new THREE.Group(), b = new Batch();
    b.box(0, 0.3, 0, 3.0, 0.6, 3.0, PAL.paveEdge);
    b.box(0, 0.62, 0, 2.5, 0.1, 2.5, 0x5ab8f0, 0, false);
    b.box(0, 1.3, 0, 0.5, 1.4, 0.5, PAL.paveEdge, 0, true, 0.04);
    b.box(0, 2.1, 0, 1.4, 0.2, 1.4, PAL.paveEdge, 0, true, 0.04);
    b.box(0, 2.6, 0, 0.18, 0.9, 0.18, 0x8fd3ff, 0, false);
    g.add(b.group());
    if (o.rotulo) { const l = labelSprite(o.rotulo, accCss); l.position.set(0, 3.9, 0); g.add(l); }
    return g;
  }
  function oMultidao(o) {
    const g = new THREE.Group(), r = rng(77);
    for (let k = 0; k < 9; k++) { const p = mkPerson(r); p.position.set(((k % 3) - 1) * 1.05 + (r() - 0.5) * 0.35, 0, Math.floor(k / 3) * 0.95 - 0.9 + (r() - 0.5) * 0.3); p.rotation.y = (r() - 0.5) * 0.7; posePerson(p, 0, 0, k % 4 === 0 ? "alegria" : null, 1); g.add(p); }
    if (o.rotulo) { const l = labelSprite(o.rotulo, accCss); l.position.set(0, 3.2, 0); g.add(l); }
    return g;
  }
  function oSemaforo(o) {
    const g = new THREE.Group(), b = new Batch();
    b.box(0, 1.9, 0, 0.2, 3.8, 0.2, PAL.metal, 0, true, 0.04);
    b.box(0, 4.0, 0, 0.9, 2.1, 0.6, 0x2a2a35);
    b.box(0, 4.6, 0.32, 0.5, 0.5, 0.06, 0xff3b30, 0, false); b.box(0, 4.0, 0.32, 0.5, 0.5, 0.06, 0xffd84a, 0, false); b.box(0, 3.4, 0.32, 0.5, 0.5, 0.06, 0x44d07a, 0, false);
    g.add(b.group());
    if (o.rotulo) { const l = labelSprite(o.rotulo, accCss); l.position.set(0, 5.6, 0); g.add(l); }
    return g;
  }
  const BUILDERS = { placa: oPlaca, loja: oLoja, barreira: oBarreira, fila: oFila, arco: oArco, estatua: oEstatua, cones: oCones, outdoor: oOutdoor, fonte: oFonte, multidao: oMultidao, semaforo: oSemaforo };
  const DROPS = new Set(["placa", "arco", "outdoor", "semaforo"]);
  const SPANS = new Set(["arco"]);          // ocupam a rua inteira
  const LATERAL = { placa: 3.2, loja: 4.4, barreira: 2.8, fila: 3.0, estatua: 3.9, cones: 3.0, outdoor: 4.4, fonte: 4.1, multidao: 3.2, semaforo: 3.7 };

  // lista plana de objetos com o instante em que cada um aparece
  const ruleSign = { tipo: "placa", icone: "proibido", rotulo: (SPEC.regra && SPEC.regra.curto) || "PROIBIDO", t: (iMis >= 0 ? SC[0].t0 : 0) + 0.2, cena: SC[0] };
  const objList = [ruleSign];
  for (const c of SC) for (const o of (c.objetos || [])) objList.push(Object.assign({}, o, { cena: c }));
  let sideFlip = 1, lastS = -99;
  const SP_MIN = 4.0, nObj = objList.length;
  objList.forEach((o, n) => {
    const build = BUILDERS[o.tipo] || oPlaca;
    const kind = BUILDERS[o.tipo] ? o.tipo : "placa";
    const g = build(o);
    const sp = SPANS.has(kind);
    let s = n === 0 ? 9.0 : D(o.t) + 11.5;
    if (n > 0 && s < lastS + SP_MIN) s = lastS + SP_MIN;
    s = Math.min(s, L_USED - 6.5 - SP_MIN * (nObj - 1 - n)); // deixa lugar para os proximos
    lastS = s;
    const pt = pointAt(s), hd = headingAt(s, 1.0), f = fwdOf(hd), rt_ = rightOf(hd);
    let side = o.lado === "esq" ? -1 : (o.lado === "dir" ? 1 : sideFlip); if (!o.lado || o.lado === "auto") sideFlip *= -1;
    const lat = sp ? 0 : (LATERAL[kind] || 3.4) * side;
    const x = pt.x + rt_.x * lat, z = pt.z + rt_.z * lat;
    const faceX = -f.x * (sp ? 1 : 0.7) - rt_.x * side * (sp ? 0 : 0.3), faceZ = -f.z * (sp ? 1 : 0.7) - rt_.z * side * (sp ? 0 : 0.3);
    const grp = new THREE.Group(); grp.add(g);
    grp.position.set(x, 0.16, z); grp.rotation.y = Math.atan2(faceX, faceZ);
    if (kind === "cones" || kind === "barreira") grp.rotation.y = hd + Math.PI / 2 * 0; // alinhados com a rua
    const bl = blob(kind === "loja" || kind === "fonte" ? 2.6 : 1.8); grp.add(bl);
    grp.visible = false; scene.add(grp);
    OBJ.push({ g: grp, t: o.t, kind, x, z, drop: DROPS.has(kind), rotulo: o.rotulo || "", icone: o.icone || "", cena: o.cena, isRule: n === 0 });
  });
  TOWN.info.objetos = OBJ.map((o) => ({ kind: o.kind, t: o.t, x: o.x, z: o.z }));
  // nuvenzinhas de poeira
  const puffGrp = [];
  for (const o of OBJ) {
    const g = new THREE.Group(), b = new Batch(), r = rng(Math.floor(o.t * 1000) + 5);
    const dirs = [];
    for (let k = 0; k < 7; k++) { const a = r() * 6.28, d = 0.8 + r() * 1.4; dirs.push([Math.cos(a) * d, Math.sin(a) * d]); b.box(0, 0, 0, 0.55, 0.55, 0.55, 0xffffff, r() * 3, false); }
    const mesh = b.group(); const mats = mesh.children.map((m) => m);
    const cloud = [];
    for (let k = 0; k < 7; k++) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.5, 0.5), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, fog: false }));
      m.userData.d = dirs[k]; m.userData.rot = r() * 3; g.add(m); cloud.push(m);
    }
    g.position.set(o.x, 0.5, o.z); g.visible = false; scene.add(g);
    puffGrp.push({ g, cloud, o });
  }

  // ------------------------------------------------------------------ caminhante
  const walkerOpts = SPEC.caminhante || {};
  const walker = buildPerson({ shirt: ACC === 0x3d7be0 ? 0xe0b43d : 0x3d7be0, pants: 0x2f3a5a, skin: PAL.skin[0], hair: 0x3a2a1f, item: walkerOpts.item || "sacola" });
  const wSh = blob(0.9); walker.add(wSh);
  scene.add(walker);
  const mark = (txt, col) => {
    const tex = canvasTex(128, 128, (g, w) => {
      g.fillStyle = "#fff"; g.beginPath(); g.arc(64, 64, 58, 0, 6.3); g.fill(); g.strokeStyle = "#1d1c2b"; g.lineWidth = 8; g.stroke();
      g.fillStyle = col; g.font = `900 92px ${FONT}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(txt, 64, 70);
    });
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, fog: false, depthTest: false }));
    sp.renderOrder = 25; sp.visible = false; scene.add(sp); return sp;
  };
  const markQ = mark("?", "#3d7be0"), markE = mark("!", "#e0453d");

  // ------------------------------------------------------------------ camera
  function followPose(t, bias) {
    const s = D(t), p0 = pointAt(s - (P ? 6.6 : 5.0)), hd = headingAt(s, 1.2), rt_ = rightOf(hd);
    const drift = Math.sin(t * 0.6) * 0.3;
    const pos = { x: p0.x + rt_.x * drift, y: (P ? 3.5 : 2.7) + Math.sin(t * 0.43) * 0.08, z: p0.z + rt_.z * drift };
    const la = pointAt(s + 3.4);
    const tgt = { x: la.x, y: 0.9, z: la.z };
    if (bias) { // olha para o objeto que acabou de aparecer
      tgt.x = lerp(tgt.x, bias.o.x, bias.w); tgt.z = lerp(tgt.z, bias.o.z, bias.w); tgt.y = lerp(tgt.y, bias.o.kind === "arco" ? 3.2 : 1.9, bias.w);
    }
    return { pos, tgt, fov: P ? 58 : 44 };
  }
  function topPose(t) {
    const s = D(t), p = pointAt(s + 4), hd = headingAt(s + 4, 1.0), f = fwdOf(hd);
    return { pos: { x: p.x - f.x * 7.5, y: 25, z: p.z - f.z * 7.5 }, tgt: { x: p.x + f.x * 3.5, y: 0, z: p.z + f.z * 3.5 }, fov: P ? 58 : 46 };
  }
  function closePose(t) {
    const s = D(t), p = pointAt(s), hd = headingAt(s, 1.0), f = fwdOf(hd), r = rightOf(hd);
    const wob = Math.sin(t * 1.3) * 0.12;
    return { pos: { x: p.x + f.x * 3.9 + r.x * (0.4 + wob), y: 1.75, z: p.z + f.z * 3.9 + r.z * (0.4 + wob) }, tgt: { x: p.x, y: 1.25, z: p.z }, fov: P ? 44 : 36 };
  }
  function orbitPose(c, t) { // premissa: atras do personagem, enquadrando ele e a placa da regra, e entrega ao follow
    const k = smooth((t - c.t0) / Math.max(0.5, c.dur)), hd = headingAt(0, 1.0), f = fwdOf(hd), r = rightOf(hd);
    const sg = pointAt(8.2), w = pointAt(0), fp = followPose(tWalk0, null);
    const A = { x: w.x - f.x * (P ? 7.2 : 5.5) - r.x * 1.4, y: P ? 3.0 : 2.5, z: w.z - f.z * (P ? 7.2 : 5.5) - r.z * 1.4 };
    const tgtA = { x: lerp(w.x, sg.x, 0.62) + r.x * 1.4, y: 1.9, z: lerp(w.z, sg.z, 0.62) + r.z * 1.4 };
    return { pos: { x: lerp(A.x, fp.pos.x, k * 0.9), y: lerp(A.y, fp.pos.y, k * 0.9), z: lerp(A.z, fp.pos.z, k * 0.9) },
             tgt: { x: lerp(tgtA.x, fp.tgt.x, k * 0.85), y: lerp(tgtA.y, fp.tgt.y, k * 0.85), z: lerp(tgtA.z, fp.tgt.z, k * 0.85) }, fov: P ? 58 : 44 };
  }
  const mixPose = (a, b, k) => ({
    pos: { x: lerp(a.pos.x, b.pos.x, k), y: lerp(a.pos.y, b.pos.y, k), z: lerp(a.pos.z, b.pos.z, k) },
    tgt: { x: lerp(a.tgt.x, b.tgt.x, k), y: lerp(a.tgt.y, b.tgt.y, k), z: lerp(a.tgt.z, b.tgt.z, k) }, fov: lerp(a.fov, b.fov, k),
  });
  // tomadas: uma por cena (a punchline se divide em seguir -> close)
  const SHOTS = [];
  const firstN4 = SC.findIndex((c) => c.tipo === "degrau" && (c.nivel || 0) >= 4);
  SC.forEach((c, i) => {
    const alto = c.tipo === "degrau" && (c.camera === "alto" || (c.camera !== "seguir" && c.camera !== "auto_off" && i === firstN4 && c.camera !== "seguir"));
    if (c.tipo === "premissa") SHOTS.push({ t0: c.t0, t1: c.t1, mode: "orbit", c });
    else if (c.tipo === "punchline") {
      const tc = clamp(c.t_virada || c.t0 + 0.55 * c.dur, c.t0 + 0.4, c.t1 - 0.5);
      SHOTS.push({ t0: c.t0, t1: tc, mode: "follow", c }); SHOTS.push({ t0: tc, t1: c.t1 + 9, mode: "close", c, snap: true });
    } else SHOTS.push({ t0: c.t0, t1: c.t1, mode: alto ? "crane" : "follow", c });
  });
  SHOTS.forEach((s, i) => { s.prev = SHOTS[i - 1] || null; });
  function poseOf(sh, t) {
    if (sh.mode === "orbit") return orbitPose(sh.c, t);
    if (sh.mode === "close") return closePose(t);
    // follow / crane: o objeto recem-revelado puxa o olhar por ~1,5 s
    let bias = null;
    for (const o of OBJ) { const dt = t - o.t; if (!o.isRule && dt > -0.1 && dt < 1.7) { const w = 0.68 * smooth((dt + 0.1) / 0.3) * (1 - smooth((dt - 1.1) / 0.7)); if (!bias || w > bias.w) bias = { o, w }; } }
    const ct = sh.c && sh.c.tipo;
    if (ct === "chegada" || ct === "punchline") { const w = 0.35 * smooth((t - sh.c.t0) / 0.9); if (w > 0.01) bias = { o: { x: dest.x, z: dest.z, kind: "dest" }, w }; }
    const base = followPose(t, bias);
    if (sh.mode === "crane") {
      const k = smooth((t - sh.t0 - 0.1) / 1.0) * (1 - smooth((t - (sh.t1 - 0.7)) / 0.7));
      return mixPose(base, topPose(t), k);
    }
    return base;
  }
  function cameraAt(t) {
    let sh = SHOTS[0];
    for (const s of SHOTS) if (t >= s.t0) sh = s;
    let pose = poseOf(sh, t);
    if (sh.prev) {
      const bt = sh.snap ? 0.1 : (sh.prev.mode === "crane" ? 0.5 : 0.4);
      const k = smooth((t - sh.t0) / bt);
      if (k < 1) pose = mixPose(poseOf(sh.prev, t), pose, k);
    }
    // impacto: tremor curto quando uma placa cai
    let sk = 0;
    for (const o of OBJ) { const dt = t - o.t - (o.drop ? 0.42 : 0.12); if (dt > 0 && dt < 0.26 && (o.drop || o.kind === "barreira")) sk = Math.max(sk, 0.09 * (1 - dt / 0.26)); }
    if (sk) { pose.pos.x += Math.sin(t * 73) * sk; pose.pos.y += Math.cos(t * 61) * sk; }
    return pose;
  }

  // ------------------------------------------------------------------ HUD (canvas 2D)
  const fs1 = P ? W * 0.05 : H * 0.045;
  const tBadge = SC[0] && SC[0].t_regra != null ? SC[0].t_regra : 0.9;
  const ruleTxt = ((SPEC.regra && SPEC.regra.curto) || "REGRA").toUpperCase();
  const banned = sa(SPEC.regra && SPEC.regra.palavra_proibida);
  const ruas = (SPEC.cidade && SPEC.cidade.ruas && SPEC.cidade.ruas.length ? SPEC.cidade.ruas : ["Rua Principal", "Rua do Meio", "Avenida Nova"]).map((x) => String(x).toUpperCase());
  const corners = []; // distancia dos cantos da rota
  for (let i = 1; i < SEG.length; i++) if (SEG[i].s0 < L_USED + 2) corners.push(SEG[i].s0);
  const cornerTimes = corners.map((s) => tOfDist(s));
  const mapR = P ? W * 0.115 : H * 0.115;
  const mapC = P ? { x: W - mapR - W * 0.045, y: H * 0.058 + 112 + mapR } : { x: W - mapR - H * 0.04, y: H * 0.04 + mapR };
  function rrect(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
  function drawBadge(t) {
    const k = t - tBadge; if (k < 0) return;
    let sc = k < 0.45 ? lerp(1.5, 1, backOut(k / 0.45)) : 1; let a = k < 0.12 ? k / 0.12 : 1;
    let shx = 0, red = 0;
    for (const e of SHAKES) { const d = t - e; if (d > 0 && d < 0.55) { shx += Math.sin(d * 70) * 10 * (1 - d / 0.55); red = Math.max(red, 1 - d / 0.55); } }
    hud.save(); hud.globalAlpha = a;
    const cy = P ? H * 0.058 + 48 : H * 0.07 + 10, cx = W / 2 + shx;
    hud.translate(cx, cy); hud.scale(sc, sc);
    let size = fs1; hud.font = `900 ${size}px ${FONT}`;
    const iconR = size * 0.78; const maxW = W * (P ? 0.9 : 0.5);
    while (hud.measureText(ruleTxt).width + iconR * 2 + size * 1.5 > maxW && size > 18) { size -= 2; hud.font = `900 ${size}px ${FONT}`; }
    const tw = hud.measureText(ruleTxt).width, pw = tw + iconR * 2 + size * 1.5, ph = size * 2.0;
    hud.shadowColor = "rgba(0,0,0,0.4)"; hud.shadowBlur = 18; hud.shadowOffsetY = 6;
    hud.fillStyle = red > 0 ? `rgb(${Math.round(255 * red + 29 * (1 - red))},${Math.round(59 * red + 28 * (1 - red))},${Math.round(48 * red + 43 * (1 - red))})` : "#1d1c2b";
    rrect(hud, -pw / 2, -ph / 2, pw, ph, ph / 2); hud.fill(); hud.shadowColor = "transparent";
    hud.lineWidth = size * 0.1; hud.strokeStyle = accCss; rrect(hud, -pw / 2, -ph / 2, pw, ph, ph / 2); hud.stroke();
    drawIcon(hud, "proibido", -pw / 2 + size * 0.6 + iconR, 0, iconR, "#ffffff");
    hud.fillStyle = "#fff"; hud.textAlign = "left"; hud.textBaseline = "middle"; hud.fillText(ruleTxt, -pw / 2 + size * 0.9 + iconR * 2, size * 0.04);
    hud.restore();
    // aviso "cidade inventada" nos primeiros segundos
    const da = smooth((k - 0.2) / 0.3) * (1 - smooth((k - 2.6) / 0.5));
    if (da > 0.01) {
      hud.save(); hud.globalAlpha = da * 0.95; hud.font = `700 ${fs1 * 0.52}px ${FONT}`; hud.textAlign = "center"; hud.textBaseline = "middle";
      hud.lineWidth = fs1 * 0.16; hud.strokeStyle = "rgba(29,28,43,0.9)"; hud.fillStyle = "#fff";
      const ty = cy + ph * 0.5 * sc + fs1 * 0.75; hud.strokeText(SPEC.aviso || "uma cidade inventada", W / 2, ty); hud.fillText(SPEC.aviso || "uma cidade inventada", W / 2, ty);
      hud.restore();
    }
  }
  function drawTimeLabel(t) {
    for (const c of SC) {
      if (!c.rotulo_tempo) continue;
      const k = t - (c.t_tempo != null ? c.t_tempo : c.t0 + 0.15); if (k < 0 || k > 2.3) continue;
      const a = smooth(k / 0.22) * (1 - smooth((k - 1.8) / 0.5)), sl = (1 - smooth(k / 0.3)) * -40;
      hud.save(); hud.globalAlpha = a; hud.font = `900 ${fs1 * 1.15}px ${FONT}`; hud.textAlign = "center"; hud.textBaseline = "middle";
      const y = (P ? H * 0.058 + 48 + fs1 * 3.2 : H * 0.2) + sl, tx = String(c.rotulo_tempo).toUpperCase(), tw = hud.measureText(tx).width + fs1 * 1.4;
      hud.fillStyle = "rgba(29,28,43,0.88)"; rrect(hud, W / 2 - tw / 2, y - fs1 * 0.85, tw, fs1 * 1.7, fs1 * 0.4); hud.fill();
      hud.fillStyle = "#ffd84a"; hud.fillText(tx, W / 2, y + 2); hud.restore();
    }
  }
  function drawStreet(t) {
    for (let i = 0; i < cornerTimes.length; i++) {
      const k = t - cornerTimes[i]; if (k < -0.6 || k > 2.6) continue;
      const a = smooth((k + 0.6) / 0.35) * (1 - smooth((k - 1.9) / 0.6)), sl = (1 - smooth((k + 0.6) / 0.45)) * -180;
      const tx = ruas[i % ruas.length];
      hud.save(); hud.globalAlpha = a; hud.font = `800 ${fs1 * 0.62}px ${FONT}`; hud.textAlign = "left"; hud.textBaseline = "middle";
      const x0 = W * 0.04 + sl, y = (P ? H * 0.058 + 112 + mapR : H * 0.045 + 40) + (P ? -mapR * 0.1 : 0), w = hud.measureText(tx).width + fs1 * 1.1;
      hud.fillStyle = "#2a8f5c"; rrect(hud, x0, y - fs1 * 0.55, w, fs1 * 1.1, fs1 * 0.22); hud.fill();
      hud.strokeStyle = "#fff"; hud.lineWidth = 4; hud.stroke(); hud.fillStyle = "#fff"; hud.fillText(tx, x0 + fs1 * 0.55, y + 2); hud.restore();
    }
  }
  function drawMap(t) {
    const s = D(t), me = pointAt(s), hd = headingAt(s, 1.0), k = (mapR / 40);
    hud.save(); hud.translate(mapC.x, mapC.y);
    hud.shadowColor = "rgba(0,0,0,0.35)"; hud.shadowBlur = 14; hud.shadowOffsetY = 5;
    hud.beginPath(); hud.arc(0, 0, mapR + 6, 0, 6.3); hud.fillStyle = "#1d1c2b"; hud.fill(); hud.shadowColor = "transparent";
    hud.beginPath(); hud.arc(0, 0, mapR, 0, 6.3); hud.clip();
    hud.fillStyle = "#5aa55a"; hud.fillRect(-mapR, -mapR, mapR * 2, mapR * 2);
    const X = (x) => (x - me.x) * k, Z = (z) => (z - me.z) * k;
    hud.fillStyle = "#4a4f5e";
    for (let i = -NG; i <= NG; i++) { hud.fillRect(X(i * B) - RW * k / 2, Z(-span), RW * k, span * 2 * k); hud.fillRect(X(-span), Z(i * B) - RW * k / 2, span * 2 * k, RW * k); }
    hud.fillStyle = "#e8e3d3"; for (const p of plots) hud.fillRect(X(p.x - p.w / 2), Z(p.z - p.d / 2), p.w * k, p.d * k);
    hud.strokeStyle = "rgba(255,216,74,0.9)"; hud.lineWidth = 3; hud.setLineDash([6, 6]); hud.beginPath();
    for (let q = 0; q <= L_USED; q += 4) { const pp = pointAt(q); hud[q ? "lineTo" : "moveTo"](X(pp.x), Z(pp.z)); }
    hud.stroke(); hud.setLineDash([]);
    for (const o of OBJ) { // pontos de acento quando cada consequencia aparece
      const d = t - o.t; if (d < 0) continue; const pop = backOut(d / 0.35);
      hud.fillStyle = accCss; hud.strokeStyle = "#fff"; hud.lineWidth = 2; hud.beginPath(); hud.arc(X(o.x), Z(o.z), 6 * pop, 0, 6.3); hud.fill(); hud.stroke();
    }
    if (t >= tFlag) { const pop = backOut((t - tFlag) / 0.4); hud.save(); hud.translate(X(dest.x), Z(dest.z)); hud.scale(pop, pop); hud.fillStyle = "#fff"; hud.fillRect(-1.5, -18, 3, 20); hud.fillStyle = "#ffd84a"; hud.fillRect(1.5, -18, 14, 9); hud.restore(); }
    const pulse = 1 + 0.18 * Math.sin(t * 7);
    const fx = Math.sin(hd), fz = Math.cos(hd), ang = Math.atan2(fz, fx);
    hud.save(); hud.rotate(ang); hud.fillStyle = "rgba(255,255,255,0.85)"; hud.beginPath(); hud.moveTo(30, 0); hud.lineTo(8, -10); hud.lineTo(8, 10); hud.closePath(); hud.fill(); hud.restore();
    hud.beginPath(); hud.arc(0, 0, 9 * pulse, 0, 6.3); hud.fillStyle = "#ff3b5c"; hud.fill(); hud.lineWidth = 3; hud.strokeStyle = "#fff"; hud.stroke();
    hud.restore();
    hud.save(); hud.translate(mapC.x, mapC.y); hud.lineWidth = 6; hud.strokeStyle = "#fff"; hud.beginPath(); hud.arc(0, 0, mapR + 3, 0, 6.3); hud.stroke(); hud.restore();
  }
  // legendas: 1-3 palavras por vez, minusculas, com a palavra proibida na cor da regra
  const CHUNKS = [];
  {
    const ws = SPEC.palavras || []; let cur = [];
    const flush = () => { if (cur.length) { CHUNKS.push({ words: cur, t0: cur[0].t0, t1: cur[cur.length - 1].t1 }); cur = []; } };
    for (const w of ws) {
      cur.push(w);
      const chars = cur.reduce((a, x) => a + x.p.length + 1, 0), end = /[.!?;:]$/.test(w.p), comma = /,$/.test(w.p);
      if (cur.length >= 3 || chars > (P ? 17 : 26) || end || (comma && cur.length >= 2)) flush();
    }
    flush();
    CHUNKS.forEach((c, i) => { const nx = CHUNKS[i + 1]; c.t1 = Math.min(Math.max(c.t1 + 0.12, c.t0 + 0.3), nx ? nx.t0 + 0.02 : c.t1 + 0.5); });
  }
  function drawCaption(t) {
    if (!SPEC.legendas) return;
    const c = CHUNKS.find((x) => t >= x.t0 && t < x.t1); if (!c) return;
    const k = (t - c.t0) / 0.18, sc = k < 1 ? lerp(0.8, 1.08, smooth(k)) : lerp(1.08, 1, smooth((k - 1) / 0.6));
    const words = c.words.map((w) => String(w.p).toLowerCase().replace(/^["“”'(]+|[.,;:"“”')]+$/g, ""));
    let size = P ? W * 0.092 : H * 0.075; hud.font = `900 ${size}px ${FONT}`;
    const full = words.join(" "); while (hud.measureText(full).width > W * 0.88 && size > 20) { size -= 3; hud.font = `900 ${size}px ${FONT}`; }
    const y = P ? H - 360 : H * 0.86, gap = hud.measureText(" ").width;
    const widths = words.map((w) => hud.measureText(w).width), tot = widths.reduce((a, b) => a + b, 0) + gap * (words.length - 1);
    hud.save(); hud.translate(W / 2, y); hud.scale(sc, sc); hud.textAlign = "left"; hud.textBaseline = "middle"; hud.lineJoin = "round";
    let x = -tot / 2;
    words.forEach((w, i) => {
      hud.lineWidth = size * 0.26; hud.strokeStyle = "#1d1c2b"; hud.strokeText(w, x, 0);
      hud.fillStyle = (banned && sa(w) === banned) ? accCss : "#ffffff"; hud.fillText(w, x, 0); x += widths[i] + gap;
    });
    hud.restore();
  }
  const SHAKES = [];
  for (const c of SC) { if (c.tipo === "degrau" && c.quebra) SHAKES.push(c.t_quebra != null ? c.t_quebra : c.t0 + 0.8); if (c.tipo === "punchline") SHAKES.push(c.t_virada || c.t0 + 0.6); }
  function drawFinal(t) {
    const c = iPun >= 0 ? SC[iPun] : null; if (!c) return;
    const tv = c.t_virada || c.t0 + 0.6;
    const f = t - tv; // flash branco + congelada no golpe final
    if (f > 0 && f < 0.14) { hud.fillStyle = `rgba(255,255,255,${0.7 * (1 - f / 0.14)})`; hud.fillRect(0, 0, W, H); }
    if (c.texto_final) {
      const k = t - (c.t_final != null ? c.t_final : Math.max(tv + 0.4, c.t1 - 1.4)); if (k < 0) return;
      const sc = lerp(1.7, 1, backOut(k / 0.4)); hud.save(); hud.translate(W / 2, P ? H * 0.69 : H * 0.72); hud.rotate(-0.07); hud.scale(sc, sc);
      hud.font = `900 ${P ? W * 0.17 : H * 0.17}px ${FONT}`; hud.textAlign = "center"; hud.textBaseline = "middle"; hud.lineJoin = "round";
      hud.lineWidth = (P ? W * 0.17 : H * 0.17) * 0.16; hud.strokeStyle = "#1d1c2b"; hud.strokeText(String(c.texto_final).toUpperCase(), 0, 0);
      hud.fillStyle = "#ffd84a"; hud.fillText(String(c.texto_final).toUpperCase(), 0, 0); hud.restore();
    }
  }

  // ------------------------------------------------------------------ quadro
  function reactAt(t) { // reacao ativa em t -> {tipo,k,r}
    for (const r of reacts) {
      if (t >= r.a - 0.01 && t <= r.b) { const k = smooth((t - r.a) / 0.16) * (r.scene.tipo === "punchline" ? 1 : (1 - smooth((t - (r.b - 0.35)) / 0.35))); return { tipo: r.tipo, k, r }; }
    }
    return null;
  }
  const tmpV = new THREE.Vector3();
  window.renderAtTime = function (t) {
    t = Math.max(0, Math.min(t, DUR));
    // ceu: do azul ao entardecer conforme a regra "come" a cidade
    const tFirst = (SC.find((c) => c.tipo === "degrau") || SC[0]).t0;
    const prog = clamp((t - tFirst) / Math.max(1, tPun - tFirst));
    scene.background.copy(skyDay).lerp(skyDusk, prog * 0.55); scene.fog.color.copy(scene.background);
    // personagem
    const s = D(t), p = pointAt(s), hd = headingAt(s, 0.9), v = speedAt(t);
    const amp = clamp(v / Math.max(0.01, VMAX) * 1.05, 0, 1);
    const ra = reactAt(t);
    walker.position.set(p.x, 0.16, p.z); walker.rotation.y = hd;
    let aux = 0;
    if (ra && ra.tipo === "olhar") { const ob = OBJ.filter((o) => !o.isRule && o.t <= t + 0.5).pop(); if (ob) { const dx = ob.x - p.x, dz = ob.z - p.z; let a = Math.atan2(dx, dz) - hd; a = Math.atan2(Math.sin(a), Math.cos(a)); aux = clamp(a, -1.1, 1.1); } }
    posePerson(walker, 2 * Math.PI * s / STRIDE, amp, ra && ra.tipo, ra ? ra.k : 0, aux);
    walker.userData.parts.body.position.y += 0; // (pose ja ajusta a altura)
    // marcas ? !
    const showQ = ra && ra.tipo === "duvida" && ra.k > 0.02, showE = ra && (ra.tipo === "susto") && ra.k > 0.02;
    for (const [m, on] of [[markQ, showQ], [markE, showE]]) {
      m.visible = !!on; if (on) { const pop = backOut(((t - ra.r.a) / 0.3)); m.position.set(p.x, 2.65 + Math.sin(t * 9) * 0.05, p.z); m.scale.setScalar(0.9 * pop); }
    }
    // objetos (pop-in com sobra) e nuvenzinhas
    for (const o of OBJ) {
      const d = t - o.t;
      if (d < 0) { o.g.visible = false; continue; }
      o.g.visible = true;
      if (o.drop) {
        const dd = d / 0.42, y = dd < 1 ? (1 - dd * dd) * 9 : Math.max(0, 0.45 * Math.exp(-(d - 0.42) * 9) * Math.abs(Math.sin((d - 0.42) * 16)));
        o.g.position.y = 0.16 + y; o.g.scale.set(1 + (dd >= 1 ? 0.12 * Math.exp(-(d - 0.42) * 10) : 0), 1 - (dd >= 1 ? 0.12 * Math.exp(-(d - 0.42) * 10) : 0), 1);
      } else { const sc = backOut(d / 0.5); o.g.scale.setScalar(Math.max(0.001, sc)); o.g.position.y = 0.16; }
    }
    for (const pf of puffGrp) {
      const d = t - pf.o.t - (pf.o.drop ? 0.4 : 0.02);
      pf.g.visible = d > 0 && d < 0.75; if (!pf.g.visible) continue;
      const k = d / 0.75;
      pf.cloud.forEach((m, i) => { m.position.set(m.userData.d[0] * k * 1.6, 0.2 + k * 1.2 * (0.4 + i * 0.08), m.userData.d[1] * k * 1.6); m.rotation.y = m.userData.rot + k; m.scale.setScalar(0.6 + k * 1.5); m.material.opacity = 0.9 * (1 - k); });
    }
    // bandeira do destino
    destGroup.userData.flag.scale.setScalar(t >= tFlag ? Math.max(0.001, backOut((t - tFlag) / 0.5)) : 0.001);
    destGroup.userData.flag.visible = t >= tFlag;
    // camera
    const cp = cameraAt(t);
    cam.fov = cp.fov; cam.updateProjectionMatrix();
    cam.position.set(cp.pos.x, cp.pos.y, cp.pos.z); cam.lookAt(cp.tgt.x, cp.tgt.y, cp.tgt.z);
    for (const o of OBJ) o.g.traverse((ch) => { if (ch.isSprite) { const dx = o.x - cam.position.x, dz = o.z - cam.position.z; const dist = Math.hypot(dx, dz, 2.5 - cam.position.y); ch.material.opacity = smooth((dist - 4.5) / 4); } });
    renderer.render(scene, cam);
    // HUD
    hud.clearRect(0, 0, W, H);
    drawMap(t); drawBadge(t); drawTimeLabel(t); drawStreet(t); drawFinal(t); drawCaption(t);
    return true;
  };
  TOWN.debugCam = (t) => { let sh = SHOTS[0]; for (const x of SHOTS) if (t >= x.t0) sh = x; return { mode: sh.mode, t0: sh.t0, t1: sh.t1, pose: cameraAt(t), s: D(t), L: L_USED }; };
  TOWN.info.L_USED = L_USED; TOWN.info.vel = L_USED / Math.max(1, Tw);
  TOWN.info.cenas = SC.length;
})();
})();
