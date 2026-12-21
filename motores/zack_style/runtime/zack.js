/* Zack Style 3D - runtime generico orientado a dados (Three.js r128 + DOM).
 * Le ./spec.json (gerado por criar_zack.py) e expoe window.renderAtTime(t), deterministico.
 * Nada aqui depende do tema: o tema entra so pelos dados (cenas -> elementos de um catalogo fechado).
 * Cada cena e um "diorama" em corte (o chao fatiado como um bolo), camera em whip a cada corte, legendas por palavra. */
(function () {
"use strict";

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const easeOut = (t) => 1 - Math.pow(1 - clamp(t), 3);
const easeInOut = (t) => { t = clamp(t); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
const easeOutBack = (t) => { t = clamp(t); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); };
const easeOutBounce = (t) => { t = clamp(t); const n1 = 7.5625, d1 = 2.75;
  if (t < 1 / d1) return n1 * t * t; if (t < 2 / d1) return n1 * (t -= 1.5 / d1) * t + 0.75;
  if (t < 2.5 / d1) return n1 * (t -= 2.25 / d1) * t + 0.9375; return n1 * (t -= 2.625 / d1) * t + 0.984375; };
function rng(seed) { let a = seed >>> 0; return function () { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

const ZACK = window.ZACK = { ready: null, errors: [] };
window.addEventListener("error", (e) => ZACK.errors.push(String(e.message || e)));

// ------------------------------------------------------------------------------------------------ materiais / helpers
const MATS = {};
function mat(c, o) {
  o = o || {};
  const k = c + "|" + (o.op == null ? 1 : o.op) + "|" + (o.em || "") + "|" + (o.side || 0) + "|" + (o.flat ? 1 : 0);
  if (!MATS[k]) {
    MATS[k] = new THREE.MeshLambertMaterial({ color: c, transparent: o.op != null && o.op < 1, opacity: o.op == null ? 1 : o.op,
      emissive: o.em ? new THREE.Color(o.em) : new THREE.Color(0x000000), side: o.side || THREE.FrontSide, flatShading: !!o.flat });
  }
  return MATS[k];
}
const EDGE_MAT = new THREE.LineBasicMaterial({ color: 0x1a1d24, transparent: true, opacity: 0.30 });
function edge(m, ang) { m.add(new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry, ang || 35), EDGE_MAT)); return m; }
// caixa ancorada na base (y = fundo)
function bx(p, w, h, d, c, x, y, z, o) {
  o = o || {}; const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat(c, o));
  m.position.set(x || 0, (y || 0) + h / 2, z || 0); if (o.edge !== false) edge(m); p.add(m); return m;
}
function cy(p, rt, rb, h, c, x, y, z, o) {   // cilindro vertical ancorado na base
  o = o || {}; const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, o.seg || 20), mat(c, o));
  m.position.set(x || 0, (y || 0) + h / 2, z || 0); if (o.edge) edge(m, 50); p.add(m); return m;
}
function sp(p, r, c, x, y, z, o) {
  o = o || {}; const m = new THREE.Mesh(new THREE.SphereGeometry(r, o.seg || 18, o.seg2 || 14, 0, Math.PI * 2, o.t0 || 0, o.t1 == null ? Math.PI : o.t1), mat(c, o));
  m.position.set(x || 0, y || 0, z || 0); p.add(m); return m;
}
function grp(p, x, y, z) { const g = new THREE.Group(); g.position.set(x || 0, y || 0, z || 0); if (p) p.add(g); return g; }
function shade(hex, f) { const c = new THREE.Color(hex); c.multiplyScalar(f); return "#" + c.getHexString(); }
function mix(a, b, t) { const c = new THREE.Color(a).lerp(new THREE.Color(b), t); return "#" + c.getHexString(); }
const TEX = {};
function canvasTex(key, w, h, draw, repeat) {
  if (TEX[key]) return TEX[key];
  const cv = document.createElement("canvas"); cv.width = w; cv.height = h; draw(cv.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(cv); t.anisotropy = 4; if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; }
  return (TEX[key] = t);
}

// ------------------------------------------------------------------------------------------------ texturas procedurais
function strataTex(tipo, W, H) {   // a "fatia de bolo": faixas de solo com seixos, raizes e ruido
  return canvasTex("strata_" + tipo, 2048, Math.round(2048 * H / W), (c, w, h) => {
    const u = h / H;   // pixels por unidade de mundo
    const P = tipo === "areia" ? [["#e9d9a6", 0.5], ["#d9c58a", 2.0], ["#c4a66a", 4.0], ["#8d8f93", 99]]
                               : [["#62b556", 0.55], ["#6b4426", 2.2], ["#c9772f", 5.4], ["#8a8d92", 99]];
    let y = 0, prev = 0, r = rng(5);
    for (const [col, th] of P) { c.fillStyle = col; c.fillRect(0, prev * u, w, (Math.min(th, H) - prev) * u + 2); prev = Math.min(th, H); }
    // borda da grama
    c.fillStyle = "#4f9a45"; c.fillRect(0, 0, w, 0.12 * u);
    for (let i = 0; i < 700; i++) {   // ruido / graozinhos
      const yy = r() * h, ww = (0.04 + r() * 0.16) * u; const dark = r() < 0.5;
      c.fillStyle = dark ? "rgba(0,0,0,0.10)" : "rgba(255,255,255,0.09)"; c.beginPath(); c.ellipse(r() * w, yy, ww, ww * 0.6, 0, 0, 7); c.fill();
    }
    for (let i = 0; i < 160; i++) {   // seixos e pedras
      const yy = (5.2 + r() * (H - 5.2)) * u, rr = (0.12 + r() * 0.5) * u; const g = 110 + r() * 60 | 0;
      c.fillStyle = `rgb(${g},${g + 3},${g + 8})`; c.strokeStyle = "rgba(0,0,0,0.28)"; c.lineWidth = 3;
      c.beginPath(); c.ellipse(r() * w, yy, rr, rr * 0.72, r() * 3, 0, 7); c.fill(); c.stroke();
    }
    for (let i = 0; i < 60; i++) {   // pedrinhas no barro
      const yy = (2.4 + r() * 3) * u, rr = (0.05 + r() * 0.12) * u;
      c.fillStyle = "rgba(255,230,190,0.5)"; c.beginPath(); c.ellipse(r() * w, yy, rr, rr * 0.7, 0, 0, 7); c.fill();
    }
    c.strokeStyle = "rgba(60,36,20,0.6)"; c.lineWidth = 5;   // raizes
    for (let i = 0; i < 22; i++) { let x = r() * w, yy = 0.5 * u; c.beginPath(); c.moveTo(x, yy);
      for (let k = 0; k < 5; k++) { x += (r() - 0.5) * 0.7 * u; yy += (0.15 + r() * 0.25) * u; c.lineTo(x, yy); } c.stroke(); }
  });
}
function ribTex(color) {   // chapa corrugada do container
  return canvasTex("rib_" + color, 512, 256, (c, w, h) => {
    c.fillStyle = color; c.fillRect(0, 0, w, h);
    for (let x = 0; x < w; x += 16) { c.fillStyle = "rgba(0,0,0,0.20)"; c.fillRect(x, 0, 5, h); c.fillStyle = "rgba(255,255,255,0.10)"; c.fillRect(x + 8, 0, 4, h); }
    c.fillStyle = "rgba(0,0,0,0.35)"; c.fillRect(0, 0, w, 10); c.fillRect(0, h - 10, w, 10);
    c.fillStyle = "rgba(0,0,0,0.5)"; for (const x of [0, w - 12]) c.fillRect(x, 0, 12, h);
  }, true);
}
function windowTex(wall, floors, cols) {
  return canvasTex("win_" + wall + floors + cols, 256, 64 * floors, (c, w, h) => {
    c.fillStyle = wall; c.fillRect(0, 0, w, h);
    const fw = w / cols, fh = h / floors;
    for (let f = 0; f < floors; f++) for (let k = 0; k < cols; k++) {
      c.fillStyle = "#cfe8f7"; c.fillRect(k * fw + fw * 0.22, f * fh + fh * 0.2, fw * 0.56, fh * 0.52);
      c.fillStyle = "rgba(255,255,255,.55)"; c.fillRect(k * fw + fw * 0.26, f * fh + fh * 0.24, fw * 0.16, fh * 0.44);
      c.strokeStyle = shade(wall, 0.6); c.lineWidth = 3; c.strokeRect(k * fw + fw * 0.22, f * fh + fh * 0.2, fw * 0.56, fh * 0.52);
    }
  });
}
function ballTex() {
  return canvasTex("ball", 256, 128, (c, w, h) => {
    const cols = ["#ff4d4d", "#ffffff", "#ffd23f", "#ffffff", "#2f7bff", "#ffffff"];
    for (let i = 0; i < 6; i++) { c.fillStyle = cols[i]; c.fillRect(i * w / 6, 0, w / 6 + 1, h); }
  });
}
function planksTex() {
  return canvasTex("planks", 256, 256, (c, w, h) => {
    c.fillStyle = "#c58f55"; c.fillRect(0, 0, w, h);
    for (let x = 0; x < w; x += 32) { c.fillStyle = "rgba(60,30,10,.45)"; c.fillRect(x, 0, 3, h); }
    const r = rng(3); for (let i = 0; i < 90; i++) { c.fillStyle = "rgba(90,50,20,.18)"; c.fillRect(r() * w, r() * h, 2, 8 + r() * 24); }
  }, true);
}

// ------------------------------------------------------------------------------------------------ clima / ceu
const CLIMA = {
  dia:        { top: "#59b8ef", bot: "#d6f0ff", hemiS: "#ffffff", hemiG: "#9aa6b3", hemi: 0.92, dir: 0.82, dirC: "#fff4de", grass: "#6cc35f", fog: null, rain: 0, nuv: 1.0 },
  nublado:    { top: "#8c9aa8", bot: "#cdd5dc", hemiS: "#f2f5f8", hemiG: "#8a929b", hemi: 0.95, dir: 0.35, dirC: "#e8eef4", grass: "#5fae58", fog: null, rain: 0, nuv: 1.6 },
  chuva:      { top: "#56626f", bot: "#97a3ae", hemiS: "#dfe8f1", hemiG: "#6b747d", hemi: 0.82, dir: 0.22, dirC: "#cfdbe8", grass: "#4f9b50", fog: null, rain: 1, nuv: 2.0 },
  tempestade: { top: "#242b36", bot: "#515b68", hemiS: "#b7c4d6", hemiG: "#4a525d", hemi: 0.66, dir: 0.20, dirC: "#b9c8de", grass: "#43853f", fog: null, rain: 2, nuv: 2.4 },
  noite:      { top: "#0b1230", bot: "#2a3566", hemiS: "#8fa4e0", hemiG: "#3a4566", hemi: 0.78, dir: 0.46, dirC: "#a9bfff", grass: "#2f6a47", fog: null, rain: 0, nuv: 0.4 },
  entardecer: { top: "#566bb4", bot: "#ffb47a", hemiS: "#ffe2c4", hemiG: "#9a8a8e", hemi: 0.86, dir: 0.78, dirC: "#ffb871", grass: "#5d9a4c", fog: null, rain: 0, nuv: 0.9 },
};

// exporta para as partes seguintes (mesmo arquivo)
ZACK._h = { clamp, lerp, easeOut, easeInOut, easeOutBack, easeOutBounce, rng, mat, edge, bx, cy, sp, grp, shade, mix, canvasTex, strataTex, ribTex, windowTex, ballTex, planksTex, CLIMA };

const { mat: _m } = ZACK._h;
const hexOf = (v, d) => (typeof v === "string" && /^#[0-9a-f]{6}$/i.test(v)) ? v : d;
const TAU = Math.PI * 2;

// ------------------------------------------------------------------------------------------------ construtores
// cada construtor devolve { g, w, h, tick?(el, t, tl) }.  Origem = centro da base; +z = para a camera.
const B = {};

// ---- pessoa: boneco 3D "toon" com rosto, em escala de brinquedo (~2.6 de altura) ----
B.pessoa = function (P) {
  const L = P.look || {}; const skin = hexOf(L.pele, "#e8b48c");
  const shirt = hexOf(L.camisa, "#d93a3a"), pants = hexOf(L.calca, "#4d5258"), hair = hexOf(L.cabelo, "#5a3a22");
  const fat = L.gordo ? 1.3 : 1;
  const g = grp(); const root = grp(g); root.scale.setScalar(0.76 * (L.pequeno ? 0.72 : 1));
  const legs = [];
  for (const s of [-1, 1]) {
    const lg = grp(root, s * 0.3 * fat, 1.15, 0);
    cy(lg, 0.23, 0.2, 1.0, pants, 0, -1.0, 0);
    bx(lg, 0.5, 0.22, 0.8, "#2b2b30", 0, -1.15, 0.12);
    legs.push(lg);
  }
  const body = grp(root, 0, 1.15, 0);
  cy(body, 0.6 * fat, 0.66 * fat, 1.25, shirt, 0, 0, 0, { seg: 26 });
  sp(body, 0.6 * fat, shirt, 0, 1.25, 0, { t1: Math.PI / 2 });
  if (L.gordo) sp(body, 0.82, shirt, 0, 0.45, 0.22);
  cy(body, 0.17, 0.19, 0.22, skin, 0, 1.25, 0);
  const arms = [];
  for (const s of [-1, 1]) {
    const ar = grp(body, s * (0.72 * fat + 0.04), 1.1, 0);
    cy(ar, 0.17, 0.15, 0.95, shirt, 0, -0.95, 0);
    sp(ar, 0.17, shirt, 0, 0, 0);
    sp(ar, 0.19, skin, 0, -1.05, 0);
    ar.userData.s = s; arms.push(ar);
  }
  const head = grp(body, 0, 1.78, 0);
  sp(head, 0.56, skin, 0, 0, 0, { seg: 24, seg2: 18 });
  for (const s of [-1, 1]) sp(head, 0.11, skin, s * 0.56, -0.02, 0);
  sp(head, 0.1, shade(skin, 0.92), 0, -0.05, 0.56);
  const eyes = [];
  for (const s of [-1, 1]) {
    const e = grp(head, s * 0.21, 0.1, 0.5);
    sp(e, 0.1, "#ffffff", 0, 0, 0); sp(e, 0.065, "#1a1a1f", 0, 0, 0.065);
    bx(head, 0.24, 0.05, 0.05, hair, s * 0.21, 0.3, 0.52, { edge: false });
    eyes.push(e);
  }
  const mouth = sp(head, 0.15, "#5a1f1f", 0, -0.24, 0.5, { seg: 12 }); mouth.scale.set(1, 0.32, 0.4);
  if (L.capacete) {
    const hc = hexOf(L.capacete, "#f2c230");
    sp(head, 0.62, hc, 0, 0.04, 0, { t1: Math.PI * 0.52 });
    cy(head, 0.7, 0.7, 0.07, hc, 0, 0.2, 0.0);
  } else if (L.chapeu) {
    cy(head, 0.9, 0.9, 0.06, hexOf(L.chapeu, "#8a5a2b"), 0, 0.33, 0); cy(head, 0.45, 0.5, 0.4, hexOf(L.chapeu, "#8a5a2b"), 0, 0.36, 0);
  } else if (!L.careca) {
    const h1 = sp(head, 0.6, hair, 0, 0.04, -0.03, { t1: Math.PI * 0.56 }); h1.rotation.x = -0.18;
    sp(head, 0.3, hair, 0, 0.45, 0.35);
  } else {
    for (const s of [-1, 1]) sp(head, 0.17, shade(hair, 1), s * 0.5, 0.05, -0.05);   // so as laterais
  }
  if (L.barba) { const b = sp(head, 0.575, hair, 0, -0.04, 0.03, { t0: Math.PI * 0.6, t1: Math.PI * 0.4 }); b.scale.set(1, 1, 1.02); }
  if (L.bigode) { bx(head, 0.46, 0.09, 0.1, hair, 0, -0.12, 0.54); }
  if (L.oculos) { for (const s of [-1, 1]) { const o = new THREE.Mesh(new THREE.TorusGeometry(0.13, 0.025, 8, 18), mat("#222")); o.position.set(s * 0.21, 0.1, 0.58); head.add(o); } }
  const st = { legs, arms, body, head, mouth, eyes, root, fat };
  return { g, w: 1.7 * fat, h: 2.7, d: 1.2, st, tick: tickPessoa };
};
function tickPessoa(el, t, tl) {
  const s = el.obj.st, a = el.anim; const act = tl >= 0;
  let walk = 0, laugh = 0, raise = 0, wave = 0, point = 0, scare = 0, work = 0, jump = 0, cheer = 0;
  if (a === "entra_esq" || a === "entra_dir") walk = tl < el.dur ? 1 : 0;
  if (a === "anda") walk = act ? 1 : 0;
  if (a === "ri") laugh = act && tl < el.dur + 1.2 ? 1 : 0;
  if (a === "aponta") point = act ? easeOutQ(tl / 0.3) : 0;
  if (a === "acena") wave = act ? 1 : 0;
  if (a === "assusta") scare = act ? 1 : 0;
  if (a === "trabalha") work = act ? 1 : 0;
  if (a === "comemora") cheer = act ? 1 : 0;
  if (a === "pula") jump = act ? 1 : 0;
  const ph = t * 10;
  for (let i = 0; i < 2; i++) {
    const sgn = i === 0 ? 1 : -1;
    s.legs[i].rotation.x = walk ? Math.sin(ph) * 0.65 * sgn : 0;
  }
  const ar = s.arms;
  ar.forEach((arm, i) => { arm.rotation.set(0, 0, arm.userData.s * 0.08); });
  if (walk) { ar[0].rotation.x = -Math.sin(ph) * 0.6; ar[1].rotation.x = Math.sin(ph) * 0.6; }
  if (point) { const arm = (el.side || 1) < 0 ? ar[0] : ar[1]; arm.rotation.z = arm.userData.s * (1.35 * point); arm.rotation.x = -0.3 * point; }
  if (wave) { ar[0].rotation.z = -(2.5 + Math.sin(t * 9) * 0.35); }
  if (scare) { ar.forEach((arm) => { arm.rotation.z = arm.userData.s * 2.5; }); }
  if (cheer) { ar.forEach((arm, i) => { arm.rotation.z = arm.userData.s * (2.7 + Math.sin(t * 8 + i) * 0.25); }); }
  if (work) { const sw = Math.sin(t * 8); ar[0].rotation.x = -0.6 - sw * 0.9; ar[1].rotation.x = -0.6 + sw * 0.9; s.body.rotation.x = 0.12 + sw * 0.05; }
  else s.body.rotation.x = 0;
  const bob = walk ? Math.abs(Math.sin(ph)) * 0.09 : Math.sin(t * 2.2) * 0.012;
  s.root.position.y = bob;
  let jy = 0;
  if (scare) jy += Math.max(0, Math.sin(clamp(tl / 0.5) * Math.PI)) * 0.5;
  if (cheer) jy += Math.abs(Math.sin(t * 7)) * 0.4;
  if (jump) jy += Math.max(0, Math.sin(clamp(tl / 0.8) * Math.PI)) * 0.9;
  s.root.position.y += jy;
  s.root.rotation.z = laugh ? Math.sin(t * 22) * 0.04 : 0;
  s.body.scale.set(1, 1 + (laugh ? Math.sin(t * 22) * 0.025 : Math.sin(t * 2.2) * 0.008), 1);
  s.head.rotation.x = laugh ? -0.32 + Math.sin(t * 22) * 0.05 : (scare ? -0.1 : Math.sin(t * 1.3) * 0.03);
  s.head.rotation.z = laugh ? Math.sin(t * 11) * 0.08 : 0;
  const open = laugh ? 1.9 + Math.sin(t * 22) * 0.6 : (scare ? 2.4 : (cheer ? 1.7 : 0.32 + Math.max(0, Math.sin(t * 3)) * 0.06));
  s.mouth.scale.set(laugh ? 1.4 : 1, open * (laugh ? 0.7 : 0.55), 0.4);
  s.eyes.forEach((e) => { e.scale.y = laugh ? 0.35 : (Math.sin(t * 0.9 + 1) > 0.985 ? 0.15 : 1); });
}
function easeOutQ(t) { return 1 - Math.pow(1 - clamp(t), 2); }

// ---- casa (opcao "corte": parede da frente aberta mostrando andares e moveis) ----
B.casa = function (P) {
  const wall = hexOf(P.cor, "#f1f1ee"), roof = hexOf(P.cor_telhado, "#6a6f78"); const fl = Math.max(1, P.andares || 2);
  const W = 8.4, D = 6.4, FH = 3.2, H = FH * fl; const g = grp(); let w = W;
  if (!P.corte) {
    const tex = windowTex(wall, fl, 3);
    const body = new THREE.Mesh(new THREE.BoxGeometry(W, H, D), [mat(shade(wall, 0.9)), mat(shade(wall, 0.9)), mat(wall), mat(wall), new THREE.MeshLambertMaterial({ map: tex }), mat(shade(wall, 0.92))]);
    body.position.y = H / 2; edge(body); g.add(body);
    bx(g, 1.3, 2.3, 0.14, "#8a5a2b", 0, 0, D / 2 + 0.05);   // porta
    sp(g, 0.09, "#f2c230", 0.45, 1.15, D / 2 + 0.16);
  } else {
    const t = 0.28;   // paredes e lajes com a frente aberta
    bx(g, W, 0.35, D, "#b9b6ae", 0, 0, 0);
    bx(g, W, H, t, shade(wall, 0.96), 0, 0, -D / 2 + t / 2);
    bx(g, t, H, D, shade(wall, 0.86), -W / 2 + t / 2, 0, 0); bx(g, t, H, D, shade(wall, 0.86), W / 2 - t / 2, 0, 0);
    for (let f = 1; f < fl; f++) bx(g, W, 0.3, D, "#a79f94", 0, f * FH - 0.1, 0);
    for (let f = 0; f < fl; f++) {
      const y0 = f * FH + 0.35;
      bx(g, 1.9, 0.9, 1.0, f % 2 ? "#7a8fb5" : "#b66a4a", -2.4, y0, -1.3);   // sofa / cama
      bx(g, 1.2, 1.3, 0.8, "#c9a46b", 2.4, y0, -1.8);
      bx(g, 0.9, 0.7, 0.9, "#8a5a2b", 0.3, y0, -0.6);
    }
  }
  const rg = grp(g, 0, H, 0);
  const shape = new THREE.Shape(); shape.moveTo(-W / 2 - 0.5, 0); shape.lineTo(W / 2 + 0.5, 0); shape.lineTo(0, 2.6); shape.closePath();
  const gm = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: D + 1, bevelEnabled: false }), mat(roof)); gm.position.z = -D / 2 - 0.5; edge(gm); rg.add(gm);
  bx(g, 0.9, 2.2, 0.9, "#9a9fa8", W * 0.28, H + 0.6, -D * 0.2);   // chamine
  return { g, w, h: H + 2.6, d: D, roofY: H + 0.1, floors: fl, floorH: FH };
};

// ---- predio ----
B.predio = function (P) {
  const wall = hexOf(P.cor, "#9fb4c8"); const fl = Math.max(3, P.andares || 6); const W = 5.6, D = 5, H = fl * 1.7; const g = grp();
  const tex = windowTex(wall, fl, 3);
  const body = new THREE.Mesh(new THREE.BoxGeometry(W, H, D), [mat(shade(wall, 0.85)), mat(shade(wall, 0.85)), mat(shade(wall, 1.05)), mat(wall), new THREE.MeshLambertMaterial({ map: tex }), mat(shade(wall, 0.9))]);
  body.position.y = H / 2; edge(body); g.add(body);
  bx(g, W + 0.3, 0.3, D + 0.3, shade(wall, 0.7), 0, H, 0); bx(g, 1, 0.8, 1, "#7d8590", 1.2, H + 0.3, 0.3);
  return { g, w: W, h: H + 0.8, d: D };
};

// ---- veiculos ----
function rodas(g, xs, y, z, r, w) { xs.forEach((x) => { for (const zz of [z, -z]) { const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, w, 18), mat("#25252a")); m.rotation.x = Math.PI / 2; m.position.set(x, y, zz); g.add(m); const hub = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.5, r * 0.5, w + 0.02, 12), mat("#b8bcc4")); hub.rotation.x = Math.PI / 2; hub.position.set(x, y, zz); g.add(hub); } }); }
B.carro = function (P) {
  const g = grp(); const cols = [hexOf(P.cor, "#d93a3a"), "#2f6fd6", "#f2c230", "#3fa34d", "#f1f1ee", "#8d9299", "#f08a24", "#8450c4"];
  const n = Math.max(1, P.n || 1); const layers = []; let left = n, k = 4; while (left > 0) { const m = Math.min(k, left); layers.push(m); left -= m; k = Math.max(1, k - 1); }
  let idx = 0, top = 0;
  layers.forEach((m, li) => { for (let i = 0; i < m; i++) {
    const c = n === 1 ? cols[0] : cols[(idx++ + (li * 3)) % cols.length]; const car = grp(g, (i - (m - 1) / 2) * 3.4 + (li % 2) * 0.3, li * 1.65, (i % 2) * 0.25);
    car.rotation.z = n > 1 ? ((idx % 3) - 1) * 0.04 : 0;
    bx(car, 3.2, 0.8, 1.6, c, 0, 0.35, 0); bx(car, 1.8, 0.7, 1.45, shade(c, 1.12), -0.1, 1.15, 0);
    bx(car, 1.5, 0.5, 1.5, "#bfe3f5", -0.1, 1.2, 0, { edge: false }); rodas(car, [-1.0, 1.0], 0.38, 0.78, 0.38, 0.3); } top = layers.length; });
  return { g, w: n > 1 ? 11 : 3.3, h: 1.9 + (top - 1) * 1.65, d: 1.8 };
};
B.caminhao = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#f2c230");
  bx(g, 4.6, 2.5, 2.1, hexOf(P.cor2, "#f1f1ee"), -1.2, 0.7, 0); bx(g, 1.8, 1.7, 2.0, c, 2.1, 0.5, 0); bx(g, 1.0, 0.8, 2.02, "#bfe3f5", 2.55, 1.35, 0, { edge: false });
  bx(g, 7, 0.35, 2.0, "#3a3d44", 0, 0.35, 0); rodas(g, [-2.7, -0.9, 2.3], 0.55, 1.0, 0.55, 0.4);
  return { g, w: 7, h: 3.3, d: 2.2 };
};
B.escavadeira = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#f2c230");
  bx(g, 4.4, 0.8, 2.3, "#2e2f34", 0, 0, 0); bx(g, 3.2, 1.3, 2.1, c, -0.2, 0.8, 0); bx(g, 1.5, 1.4, 1.7, shade(c, 1.1), 1.0, 2.1, 0); bx(g, 1.0, 0.9, 1.72, "#bfe3f5", 1.15, 2.3, 0, { edge: false });
  const boom = grp(g, 1.4, 1.6, 0); const arm = grp(boom, 0, 0, 0);
  const b1 = bx(arm, 0.5, 4.2, 0.5, c, 0, 0, 0); b1.position.set(0, 2.1, 0); b1.rotation.z = 0; arm.rotation.z = -0.95;
  const fore = grp(arm, 0, 4.2, 0); bx(fore, 0.4, 3.2, 0.4, shade(c, 0.9), 0, 0, 0); fore.rotation.z = 1.5;
  const bucket = grp(fore, 0, 3.2, 0); bx(bucket, 1.1, 0.9, 1.3, "#4a4d54", 0, -0.4, 0);
  return { g, w: 5.5, h: 5, d: 2.3, tick: (el, t, tl) => { const w = el.anim === "trabalha" && tl >= 0 ? Math.sin(t * 2.6) : 0; arm.rotation.z = -0.95 + w * 0.25; fore.rotation.z = 1.5 + w * 0.5; bucket.rotation.z = w * 0.6; } };
};
B.guindaste = function (P) {   // guindaste movel; "carga" fica pendurada no gancho e desce com anim "desce"
  const g = grp(); const c = hexOf(P.cor, "#f2c230"); const s = P.lado === "esq" ? -1 : 1;
  bx(g, 5.2, 1.0, 2.6, "#34363c", 0, 0.5, 0); bx(g, 5.0, 1.5, 2.5, c, 0, 1.4, 0); bx(g, 1.4, 1.2, 2.3, shade(c, 1.1), -s * 1.6, 2.7, 0); bx(g, 0.9, 0.7, 2.32, "#bfe3f5", -s * 1.6, 2.9, 0, { edge: false });
  rodas(g, [-1.8, 0, 1.8], 0.5, 1.3, 0.55, 0.5);
  const boom = grp(g, s * 0.5, 2.9, 0); boom.rotation.z = -s * 0.52;
  bx(boom, 0.7, 12.5, 0.7, c, 0, 0, 0); bx(boom, 0.9, 1, 0.9, shade(c, 0.85), 0, 11.5, 0);
  const tipX = s * (0.5 + Math.sin(0.52) * 12.2), tipY = 2.9 + Math.cos(0.52) * 12.2;
  const hook = grp(g, tipX, 0, 0); const cable = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 1, 6), mat("#222")); hook.add(cable);
  const hk = grp(hook, 0, 0, 0); bx(hk, 0.5, 0.4, 0.5, "#555", 0, -0.2, 0);
  let load = null, loadH = 0;
  if (P.carga) { const mk = B[P.carga]; if (mk) { const o = mk({ cor: P.cor2 || "#2f6b3a", n: 1, look: {} }); load = o.g; loadH = o.h; hk.add(load); load.position.y = -loadH - 0.4; } }
  const dropMax = Math.max(4, P.profundidade || 9), hTop = tipY - 1.2;
  return { g, w: 5.2 + 2 * 6.2, h: tipY + 1, d: 2.6, hook: { hook, cable, hk, hTop, dropMax, loadH }, offX: s * 3.2,
    tick: (el, t, tl) => { const H = el.obj.hook; const k = el.anim === "desce" ? easeInOut(tl / el.dur) : (el.anim === "sobe" ? 1 - easeInOut(tl / el.dur) : 0);
      const drop = H.dropMax * (el.anim === "desce" || el.anim === "sobe" ? k : 0); const y = H.hTop - drop; hk.position.y = y; const sw = Math.sin(t * 1.7) * 0.09 * (1 - k * 0.5); hook.rotation.z = sw;
      cable.scale.y = Math.max(0.1, tipY - y); cable.position.y = (tipY + y) / 2; } };
};

// ---- estruturas ----
B.container = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#2f6b3a"); const n = Math.max(1, P.n || 1);
  if (P.corte && n === 1) {   // bunker visto por dentro: frente aberta, cama, prateleiras e lampada
    const t = 0.22, Wd = 6.6, Hh = 2.7, Dp = 2.7;
    bx(g, Wd, t, Dp, shade(c, 0.7), 0, 0, 0); bx(g, Wd, t, Dp, shade(c, 0.85), 0, Hh - t, 0);
    bx(g, Wd, Hh, t, "#d8c9a8", 0, 0, -Dp / 2 + t / 2, { edge: false });
    for (const s of [-1, 1]) bx(g, t, Hh, Dp, c, s * (Wd / 2 - t / 2), 0, 0);
    bx(g, Wd, 0.12, Dp - 0.2, "#7a5a3a", 0, t, 0.0, { edge: false });
    bx(g, 2.0, 0.55, 1.0, "#c9533e", -2.0, t + 0.12, -0.5); bx(g, 2.0, 0.18, 1.0, "#f1f1ee", -2.0, t + 0.67, -0.5);
    for (const y of [0.9, 1.6]) bx(g, 1.8, 0.1, 0.5, "#9b7a4a", 2.2, y, -Dp / 2 + 0.4);
    for (let i = 0; i < 4; i++) bx(g, 0.34, 0.45, 0.34, ["#d93a3a", "#f2c230", "#3fa34d", "#2f6fd6"][i], 1.6 + i * 0.4, 0.99, -Dp / 2 + 0.4, { edge: false });
    sp(g, 0.2, "#fff2a8", 0, Hh - 0.5, 0, { em: "#ffd95a" });
    const glow = new THREE.Mesh(new THREE.PlaneGeometry(6, 2.6), new THREE.MeshBasicMaterial({ color: 0xffe9a0, transparent: true, opacity: 0.12, depthWrite: false })); glow.position.set(0, Hh / 2, Dp / 2 - 0.2); g.add(glow);
    return { g, w: Wd, h: Hh, d: Dp };
  } const cols = n > 3 ? Math.min(n, 3) : n; const rowsN = Math.ceil(n / cols);
  const pal = [c, "#d93a3a", "#2f6fd6", "#f2c230", "#8d9299", "#f08a24"]; let k = 0;
  for (let r = 0; r < rowsN; r++) for (let i = 0; i < cols && k < n; i++, k++) {
    const col = n === 1 ? c : pal[(k + r) % pal.length]; const t = ribTex(col); t.repeat.set(3, 1);
    const m = new THREE.Mesh(new THREE.BoxGeometry(6.6, 2.7, 2.7), [mat(shade(col, 0.8)), mat(shade(col, 0.8)), mat(shade(col, 1.1)), mat(shade(col, 0.7)), new THREE.MeshLambertMaterial({ map: t }), mat(shade(col, 0.9))]);
    m.position.set((i - (cols - 1) / 2) * 6.8, r * 2.72 + 1.35, 0); edge(m); g.add(m);
    bx(g, 0.1, 2.3, 1.1, shade(col, 0.55), (i - (cols - 1) / 2) * 6.8 + 3.25, r * 2.72 + 0.2, 0.75, { edge: false });
  }
  return { g, w: cols * 6.8, h: rowsN * 2.72, d: 2.8 };
};
B.piscina = function (P) {
  const g = grp(); const W = P.largura || 7, Hh = 2.0, D = 4.2, level = P.cheio >= 0 ? P.cheio : 1;
  bx(g, W + 0.8, Hh + 0.3, D + 0.8, "#cfd0d3", 0, 0, 0);
  const wat = bx(g, W, Hh, D + 0.82, "#35b5e8", 0, 0.12, 0, { op: 0.92, edge: false });
  bx(g, 0.5, 2.2, 0.12, "#e6e6ea", W / 2 - 0.9, Hh * 0.5, D / 2 + 0.5); bx(g, 0.5, 0.12, 1.0, "#e6e6ea", W / 2 - 0.9, Hh * 0.5 + 2.1, D / 2 + 0.05);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.6, 0.2, 8, 20), mat("#ff5a5a")); ring.rotation.x = Math.PI / 2 - 0.4; g.add(ring);
  return { g, w: W + 0.8, h: Hh + 0.3, d: D, water: wat, wH: Hh, tick: (el, t, tl) => { const e = el.anim === "enche" ? clamp(tl / el.dur) : (el.anim === "esvazia" ? 1 - clamp(tl / el.dur) : 1); const lv = Math.max(0.03, level * e);
      wat.scale.y = lv; wat.position.y = 0.12 + (Hh * lv) / 2; ring.position.set(Math.sin(t * 0.8) * 1.2, 0.12 + Hh * lv + 0.1, 0.5); } };
};
B.agua = function (P) {   // volume de agua translucido; nivel sobe (enche) ou desce (esvazia)
  const g = grp(); const W = P.largura || 8, Hm = P.profundidade || 3, level = P.cheio >= 0 ? P.cheio : 1, D = 4.5;
  const body = bx(g, W, Hm, D, "#2e9fd8", 0, 0, 0, { op: 0.62, edge: false });
  const top = bx(g, W, 0.12, D, "#8fdcff", 0, Hm, 0, { op: 0.85, edge: false });
  const surf = grp(g, 0, 0, D / 2 + 0.02);
  return { g, w: W, h: Hm, d: D, tick: (el, t, tl) => { const e = el.anim === "enche" ? clamp(tl / el.dur) : (el.anim === "esvazia" ? 1 - clamp(tl / el.dur) : 1); const lv = Math.max(0.02, level * easeInOut(e));
    body.scale.y = lv; body.position.y = (Hm * lv) / 2; top.position.y = Hm * lv + Math.sin(t * 2.4) * 0.05; top.visible = lv > 0.03; } };
};
B.bloco = function (P) {
  const g = grp(); const n = Math.max(1, P.n || 1); const c = hexOf(P.cor, "#b9bcc2"); const gap = 2.4;
  for (let i = 0; i < n; i++) bx(g, 1.5, 1.2, 2.2, shade(c, 0.96 + (i % 2) * 0.05), (i - (n - 1) / 2) * (P.largura ? P.largura / Math.max(1, n - 1) : gap), 0, 0);
  const span = n > 1 ? (P.largura || gap * (n - 1)) : 0;
  return { g, w: span + 1.5, h: 1.2, d: 2.2 };
};
B.laje = function (P) { const g = grp(); const W = P.largura || 8, T = P.profundidade && P.profundidade < 3 ? P.profundidade : 0.9; bx(g, W, T, 4.6, hexOf(P.cor, "#bdbfc4"), 0, 0, 0); return { g, w: W, h: T, d: 4.6 }; };
B.coluna = function (P) {
  const g = grp(); const n = Math.max(1, P.n || 1), W = P.largura || (n > 1 ? 8 : 1), Hh = P.profundidade || 5; const c = hexOf(P.cor, "#b0b3b9");
  for (let i = 0; i < n; i++) { const x = n === 1 ? 0 : (i / (n - 1) - 0.5) * W; cy(g, 0.5, 0.5, Hh, c, x, 0, 0, { edge: true }); bx(g, 1.5, 0.3, 1.5, shade(c, 1.1), x, Hh, 0); }
  return { g, w: W + 1.5, h: Hh + 0.3, d: 1.5 };
};
B.tubo = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#9aa1aa");
  if (P.orient === "vertical") {   // cano em pe (revestimento, coluna, chamine)
    const Hh = P.profundidade || 6;
    const m = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, Hh, 24, 1, true), new THREE.MeshLambertMaterial({ color: c, side: THREE.DoubleSide })); m.position.y = Hh / 2; g.add(m);
    for (let i = 0; i <= Math.max(2, Math.round(Hh / 1.6)); i++) { const r = new THREE.Mesh(new THREE.TorusGeometry(0.64, 0.07, 8, 24), mat(shade(c, 0.7))); r.rotation.x = Math.PI / 2; r.position.y = (i / Math.max(2, Math.round(Hh / 1.6))) * Hh; g.add(r); }
    return { g, w: 1.5, h: Hh, d: 1.5 };
  }
  const L = P.largura || 8;
  const m = new THREE.Mesh(new THREE.CylinderGeometry(0.85, 0.85, L, 24, 1, true), new THREE.MeshLambertMaterial({ color: c, side: THREE.DoubleSide })); m.rotation.z = Math.PI / 2; m.position.y = 0.85; g.add(m);
  for (let i = 0; i <= 4; i++) { const r = new THREE.Mesh(new THREE.TorusGeometry(0.87, 0.07, 8, 24), mat(shade(c, 0.7))); r.rotation.y = Math.PI / 2; r.position.set((i / 4 - 0.5) * L, 0.85, 0); g.add(r); }
  return { g, w: L, h: 1.7, d: 1.7 };
};
B.tanque = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#c9ccd2"); const L = P.largura || 5.2;
  const m = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.5, L, 28), mat(c)); m.rotation.z = Math.PI / 2; m.position.y = 1.55; g.add(m);
  for (const s of [-1, 1]) { const cap = sp(g, 1.5, c, s * L / 2, 1.55, 0, { t1: Math.PI / 2 }); cap.rotation.z = -s * Math.PI / 2; }
  for (const x of [-L * 0.28, L * 0.28]) { const b = new THREE.Mesh(new THREE.TorusGeometry(1.53, 0.1, 8, 28), mat(hexOf(P.cor2, "#e0a52a"))); b.rotation.y = Math.PI / 2; b.position.set(x, 1.55, 0); g.add(b); }
  cy(g, 0.35, 0.35, 0.4, shade(c, 0.8), 0, 3.0, 0);
  return { g, w: L + 3, h: 3.4, d: 3.0 };
};
B.buraco = function (P) {   // cavidade no corte do solo (desenhada sobre a face do corte)
  const g = grp(); const W = P.largura || 7.5, D = P.profundidade || 5.5;
  return { g, w: W, h: D, d: 0.1, pit: { W, D, estado: P.estado } };
};
B.monte_terra = function (P) {
  const g = grp(); const W = P.largura || 6; const m = sp(g, W / 2, hexOf(P.cor, "#7a4e2d"), 0, 0, 0, { t1: Math.PI / 2, seg: 22 }); m.scale.set(1, 0.42, 0.9); const r = rng(9);
  for (let i = 0; i < 6; i++) sp(g, 0.3 + r() * 0.3, "#5e3a20", (r() - 0.5) * W * 0.7, 0.2 + r() * 0.5, 0.5 + r() * 0.5, { seg: 8, seg2: 6 });
  return { g, w: W, h: W * 0.21, d: W * 0.8 };
};
B.escotilha = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#7d8590"); const m = cy(g, 1.0, 1.0, 0.25, c, 0, 0, 0.8, { edge: true }); cy(g, 0.8, 0.8, 0.1, shade(c, 1.2), 0, 0.25, 0.8);
  bx(g, 0.9, 0.12, 0.12, "#2a2d33", 0, 0.38, 0.8); return { g, w: 2.2, h: 0.4, d: 2 };
};
B.escada = function (P) {
  const g = grp(); const Hh = P.profundidade || 5; for (const s of [-1, 1]) bx(g, 0.12, Hh, 0.12, "#c9ccd2", s * 0.55, 0, 0);
  for (let y = 0.4; y < Hh; y += 0.55) bx(g, 1.1, 0.1, 0.1, "#c9ccd2", 0, y, 0); return { g, w: 1.3, h: Hh, d: 0.3 };
};
B.cerca = function (P) {
  const g = grp(); const W = P.largura || 9; const n = Math.max(6, Math.round(W / 0.75)); const c = hexOf(P.cor, "#c9a36a");
  for (let i = 0; i < n; i++) bx(g, 0.5, 2.1, 0.12, shade(c, 0.95 + (i % 3) * 0.05), (i / (n - 1) - 0.5) * W, 0, 0);
  bx(g, W, 0.18, 0.14, shade(c, 0.8), 0, 0.5, 0.1); bx(g, W, 0.18, 0.14, shade(c, 0.8), 0, 1.4, 0.1); return { g, w: W, h: 2.1, d: 0.3 };
};
B.poste = function (P) { const g = grp(); cy(g, 0.1, 0.14, 5.2, "#3d4047", 0, 0, 0); bx(g, 1.3, 0.2, 0.3, "#3d4047", 0.5, 5.1, 0); sp(g, 0.28, "#fff3b0", 1.1, 4.95, 0, { em: "#ffe27a" }); return { g, w: 1.5, h: 5.4, d: 0.5 }; };

// ---- natureza ----
B.arvore = function (P) {
  const g = grp(); const s = 1; cy(g, 0.28, 0.4, 2.8, "#7a5232", 0, 0, 0); const c = hexOf(P.cor, "#3f9a4a");
  sp(g, 1.7, c, 0, 3.7, 0); sp(g, 1.3, shade(c, 1.12), 0.9, 3.2, 0.3); sp(g, 1.2, shade(c, 0.92), -1.0, 3.3, -0.2); sp(g, 0.95, shade(c, 1.2), 0.1, 4.9, 0.1);
  return { g, w: 3.8, h: 5.9, d: 3.4 };
};
B.rocha = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#8d9299"); const n = Math.max(1, P.n || 1); const r = rng(4);
  for (let i = 0; i < n; i++) { const m = new THREE.Mesh(new THREE.DodecahedronGeometry(0.5 + r() * 0.4, 0), mat(shade(c, 0.85 + r() * 0.3), { flat: true })); m.position.set((i - (n - 1) / 2) * 1.2 + (r() - 0.5) * 0.3, 0.5, (r() - 0.5) * 0.3); m.rotation.set(r() * 3, r() * 3, r() * 3); m.scale.y = 0.8; edge(m); g.add(m); }
  return { g, w: n * 1.2 + 0.8, h: 1.0, d: 1.2 };
};
B.nuvem = function (P) {
  const g = grp(); const c = P.cor ? hexOf(P.cor, "#ffffff") : "#ffffff";
  for (const [x, y, r] of [[0, 0, 1.4], [1.4, -0.2, 1.1], [-1.4, -0.25, 1.0], [0.6, 0.7, 1.0], [-0.5, 0.5, 0.9]]) { const m = sp(g, r, c, x, y, 0, { seg: 14, seg2: 10 }); m.scale.z = 0.6; }
  return { g, w: 5, h: 2.4, d: 2, tick: (el, t) => { g.position.x = Math.sin(t * 0.3) * 0.25; } };
};
B.sol = function (P) {
  const g = grp(); sp(g, 1.1, "#ffd54a", 0, 0, 0, { em: "#ffb300" }); const ring = new THREE.Mesh(new THREE.RingGeometry(1.4, 1.75, 40), new THREE.MeshBasicMaterial({ color: 0xffe28a, transparent: true, opacity: 0.45, side: THREE.DoubleSide })); g.add(ring);
  return { g, w: 3.6, h: 3.6, d: 1, tick: (el, t) => { ring.scale.setScalar(1 + Math.sin(t * 2) * 0.05); } };
};
B.raio = function (P) {
  const g = grp(); const pts = [[0.9, 8], [-0.6, 5.6], [0.7, 4.5], [-0.8, 2.2], [0.1, 0.8], [-0.2, 0]];
  const sh = new THREE.Shape(); sh.moveTo(pts[0][0], pts[0][1]); pts.slice(1).forEach((p) => sh.lineTo(p[0], p[1])); pts.slice().reverse().forEach((p) => sh.lineTo(p[0] + 0.45, p[1]));
  const m = new THREE.Mesh(new THREE.ShapeGeometry(sh), new THREE.MeshBasicMaterial({ color: 0xfff6a8, side: THREE.DoubleSide })); g.add(m);
  return { g, w: 2, h: 8, d: 0.4, tick: (el, t, tl) => { m.visible = tl >= 0 && ((tl * 12) % 4) < 2.3 && tl < 1.0; }, flashy: true };
};
B.chuva = function (P) { return { g: grp(), w: 0.1, h: 0.1, d: 0.1, rain: true }; };

// ---- objetos ----
B.bola = function (P) {
  const g = grp(); const m = new THREE.Mesh(new THREE.SphereGeometry(1.0, 28, 20), new THREE.MeshLambertMaterial({ map: ballTexAlias() })); m.position.y = 1.0; g.add(m);
  return { g, w: 2.1, h: 2.1, d: 2.1, tick: (el, t) => { m.rotation.y = t * 0.8; m.rotation.z = Math.sin(t * 1.3) * 0.2; } };
};
function ballTexAlias() { return ZACK._h.ballTex(); }
B.balao = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#d93a3a"); const m = sp(g, 1.0, c, 0, 3.2, 0); m.scale.y = 1.2; cy(g, 0.03, 0.03, 2.1, "#dddddd", 0, 0.2, 0); cy(g, 0.12, 0.2, 0.25, c, 0, 1.9, 0);
  return { g, w: 2.1, h: 4.6, d: 2, tick: (el, t) => { g.rotation.z = Math.sin(t * 1.6) * 0.06; } };
};
B.caixa = function (P) { const g = grp(); const c = hexOf(P.cor, "#c89a5b"); bx(g, 1.8, 1.6, 1.8, c, 0, 0, 0); bx(g, 1.82, 0.14, 0.5, shade(c, 0.8), 0, 1.5, 0, { edge: false }); return { g, w: 1.9, h: 1.7, d: 1.9 }; };
B.lampada = function (P) {
  const g = grp(); cy(g, 0.03, 0.03, 1.4, "#333", 0, 0.5, 0); const b = sp(g, 0.42, "#fff2a8", 0, 0.3, 0, { em: "#ffd95a" });
  const glow = new THREE.Mesh(new THREE.SphereGeometry(1.5, 16, 12), new THREE.MeshBasicMaterial({ color: 0xfff0a0, transparent: true, opacity: 0.16 })); glow.position.y = 0.3; g.add(glow);
  return { g, w: 1, h: 2, d: 1, tick: (el, t) => { glow.scale.setScalar(1 + Math.sin(t * 7) * 0.04); } };
};
B.seta = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#e53935"); const inner = grp(g, 0, 1.4, 0);
  cy(inner, 0.28, 0.28, 1.4, c, 0, -0.9, 0, { em: shade(c, 0.35) }); const cone = new THREE.Mesh(new THREE.ConeGeometry(0.75, 1.2, 4), mat(c, { em: shade(c, 0.35) })); cone.position.y = -0.9 - 0.6; cone.rotation.y = Math.PI / 4; cone.rotation.x = Math.PI; cone.position.y = -1.0; inner.add(cone);
  inner.position.y = 0; inner.rotation.z = P.dir === "cima" ? Math.PI : (P.dir === "esq" ? -Math.PI / 2 : (P.dir === "dir" ? Math.PI / 2 : 0)); inner.position.y = 1.4;
  return { g, w: 1.6, h: 3, d: 1, tick: (el, t) => { const k = 1 + Math.sin(t * 5) * 0.1; g.scale.setScalar(k); } };
};
B.gelo = function (P) { const g = grp(); const W = P.largura || 7; bx(g, W, 0.9, 4.4, "#bfe9fa", 0, 0, 0, { op: 0.85 }); bx(g, W * 0.7, 0.5, 3.4, "#e9f9ff", 0, 0.9, 0, { op: 0.9 }); return { g, w: W, h: 1.4, d: 4.4 }; };
B.movel = function (P) { const g = grp(); const c = hexOf(P.cor, "#8a5a2b"); bx(g, 2.6, 0.2, 1.4, c, 0, 1.0, 0); for (const x of [-1.1, 1.1]) for (const z of [-0.5, 0.5]) bx(g, 0.15, 1.0, 0.15, shade(c, 0.8), x, 0, z); return { g, w: 2.8, h: 1.2, d: 1.5 }; };
B.barco = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#e8e8ea");
  const hull = new THREE.Mesh(new THREE.CylinderGeometry(2.4, 1.6, 5.2, 20, 1, false, 0, Math.PI), mat(hexOf(P.cor2, "#d93a3a"))); hull.rotation.set(Math.PI / 2, 0, Math.PI / 2); hull.scale.set(1, 1, 0.5); hull.position.set(0, 0.4, 0);
  const hh = new THREE.Mesh(new THREE.BoxGeometry(5.2, 1.3, 2.9), mat(hexOf(P.cor2, "#d93a3a"))); hh.position.set(0, 0.55, 0); edge(hh); g.add(hh);
  bx(g, 2.2, 1.5, 2.0, c, -0.4, 1.2, 0); bx(g, 1.6, 0.55, 2.02, "#bfe3f5", -0.4, 1.9, 0, { edge: false }); cy(g, 0.08, 0.08, 2.4, "#555", 1.4, 1.2, 0);
  return { g, w: 5.4, h: 3.8, d: 3, floats: true, tick: (el, t) => { g.rotation.z = Math.sin(t * 1.2) * 0.04; g.position.y += Math.sin(t * 1.5) * 0.02; } };
};
B.navio = function (P) {
  const g = grp(); const hc = hexOf(P.cor, "#2d3b55");
  bx(g, 15, 2.4, 4.2, hc, 0, 0, 0); bx(g, 3, 0.25, 4.3, "#d93a3a", -6.5, 1.2, 0);
  const wedge = new THREE.Mesh(new THREE.CylinderGeometry(2.1, 2.1, 2.4, 3), mat(hc)); wedge.rotation.set(Math.PI / 2, 0, -Math.PI / 2); wedge.scale.set(1, 1, 1); wedge.position.set(8.5, 1.2, 0); g.add(wedge);
  bx(g, 3.0, 4.6, 3.6, "#f1f1ee", -5.3, 2.4, 0); bx(g, 3.1, 0.9, 3.62, "#bfe3f5", -5.3, 5.6, 0, { edge: false }); cy(g, 0.35, 0.35, 1.6, "#d93a3a", -6.2, 7.0, 0);
  const pal = ["#d93a3a", "#2f6fd6", "#f2c230", "#3fa34d", "#f08a24"]; let k = 0;
  for (let i = 0; i < 4; i++) for (let r = 0; r < 3; r++) bx(g, 2.2, 1.5, 3.6, pal[(i + r * 2) % pal.length], -2.6 + i * 2.35, 2.4 + r * 1.52, 0);
  return { g, w: 15.5, h: 8.5, d: 4.4, floats: true, tick: (el, t) => { g.rotation.z = Math.sin(t * 0.9) * 0.015; } };
};
B.aviao = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#f1f1ee"); const f = new THREE.Mesh(new THREE.CylinderGeometry(0.8, 0.55, 6.5, 18), mat(c)); f.rotation.z = Math.PI / 2; f.position.y = 1; g.add(f);
  sp(g, 0.8, c, 3.2, 1, 0); bx(g, 1.4, 0.2, 7.2, "#c9ccd2", 0.3, 0.9, 0); bx(g, 0.2, 1.7, 0.2 + 0.1, "#d93a3a", -3.0, 1.5, 0); bx(g, 0.9, 0.12, 2.6, "#c9ccd2", -3.0, 1.2, 0);
  return { g, w: 7, h: 2.6, d: 7, tick: (el, t) => { g.rotation.z = Math.sin(t * 1.5) * 0.03; } };
};


// ---- camada: faixa de solo no corte (areia, argila, rocha, cascalho, aquifero) ----
const MAT_CAMADA = { areia: ["#e6d39a", "#c7ae6c"], argila: ["#a35f3c", "#6f3f26"], rocha: ["#8f949b", "#5b5f66"], cascalho: ["#a9a59c", "#6e695f"], aquifero: ["#d8cb90", "#2e9bd6"], terra: ["#6b4426", "#4a2c16"] };
B.camada = function (P) {
  const g = grp(); const W = P.largura || 44, T = P.profundidade || 1.5; const m = P.material || "areia"; const pal = MAT_CAMADA[m] || MAT_CAMADA.areia;
  const tex0 = canvasTex("camada_" + m, 1024, 160, (c, w, h) => {
    c.fillStyle = pal[0]; c.fillRect(0, 0, w, h); const r = rng(m.length * 13 + 7);
    if (m === "aquifero") { const gr = c.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, "#3aa6e0"); gr.addColorStop(1, "#1f7fc0"); c.fillStyle = gr; c.fillRect(0, 0, w, h);
      for (let i = 0; i < 230; i++) { c.fillStyle = r() < 0.55 ? "rgba(231,214,150,0.9)" : "rgba(255,255,255,0.45)"; const rr = 2 + r() * 4; c.beginPath(); c.arc(r() * w, r() * h, rr, 0, 7); c.fill(); } }
    else if (m === "argila") { for (let i = 0; i < 90; i++) { c.strokeStyle = "rgba(60,30,15,0.35)"; c.lineWidth = 2 + r() * 2; c.beginPath(); const x = r() * w, y = r() * h; c.moveTo(x, y); c.lineTo(x + (r() - 0.5) * 120, y + (r() - 0.5) * 20); c.stroke(); } }
    else if (m === "rocha") { for (let i = 0; i < 46; i++) { const x = r() * w, y = r() * h, rr = 18 + r() * 30; c.fillStyle = "rgba(" + (95 + r() * 60 | 0) + "," + (100 + r() * 60 | 0) + "," + (108 + r() * 60 | 0) + ",0.9)"; c.strokeStyle = "rgba(0,0,0,0.4)"; c.lineWidth = 3; c.beginPath(); c.ellipse(x, y, rr, rr * 0.7, r() * 3, 0, 7); c.fill(); c.stroke(); } }
    else { for (let i = 0; i < 520; i++) { c.fillStyle = r() < 0.5 ? "rgba(0,0,0,0.14)" : "rgba(255,255,255,0.22)"; const rr = 1.5 + r() * (m === "cascalho" ? 9 : 3.5); c.beginPath(); c.arc(r() * w, r() * h, rr, 0, 7); c.fill(); } }
    c.fillStyle = "rgba(0,0,0,0.38)"; c.fillRect(0, 0, w, 7); c.fillRect(0, h - 7, w, 7);
  }, true);
  const tex = tex0.clone(); tex.needsUpdate = true; tex.repeat.set(W / 11, 1); tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(W, T), new THREE.MeshBasicMaterial({ map: tex })); g.add(mesh);
  return { g, w: W, h: T, d: 0.1, layer: true, tick: (el, t) => { if (m === "aquifero") tex.offset.x = (t * 0.02) % 1; } };
};

// ---- poco: furo/revestimento vertical visto em corte, com tela, selo de vedacao e coluna d'agua ----
B.poco = function (P) {
  const g = grp(); const D = P.profundidade || 6.2, Wc = 1.5, top = 0.9; const cas = hexOf(P.cor, "#aab1ba");
  const furo = !!P.furo; const H = D + top;
  let fill;
  if (furo) {
    bx(g, 0.9, D, 0.5, "#22130a", 0, -D, 0, { edge: false });
    for (const sg of [-1, 1]) bx(g, 0.16, D, 0.55, "#5b3a22", sg * 0.55, -D, 0, { edge: false });
    fill = bx(g, 0.84, 1, 0.55, "#d9c58a", 0, -D + 0.02, 0.01, { edge: false });
  } else {
    bx(g, Wc - 0.12, H, 0.06, "#1d232b", 0, -D, -0.4, { edge: false });
    for (const sg of [-1, 1]) bx(g, 0.11, H, 0.9, shade(cas, 0.82), sg * (Wc / 2 - 0.05), -D, 0);
    fill = bx(g, Wc - 0.22, 1, 0.72, "#38a9e8", 0, -D + 0.05, 0, { op: 0.88, edge: false });
    bx(g, Wc, H, 0.9, cas, 0, -D, 0, { op: 0.26 });
    bx(g, Wc + 0.28, 0.2, 1.1, shade(cas, 0.7), 0, top - 0.1, 0);
    if (P.tela) { bx(g, Wc + 0.12, 1.7, 0.96, "#e0a52a", 0, -D, 0, { op: 0.35, edge: false }); for (let k = 0; k < 8; k++) bx(g, Wc + 0.04, 0.05, 0.94, "#59626e", 0, -D + 0.14 + k * 0.2, 0, { edge: false }); }
    if (P.vedacao) { bx(g, Wc + 0.9, 1.5, 1.5, "#d8d4c8", 0, -1.4, -0.1, { op: 0.9 }); bx(g, Wc + 1.4, 0.22, 1.8, "#bdb8ac", 0, 0, -0.1); }
  }
  const target = P.cheio >= 0 ? P.cheio : 0;
  return { g, w: Wc + (P.vedacao ? 2 : 0.6), h: top, d: 1, pit: null, tick: (el, t, tl) => {
    const a = el.anim, dd = Math.max(0.2, el.dur); let lv;
    if (a === "enche" || a === "sobe") lv = lerp(0.04, a === "sobe" && target < 0.05 ? 1 : (target || 1), easeInOut(tl / dd));
    else if (a === "cede" && furo) lv = lerp(0, target || 0.4, easeOut(tl / dd));
    else if (a === "esvazia") lv = lerp(target || 1, 0.02, easeInOut(tl / dd));
    else lv = target;
    const hh = Math.max(0.001, lv * (H - 0.2)); fill.scale.y = hh; fill.position.y = -D + 0.05 + hh / 2; fill.visible = lv > 0.01;
    if (!furo && lv > 0.01) fill.material.opacity = 0.88; } };
};

// ---- sonda: perfuratriz com haste giratoria que desce no solo e abre o furo ----
B.sonda = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#e0a52a"); const D = P.profundidade || 6.2; const s = P.lado === "esq" ? -1 : 1; const mx = s * 3.0, mastTop = 8.2;
  bx(g, 6.4, 0.9, 2.4, "#34363c", 0, 0.5, 0); rodas(g, [-2.3, -0.4, 2.0], 0.5, 1.15, 0.5, 0.45);
  bx(g, 1.6, 1.5, 2.2, c, -s * 2.4, 1.4, 0); bx(g, 0.95, 0.75, 2.22, "#bfe3f5", -s * 2.4, 1.95, 0, { edge: false });
  bx(g, 3.4, 1.0, 2.2, shade(c, 0.9), s * 0.2, 1.4, 0);
  for (const dz of [-0.55, 0.55]) bx(g, 0.28, mastTop, 0.28, "#5d636d", mx, 1.0, dz);
  for (let y = 1.8; y < mastTop; y += 1.5) bx(g, 0.28, 0.2, 1.4, "#5d636d", mx, y, 0, { edge: false });
  bx(g, 1.2, 0.5, 1.5, "#2c2f35", mx, mastTop, 0);
  const hole = bx(g, 0.78, 1, 0.45, "#1f1209", mx, 0, -0.15, { edge: false });
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 1, 12), mat("#9aa1aa")); rod.position.x = mx; g.add(rod);
  const bit = new THREE.Mesh(new THREE.ConeGeometry(0.34, 0.7, 12), mat("#3b3f46")); bit.rotation.x = Math.PI; g.add(bit);
  const rings = []; for (let k = 0; k < 16; k++) { const r = new THREE.Mesh(new THREE.CylinderGeometry(0.215, 0.215, 0.1, 12), mat("#2b2e34")); rings.push(r); g.add(r); }
  const dust = []; for (let k = 0; k < 7; k++) { const d = sp(g, 0.17, "#8a5c36", mx, 0.2, 0.3, { seg: 8, seg2: 6 }); dust.push(d); }
  return { g, w: 6.6, h: mastTop + 0.6, d: 2.4, rodOff: mx, tick: (el, t, tl) => {
    const a = el.anim; const k = clamp(tl / Math.max(0.3, el.dur));
    const prog = (a === "desce" || a === "trabalha") ? easeInOut(k) : (a === "sobe" ? 1 - easeInOut(k) : 1);
    const bitY = -D * prog, top = mastTop - 0.1; const L = Math.max(0.2, top - bitY);
    rod.scale.y = L; rod.position.y = (top + bitY) / 2; bit.position.set(mx, bitY - 0.3, 0);
    hole.scale.y = Math.max(0.001, D * prog); hole.position.y = -D * prog / 2; hole.visible = prog > 0.01;
    const drilling = (a === "desce" || a === "trabalha") && tl >= 0 && k < 1;
    rings.forEach((r, i) => { const y = top - ((i * 0.9 + (drilling ? t * 2.6 : 0)) % Math.max(1, L)); r.position.set(mx, y, 0); r.visible = y > bitY + 0.1; });
    dust.forEach((d, i) => { d.visible = drilling; const ph = (t * 3 + i * 0.37) % 1; d.position.set(mx + (i % 2 ? 1 : -1) * (0.3 + ph * 1.1), 0.15 + Math.sin(ph * Math.PI) * (0.9 + (i % 3) * 0.25), 0.4); }); } };
};

// ---- bomba d'agua ----
B.bomba = function (P) {
  const g = grp(); const c = hexOf(P.cor, "#d93a3a");
  bx(g, 1.5, 0.3, 1.2, "#3a3d44", 0, 0, 0); cy(g, 0.55, 0.55, 1.0, c, -0.2, 0.3, 0, { edge: true }); sp(g, 0.55, c, -0.2, 1.3, 0, { t1: Math.PI / 2 });
  bx(g, 0.5, 0.45, 0.5, "#2b2e34", 0.7, 0.3, 0); cy(g, 0.18, 0.18, 1.1, "#9aa1aa", 0.7, 0.75, 0); bx(g, 1.2, 0.3, 0.3, "#9aa1aa", 0.1, 1.9, 0);
  return { g, w: 2.0, h: 2.2, d: 1.2, tick: (el, t) => { g.position.x = Math.sin(t * 60) * 0.012; } };
};

// ---- fonte: jato d'agua em arco (gotas deterministicas) ----
B.fonte = function (P) {
  const g = grp(); const N = 44; const dr = [];
  for (let i = 0; i < N; i++) dr.push(sp(g, 0.085 + (i % 3) * 0.015, i % 4 ? "#6fcaf5" : "#d6f1ff", 0, 0, 0.0, { seg: 8, seg2: 6 }));
  const pool = bx(g, 1.8, 0.1, 1.2, "#5fc0ee", 0, 0, 0, { op: 0.7, edge: false });
  return { g, w: 3, h: 3, d: 1, tick: (el, t, tl) => {
    const on = tl >= 0; pool.visible = on; const Tf = 1.15;
    dr.forEach((d, i) => { d.visible = on; const tau = (((t * 0.9) + i / N) % 1) * Tf; const vx = ((i * 7) % 5 - 2) * 0.28, vy = 6.2 + (i % 3) * 0.25; d.position.set(vx * tau, Math.max(0, vy * tau - 4.9 * tau * tau), ((i % 3) - 1) * 0.12); });
  } };
};

// ------------------------------------------------------------------------------------------------ cena (diorama)
const LEVEL_Y = { ceu: 10.5, alto: 6.6, solo: 0, raso: -2.3, medio: -3.7, fundo: -5.3 };
const SLOT = { esq: -0.74, centro_esq: -0.37, centro: 0, centro_dir: 0.37, dir: 0.74 };
const LANE_Z = { casa: -5.2, predio: -5.6, arvore: -6.4, poste: -3.2, cerca: -7.5, nuvem: -16, sol: -34, aviao: -10, balao: -9, raio: -12, navio: -7, barco: -4.2,
  pessoa: -0.7, carro: -2.1, caminhao: -2.2, escavadeira: -2.4, guindaste: -2.5, container: -1.8, piscina: -2.0, tanque: -1.8, bola: -1.0, seta: 1.2, caixa: -1.2,
  escotilha: -0.2, escada: 0.2, lampada: 0.4, gelo: -2.0, sonda: 0.25, poco: 0.2, camada: 0.03, bomba: -0.4, fonte: 0.1 };
const NOCOLLIDE = new Set(["camada", "poco", "fonte", "bomba", "coluna", "laje", "bola", "agua", "buraco", "monte_terra", "nuvem", "sol", "chuva", "seta", "raio", "lampada", "balao", "escada", "escotilha", "aviao", "cerca", "poste"]);
const ENTRADAS = new Set(["aparece", "entra_esq", "entra_dir", "cai", "sobe", "desce", "cresce"]);
const NOSHADOW = new Set(["camada", "poco", "fonte", "agua", "buraco", "monte_terra", "nuvem", "sol", "raio", "chuva", "seta", "balao", "aviao", "lampada", "escada", "navio", "barco", "gelo", "cerca"]);

const ZSPEC = { loaded: false };

function buildScene(S, i) {
  const SP = ZSPEC.spec, W = SP.W, H = SP.H, port = H > W;
  const aspect = W / H; const viewW = port ? 13 : 26;
  const cl = CLIMA[S.clima] || CLIMA.dia; const root = new THREE.Group(); const rnd = rng(1000 + i * 17);
  const sc = { i, S, root, els: [], viewW, port, aspect, cl, rain: Math.max(cl.rain, S.elementos.some((e) => e.tipo === "chuva") ? 1 : 0), pits: [], flashes: [] };
  const cut = !!S.corte && S.cenario !== "interior";
  // ---- chao / backdrop
  buildBackdrop(sc, S, cut, rnd);
  // ---- elementos
  const items = [];
  for (const e of S.elementos) {
    const mk = B[e.tipo]; if (!mk) continue;
    const o = mk(e); const s = e.escala || 1;
    const under = e.nivel === "raso" || e.nivel === "medio" || e.nivel === "fundo";
    const item = { e, o, tipo: e.tipo, anim: e.anim || "", dur: e.dur || 1, t: e.t, sc: s, under, side: e.lado === "esq" ? -1 : 1, w: (o.cw || o.w || 2) * s };
    items.push(item);
  }
  // poco/fonte/bomba sem "pos" ficam alinhados com a haste da sonda (ou com o poco) da cena
  const semPos = items.filter((x) => !x.e.pos && ["poco", "fonte", "bomba"].includes(x.tipo));
  const sonda = items.find((x) => x.tipo === "sonda"); const pocoRef = items.find((x) => x.tipo === "poco" && x.e.pos);
  // posicoes livres
  const used = new Set(items.filter((x) => x.e.pos).map((x) => x.e.pos + x.tipo));
  const order = ["centro", "centro_dir", "centro_esq", "dir", "esq"];
  for (const it of items) if (!it.e.pos && !semPos.includes(it)) { it.e.pos = order.find((p) => !items.some((o) => o !== it && o.e.pos === p && laneKey(o) === laneKey(it))) || "centro"; }
  for (const it of items) it.x = it.e.pos ? SLOT[it.e.pos] * viewW * 0.5 : 0;
  // sonda empurrada pela anti-colisao leva a haste junto: o alinhamento e feito depois (abaixo)
  // anti-colisao por faixa
  const lanes = {};
  for (const it of items) if (!NOCOLLIDE.has(it.tipo)) (lanes[laneKey(it)] = lanes[laneKey(it)] || []).push(it);
  const lim = viewW * 0.5 + 1.5;
  for (const k in lanes) {
    const L = lanes[k].sort((a, b) => a.x - b.x);
    for (let n = 0; n < 40; n++) { let moved = false;
      for (let q = 1; q < L.length; q++) { const a = L[q - 1], b = L[q]; const need = (a.w + b.w) / 2 * 0.92; const gap = b.x - a.x;
        if (gap < need) { const d = (need - gap) / 2; a.x -= d; b.x += d; moved = true; } }
      if (!moved) break; }
    const tot = L.reduce((m, a) => m + a.w, 0); const span = lim * 2;
    if (tot > span * 1.02) { const f = span / tot; for (const it of L) { it.sc *= f; it.w *= f; it.x *= f; } }
    for (const it of L) it.x = clamp(it.x, -lim, lim);
  }
  // alinhamento final (depois da anti-colisao, que pode mover a sonda)
  const baseX = sonda ? sonda.x + (sonda.o.rodOff || 0) * sonda.sc : (pocoRef ? pocoRef.x : 0);
  for (const it of semPos) it.x = baseX + (it.tipo === "bomba" ? 1.9 * it.sc : 0);
  // monta
  let ymin = 0, ymax = 4;
  for (const it of items) {
    const { e, o } = it; const holder = new THREE.Group(); const inner = new THREE.Group(); holder.add(inner); inner.add(o.g);
    const baseY = LEVEL_Y[e.nivel] != null ? LEVEL_Y[e.nivel] : 0;
    let z = LANE_Z[e.tipo] != null ? LANE_Z[e.tipo] : -1.6;
    if (it.under && !["camada", "poco"].includes(e.tipo)) z = 0.14 + ((o.d || 2) * it.sc) / 2;
    if (e.tipo === "agua") z = it.under ? 0.2 : 1.1;
    if (e.tipo === "buraco") z = 0;
    let by = baseY; if (e.tipo === "agua") by = baseY;
    if (e.tipo === "fonte" || e.tipo === "bomba") { const pz = items.find((x) => x.tipo === "poco"); if (pz && e.tipo === "fonte" && !e.pos_fixa) by = 0.95 * pz.sc; }
    if (e.tipo === "casa" && e.nivel !== "solo") by = baseY;
    const eb = { x: it.x, y: by, z };
    holder.position.set(eb.x, eb.y, eb.z); inner.scale.setScalar(it.sc);
    let ry = 0;
    if (e.tipo === "pessoa") ry = e.lado === "esq" ? -0.75 : (e.lado === "dir" ? 0.75 : (it.x < -1 ? 0.32 : (it.x > 1 ? -0.32 : 0)));
    if (e.tipo === "guindaste" || e.tipo === "carro" || e.tipo === "caminhao" || e.tipo === "escavadeira" || e.tipo === "barco" || e.tipo === "navio") ry = e.lado === "esq" ? Math.PI : 0;
    if (e.tipo === "guindaste") ry = 0;
    it.ry = ry; inner.rotation.y = ry;
    if (e.tipo === "pessoa") it.o.st.root.rotation.y = 0;
    // sombra
    if (!NOSHADOW.has(e.tipo) && !it.under && baseY === 0) { const sh = new THREE.Mesh(new THREE.CircleGeometry(1, 24), new THREE.MeshBasicMaterial({ color: 0x0b1a0b, transparent: true, opacity: 0.22 }));
      sh.rotation.x = -Math.PI / 2; sh.position.y = 0.04; sh.scale.set(Math.max(0.8, (o.w || 2) * 0.55), Math.max(0.5, (o.d || 2) * 0.4), 1); inner.add(sh); }
    if (e.tipo === "buraco") { sc.pits.push({ it, o }); }
    if (e.tipo === "raio") { sc.flashes.push(it); }
    root.add(holder);
    Object.assign(it, { holder, inner, base: eb });
    it.obj = o; it.halo = null; it.crack = null;
    if (e.anim === "racha" || e.anim === "cede") addCrack(it);
    if (e.anim === "destaca" && e.tipo !== "seta") addHalo(it);
    sc.els.push(it);
    const top = by + (o.h || 2) * it.sc; ymax = Math.max(ymax, e.tipo === "nuvem" || e.tipo === "sol" ? 4 : top + (e.tipo === "guindaste" ? 0 : 0)); ymin = Math.min(ymin, by - 0.5);
    if (e.tipo === "buraco") ymin = Math.min(ymin, -(o.pit.D) - 0.5);
    if (e.tipo === "poco") { ymin = Math.min(ymin, -(e.profundidade || 6.2) * it.sc - 0.6); ymax = Math.max(ymax, 2.2); }
    if (e.tipo === "sonda") { ymin = Math.min(ymin, -(e.profundidade || 6.2) - 0.6); ymax = Math.max(ymax, 9 * it.sc); }
    if (e.tipo === "camada") { ymin = Math.min(ymin, by - (e.profundidade || 1.5) * it.sc / 2 - 0.3); }
    if (e.tipo === "pessoa" || e.tipo === "casa" || e.tipo === "predio") ymax = Math.max(ymax, top);
  }
  buildPits(sc, root, cut);
  // enquadramento
  if (cut) ymin = Math.min(ymin, -3.5);
  let xmin = 1e9, xmax = -1e9;
  for (const it of items) { if (["nuvem", "sol", "chuva", "agua", "cerca", "monte_terra", "raio", "buraco", "camada"].includes(it.tipo)) continue; xmin = Math.min(xmin, it.x - it.w / 2); xmax = Math.max(xmax, it.x + it.w / 2); }
  if (xmin > xmax) { xmin = -viewW / 2; xmax = viewW / 2; }
  const ext = (ymax - ymin) + 3.2; const viewH0 = viewW / aspect;
  const factor = clamp(Math.max(ext / (viewH0 * 0.80), (xmax - xmin + 2.2) / (viewW * 0.96)), 0.5, 3);
  let cyy = (ymin + ymax) / 2; cyy = clamp(cyy, -5.5, 6); if (!cut) cyy = Math.max(cyy, ymax * 0.32);
  const cxx = clamp((xmin + xmax) / 2, -viewW * 0.3, viewW * 0.3);
  const foco = S.foco_pos ? SLOT[S.foco_pos] * viewW * 0.5 * 0.45 : 0;
  sc.cam = { cx: foco + cxx, cy: cyy, f: factor };
  root.visible = false; ZSPEC.scene3d.add(root);
  return sc;
}
function laneKey(it) { return (it.under ? "u" : "a") + "_" + (it.tipo === "pessoa" ? "p" : (["casa", "predio", "arvore", "navio"].includes(it.tipo) ? "b" : "m")); }

function addHalo(it) {
  const o = it.o; const r = Math.max(o.w || 2, o.h || 2) * 0.62;
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 20, 14), new THREE.MeshBasicMaterial({ color: 0xffe066, transparent: true, opacity: 0.0, depthWrite: false }));
  m.position.y = (o.h || 2) / 2; m.scale.z = 0.5; it.inner.add(m); it.halo = m;
}
function addCrack(it) {
  const o = it.o; const W = (o.w || 4), Hh = (o.h || 2); const g = new THREE.Group(); const r = rng(31); const z = (o.d || 2) / 2 + 0.06;
  const mt = new THREE.MeshBasicMaterial({ color: 0x151515 });
  const branches = [[0, Hh * 0.95, 0.5], [0, Hh * 0.6, -0.4], [0, Hh * 0.3, 0.3]];
  for (const [x0, y0, dir] of branches) { let x = x0 + (r() - 0.5) * W * 0.3, y = y0; for (let k = 0; k < 6; k++) { const dx = dir * (0.25 + r() * 0.5) * (W / 8), dy = -(0.15 + r() * 0.25) * Hh * 0.5;
      const len = Math.hypot(dx, dy); const seg = new THREE.Mesh(new THREE.BoxGeometry(len, 0.09, 0.04), mt); seg.position.set(x + dx / 2, y + dy / 2, z); seg.rotation.z = Math.atan2(dy, dx); g.add(seg); x += dx; y += dy; } }
  g.visible = false; it.inner.add(g); it.crack = g;
}
function buildPits(sc, root, cut) {
  for (const { it, o } of sc.pits) {
    const { W, D, estado } = o.pit; const x = it.base.x; const s = it.sc; const w = W * s, d = D * s;
    if (!cut) continue;
    if (estado === "fechado") {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshBasicMaterial({ color: 0x8a5a34, transparent: true, opacity: 0.9 }));
      m.position.set(x, -d / 2 - 0.02, 0.04); root.add(m);
    } else {
      const tx = canvasTex("pit", 256, 256, (c, a, b) => { const gr = c.createLinearGradient(0, 0, 0, b); gr.addColorStop(0, "#5a3820"); gr.addColorStop(1, "#2a190d"); c.fillStyle = gr; c.fillRect(0, 0, a, b);
        const gx = c.createLinearGradient(0, 0, a, 0); gx.addColorStop(0, "rgba(0,0,0,.45)"); gx.addColorStop(0.1, "rgba(0,0,0,0)"); gx.addColorStop(0.9, "rgba(0,0,0,0)"); gx.addColorStop(1, "rgba(0,0,0,.45)"); c.fillStyle = gx; c.fillRect(0, 0, a, b); });
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d + 0.5), new THREE.MeshBasicMaterial({ map: tx })); m.position.set(x, -d / 2 + 0.22, 0.05); root.add(m);
      const top = new THREE.Mesh(new THREE.PlaneGeometry(w, 4.2), new THREE.MeshBasicMaterial({ color: 0x3b2314 })); top.rotation.x = -Math.PI / 2; top.position.set(x, 0.06, -2.1); root.add(top);
      for (const sgn of [-1, 1]) { const lip = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.3, 4.3), mat("#4f9a45")); lip.position.set(x + sgn * (w / 2 + 0.05), 0.0, -2.1); root.add(lip); }
    }
  }
}

function buildBackdrop(sc, S, cut, rnd) {
  const cl = sc.cl, root = sc.root, cen = S.cenario, night = S.clima === "noite";
  const g = (c) => new THREE.MeshLambertMaterial({ color: c });
  const grass = cl.grass;
  const hills = (cols, z, n, hmin, hmax) => { for (let k = 0; k < n; k++) { const m = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 14, 0, Math.PI * 2, 0, Math.PI / 2), g(cols[k % cols.length]));
      const wdt = 14 + rnd() * 20; m.scale.set(wdt, hmin + rnd() * (hmax - hmin), 10); m.position.set((rnd() - 0.5) * 90, 0, z - rnd() * 12); root.add(m); } };
  if (cen === "interior") {
    const wall = canvasTex("wall_i", 512, 512, (c, w, h) => { c.fillStyle = "#e9dfcf"; c.fillRect(0, 0, w, h); c.fillStyle = "#b99467"; c.fillRect(0, h * 0.62, w, h * 0.38); c.fillStyle = "rgba(0,0,0,.08)"; c.fillRect(0, h * 0.62, w, 8); }, true);
    const back = new THREE.Mesh(new THREE.PlaneGeometry(90, 36), new THREE.MeshLambertMaterial({ map: wall })); back.position.set(0, 14, -9); wall.repeat.set(10, 2.4); root.add(back);
    const fl = planksTex(); fl.repeat.set(24, 12); const floor = new THREE.Mesh(new THREE.PlaneGeometry(90, 60), new THREE.MeshLambertMaterial({ map: fl })); floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0, -9 + 30); root.add(floor);
    return;
  }
  // plano do chao
  const gcol = cen === "praia" ? (night ? "#8a8466" : "#ead9a6") : (cen === "cidade" ? "#8f959c" : (cen === "rua" ? "#7fb665" : grass));
  const tex = cut && cen !== "praia" ? null : null;
  const zNear = cut ? -10 : 70, zFar = -80; const gnd = new THREE.Mesh(new THREE.PlaneGeometry(260, zNear - zFar), g(gcol)); gnd.rotation.x = -Math.PI / 2; gnd.position.set(0, 0, (zNear + zFar) / 2); root.add(gnd);
  if (cut) {   // a fatia de bolo: bloco de chao com a face da frente cortada
    const SW = 70, SH = 22, SD = 10; const tp = cen === "praia" ? "areia" : "terra";
    const face = new THREE.Mesh(new THREE.PlaneGeometry(SW, SH), new THREE.MeshLambertMaterial({ map: strataTex(tp, SW, SH) })); face.position.set(0, -SH / 2, 0); root.add(face);
    const topc = cen === "praia" ? (night ? "#8a8466" : "#ead9a6") : (cen === "cidade" ? "#9aa0a8" : grass);
    const top = new THREE.Mesh(new THREE.PlaneGeometry(SW, SD), g(topc)); top.rotation.x = -Math.PI / 2; top.position.set(0, 0.0, -SD / 2); root.add(top);
    const lip = new THREE.Mesh(new THREE.BoxGeometry(SW, 0.25, 0.3), g(shade(topc, 0.88))); lip.position.set(0, -0.12, 0.12); root.add(lip);
    const under = new THREE.Mesh(new THREE.PlaneGeometry(SW + 40, 40), new THREE.MeshBasicMaterial({ color: 0x14161b })); under.position.set(0, -SH - 20, -0.1); root.add(under);
    const sideL = new THREE.Mesh(new THREE.PlaneGeometry(SD, SH), new THREE.MeshLambertMaterial({ color: shade("#8a5a34", 0.55) })); sideL.rotation.y = Math.PI / 2; sideL.position.set(-SW / 2, -SH / 2, -SD / 2); root.add(sideL);
    const sideR = sideL.clone(); sideR.rotation.y = -Math.PI / 2; sideR.position.x = SW / 2; root.add(sideR);
  }
  if (cen === "praia") {
    const sea = new THREE.Mesh(new THREE.PlaneGeometry(220, 60), new THREE.MeshLambertMaterial({ color: night ? "#143a6a" : "#2aa6d8" })); sea.rotation.x = -Math.PI / 2; sea.position.set(0, 0.03, -42); root.add(sea);
    const foam = new THREE.Mesh(new THREE.PlaneGeometry(220, 1.4), new THREE.MeshBasicMaterial({ color: 0xeaf8ff, transparent: true, opacity: 0.8 })); foam.rotation.x = -Math.PI / 2; foam.position.set(0, 0.05, -12.5); root.add(foam);
  }
  if (cen === "rua") {
    const road = new THREE.Mesh(new THREE.PlaneGeometry(220, 4.6), g("#4a4e55")); road.rotation.x = -Math.PI / 2; road.position.set(0, 0.03, -17); root.add(road);
    for (let k = -12; k < 12; k++) { const d = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 0.22), new THREE.MeshBasicMaterial({ color: 0xf2f2ee })); d.rotation.x = -Math.PI / 2; d.position.set(k * 4.4, 0.05, -17); root.add(d); }
  }
  if (cen === "cidade") {
    const cols = night ? ["#27304d", "#313c5e", "#222a44"] : ["#9fb0c4", "#b6c3d3", "#8aa0b8", "#c4cfdb"]; const r2 = rng(77);
    for (let k = 0; k < 30; k++) { const w = 6 + r2() * 6, h = 7 + r2() * 16; const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, 6), g(cols[k % cols.length])); m.position.set((k - 15) * 8.4 + (r2() - 0.5) * 2, h / 2, -70 - r2() * 10); root.add(m); }
  } else if (cen !== "praia") {
    hills(night ? ["#27573f", "#2f6a4a"] : [shade(grass, 0.92), shade(grass, 1.05), shade(grass, 0.8)], -48, 9, 4, cen === "campo" ? 14 : 8);
  }
  // nuvens e sol / lua / estrelas
  const nn = Math.round(5 * cl.nuv); const cc = cl.nuv > 1.4 ? "#c7ced6" : "#ffffff";
  for (let k = 0; k < nn; k++) { const o = B.nuvem({ cor: cl.nuv > 1.8 ? "#9aa4af" : cc }); o.g.position.set((rnd() - 0.5) * 70, 14 + rnd() * 16, -40 - rnd() * 10); o.g.scale.setScalar(2.4 + rnd() * 2.2); root.add(o.g); }
  if (night) {
    const pts = []; const r3 = rng(5); for (let k = 0; k < 260; k++) pts.push((r3() - 0.5) * 120, 8 + r3() * 40, -60);
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    root.add(new THREE.Points(geo, new THREE.PointsMaterial({ color: 0xffffff, size: 0.35, sizeAttenuation: true })));
    const moon = sp(root, 3, "#f3f0d8", 14, 24, -60, { em: "#d8d6b0" });
  } else if (S.clima === "dia" || S.clima === "entardecer") {
    const sun = sp(root, 3.4, S.clima === "dia" ? "#fff0a0" : "#ffcf7a", S.clima === "dia" ? -16 : 18, S.clima === "dia" ? 28 : 8, -62, { em: S.clima === "dia" ? "#ffe066" : "#ff9a3c" });
  }
  // chuva
  if (sc.rain) {
    const n = sc.rain > 1 ? 340 : 220; const arr = new Float32Array(n * 6); sc.rainSeed = Array.from({ length: n }, () => [rnd(), rnd(), rnd()]);
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(arr, 3));
    sc.rainGeo = geo; sc.rainMesh = new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: 0xd2e8ff, transparent: true, opacity: 0.6 })); sc.rainMesh.frustumCulled = false; root.add(sc.rainMesh);
  }
}

// ------------------------------------------------------------------------------------------------ animacao por elemento
function tickScene(sc, t) {
  const S = sc.S, local = t - S.t0; let shake = 0;
  for (const it of sc.els) {
    const trig = it.t == null ? S.t0 : it.t; const tl = t - trig; const a = (it.tipo === "guindaste" || it.tipo === "poco" || it.tipo === "sonda" || it.tipo === "fonte") ? "" : it.anim, d = it.dur, p = clamp(tl / d), o = it.o; const b = it.base;
    let vis = true, dx = 0, dy = 0, dz = 0, s = 1, sy = 1, rz = 0, ry = 0;
    if (ENTRADAS.has(a) && tl < 0) vis = false;
    const wv = sc.viewW;
    switch (a) {
      case "aparece": case "cresce": s = Math.max(0.001, easeOutBack(p)); break;
      case "entra_esq": dx = -(1 - easeOut(p)) * wv * 0.78; ry = (1 - easeOut(p)) * 0.0; break;
      case "entra_dir": dx = (1 - easeOut(p)) * wv * 0.78; break;
      case "cai": { const k = easeOutBounce(p); dy = (1 - k) * 15; if (p > 0.55 && p < 0.8) sy = 1 - 0.1 * Math.sin((p - 0.55) / 0.25 * Math.PI); } break;
      case "sobe": dy = -(1 - easeInOut(p)) * (3.4 + (o.h || 2) * it.sc * 0.55); break;
      case "desce": dy = (1 - easeInOut(p)) * 9; rz = Math.sin(local * 1.8) * 0.03 * (1 - p); break;
      case "afunda": dy = -easeInOut(p) * (3.0 + (o.h || 2) * it.sc * 0.35); break;
      case "flutua": dy = (tl >= 0 ? easeOut(p) * (it.tipo === "bola" ? 1.1 : 2.2) : 0) + Math.sin(local * 2.1) * 0.16 * (it.tipo === "bola" || tl >= 0 ? 1 : 0); break;
      case "treme": { const amp = tl < 0 ? 0 : (tl < d ? 1 : clamp(1 - (tl - d) * 1.4)); dx = Math.sin(local * 47) * 0.14 * amp; dy = Math.sin(local * 61) * 0.07 * amp; shake = Math.max(shake, amp); } break;
      case "balanca": { const amp = tl < 0 ? 0 : clamp(tl / 0.3); rz = Math.sin(local * 3.2) * 0.09 * amp; } break;
      case "gira": ry = tl > 0 ? tl * 2.4 : 0; break;
      case "cede": { const k = easeOut(p); sy = 1 - 0.2 * k; rz = 0.055 * k * (it.side || 1); } break;
      case "estoura": s = 1 + easeOut(p) * 0.8; vis = tl < d; break;
      case "pula": case "comemora": case "assusta": break;
      default: break;
    }
    if (it.tipo === "barco" || it.tipo === "navio") dy += Math.sin(local * 1.5) * 0.12;
    it.holder.position.set(b.x + dx, b.y + dy, b.z + dz); it.holder.visible = vis;
    it.inner.scale.set(it.sc * s, it.sc * s * sy, it.sc * s); it.inner.rotation.set(0, it.ry + ry, rz);
    if (it.crack) { const k = a === "racha" || a === "cede" ? clamp(tl / d) : 0; const kids = it.crack.children; it.crack.visible = k > 0; kids.forEach((m, i) => { m.visible = i < kids.length * k; }); }
    if (it.halo) { const act = tl >= 0 && tl < d + 0.8; it.halo.material.opacity = act ? 0.34 * Math.abs(Math.sin(tl * 5)) : 0; it.halo.scale.setScalar(1 + (act ? Math.sin(tl * 5) * 0.05 : 0)); }
    if (o.tick) o.tick(it, local, tl);
    if (it.tipo === "raio" && tl >= 0 && tl < 0.5) shake = Math.max(shake, 0.5);
  }
  sc.shake = shake;
}

function tickWeather(sc, t) {
  const S = sc.S, local = t - S.t0; const cl = sc.cl; let flash = 0;
  if (sc.rainGeo) {
    const arr = sc.rainGeo.attributes.position.array; const sd = sc.rainSeed; const wv = sc.viewW * 1.3, hh = 34; const spd = sc.rain > 1 ? 34 : 26, sl = sc.rain > 1 ? 0.22 : 0.1;
    for (let i = 0; i < sd.length; i++) { const x = (sd[i][0] - 0.5) * wv * 1.5 + sc.camX, y0 = sd[i][1] * hh; const y = ((y0 - local * spd * (0.85 + sd[i][2] * 0.3)) % hh + hh) % hh - 14 + sc.camY; const z = -6 + sd[i][2] * 9;
      const k = i * 6; arr[k] = x; arr[k + 1] = y; arr[k + 2] = z; arr[k + 3] = x - sl * 1.2; arr[k + 4] = y - 1.3; arr[k + 5] = z; }
    sc.rainGeo.attributes.position.needsUpdate = true;
  }
  if (S.clima === "tempestade") { for (const ft of [0.45, 1.7, 3.0, 4.4, 5.9, 7.1]) { const q = local - ft; if (q >= 0 && q < 0.3) flash = Math.max(flash, (q < 0.06 ? q / 0.06 : (q < 0.12 ? 1 - (q - 0.06) / 0.12 : (q > 0.16 && q < 0.2 ? 0.5 : 0))) * 0.55); } }
  for (const it of sc.flashes) { const tl = t - (it.t == null ? S.t0 : it.t); if (tl >= 0 && tl < 0.25) flash = Math.max(flash, 0.5 * (1 - tl / 0.25)); }
  return flash;
}

// ------------------------------------------------------------------------------------------------ principal
ZACK.ready = (async function main() {
  const SP = await (await fetch("./spec.json?" + Date.now())).json();
  ZSPEC.spec = SP; const W = SP.W, H = SP.H, port = H > W; ZACK.W = W; ZACK.H = H; ZACK.dur = SP.duracao;
  document.documentElement.style.setProperty("--W", W + "px"); document.documentElement.style.setProperty("--H", H + "px");
  const stage = document.getElementById("stage"); stage.style.width = W + "px"; stage.style.height = H + "px";
  const canvas = document.getElementById("gl"); canvas.width = W; canvas.height = H; canvas.style.width = W + "px"; canvas.style.height = H + "px";
  const skyEl = document.getElementById("sky"), worldEl = document.getElementById("world"), flashEl = document.getElementById("flash"), capEl = document.getElementById("cap"), ctaEl = document.getElementById("cta");
  if (document.fonts && document.fonts.load) { try { await document.fonts.load('700 40px "ZackCap"'); await document.fonts.ready; } catch (e) { /* segue com a fonte reserva */ } }
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.setClearColor(0x000000, 0);
  const scene3d = new THREE.Scene(); ZSPEC.scene3d = scene3d;
  const camera = new THREE.PerspectiveCamera(34, W / H, 0.5, 400);
  const hemi = new THREE.HemisphereLight(0xffffff, 0x99a4b0, 0.9); scene3d.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff4de, 0.8); sun.position.set(-14, 26, 20); scene3d.add(sun);
  // legendas
  const capSize = port ? Math.round(W * 0.0741) : Math.round(W * 0.034);
  capEl.style.fontSize = capSize + "px"; capEl.style.top = Math.round(H * (port ? 0.693 : 0.835)) + "px"; capEl.style.width = Math.round(W * (port ? 0.84 : 0.66)) + "px";
  if (SP.cta) { ctaEl.textContent = SP.cta.texto; ctaEl.style.fontSize = Math.round(W * 0.05) + "px"; ctaEl.style.padding = "0.42em 0.95em"; ctaEl.style.top = Math.round(H * (port ? 0.13 : 0.08)) + "px"; }
  const built = new Map(); let lastIdx = -1;
  const cenas = SP.cenas;
  function sceneIndex(t) { for (let i = cenas.length - 1; i >= 0; i--) if (t >= cenas[i].t0 - 1e-6) return i; return 0; }
  function ensure(i) {
    if (built.has(i)) return built.get(i);
    const sc = buildScene(cenas[i], i); built.set(i, sc);
    if (built.size > 6) { let far = -1, fd = -1; for (const k of built.keys()) { const dd = Math.abs(k - i); if (dd > fd) { fd = dd; far = k; } } const old = built.get(far); built.delete(far);
      scene3d.remove(old.root); old.root.traverse((n) => { if (n.geometry) n.geometry.dispose(); }); }
    return sc;
  }
  window.renderAtTime = function (t) {
    t = Math.max(0, Math.min(t, SP.duracao - 1e-4));
    const idx = sceneIndex(t); const S = cenas[idx]; const sc = ensure(idx);
    if (idx !== lastIdx) { for (const [k, v] of built) v.root.visible = (k === idx); lastIdx = idx; }
    else for (const [k, v] of built) v.root.visible = (k === idx);
    const cl = sc.cl; const dur = Math.max(0.1, S.t1 - S.t0); const u = clamp((t - S.t0) / dur);
    skyEl.style.background = `linear-gradient(180deg, ${cl.top} 0%, ${cl.bot} 62%, ${cl.bot} 100%)`;
    hemi.color.set(cl.hemiS); hemi.groundColor.set(cl.hemiG); hemi.intensity = cl.hemi; sun.color.set(cl.dirC); sun.intensity = cl.dir;
    // camera
    const c = sc.cam; const viewW = sc.viewW; const fov = camera.fov * Math.PI / 180;
    let D = (viewW / 2) / (Math.tan(fov / 2) * (W / H)) * c.f; let cx = c.cx, cy = c.cy; const e = easeInOut(u);
    switch (S.camera) {
      case "empurra": D *= lerp(1.0, 0.86, e); break;
      case "afasta": D *= lerp(0.88, 1.0, e); break;
      case "desliza_esq": D *= 0.94; cx += lerp(0.07, -0.07, e) * viewW; break;
      case "desliza_dir": D *= 0.94; cx += lerp(-0.07, 0.07, e) * viewW; break;
      case "desce": D *= 0.94; cy += lerp(0.05, -0.05, e) * viewW; break;
      case "sobe": D *= 0.94; cy += lerp(-0.05, 0.05, e) * viewW; break;
      default: D *= lerp(1.0, 0.975, e); break;
    }
    if (dur > 3.8 && u > 0.5) D *= lerp(1.0, 0.88, clamp((t - (S.t0 + dur * 0.5)) / 0.12));   // "punch-in" a meio de planos longos
    tickScene(sc, t);
    let shx = 0, shy = 0; if (sc.shake) { shx = Math.sin(t * 53) * 0.12 * sc.shake; shy = Math.sin(t * 71) * 0.1 * sc.shake; }
    sc.camX = cx; sc.camY = cy;
    camera.position.set(cx + shx, cy + D * 0.085 + shy, D); camera.lookAt(cx + shx, cy + shy, -1.5); camera.updateProjectionMatrix();
    const fl = tickWeather(sc, t); flashEl.style.opacity = fl ? String(fl) : "0";
    renderer.render(scene3d, camera);
    // whip: chicote de camera a cada corte (movimento + desfoque), deterministico
    const WH = 0.11; let tx = 0, ty = 0, bl = 0, zs = 1; const vert = idx % 3 === 2, sign = idx % 2 ? -1 : 1; let p = 0, dirn = 0;
    if (idx > 0 && t - S.t0 < WH) { p = 1 - (t - S.t0) / WH; dirn = 1; }
    else if (idx < cenas.length - 1 && S.t1 - t < WH) { p = 1 - (S.t1 - t) / WH; dirn = -1; }
    if (p > 0) { const pp = p * p; const A = (vert ? H : W) * 0.09 * pp * dirn * sign; if (vert) ty = A; else tx = A; bl = 30 * (W / 1080) * Math.pow(p, 1.4); zs = 1 + 0.22 * pp; }
    worldEl.style.transform = p > 0 ? `translate(${tx.toFixed(1)}px, ${ty.toFixed(1)}px) scale(${zs.toFixed(3)})` : "none";
    worldEl.style.filter = bl > 0.4 ? `blur(${bl.toFixed(1)}px)` : "none";
    // legendas
    let cur = null; const L = SP.legendas || [];
    for (let i = 0; i < L.length; i++) { if (t >= L[i].t0 - 0.04 && t < L[i].t1) { cur = L[i]; break; } if (L[i].t0 > t) break; }
    if (cur) { if (capEl.dataset.k !== cur.texto) { capEl.textContent = cur.texto; capEl.dataset.k = cur.texto; }
      const q = clamp((t - cur.t0 + 0.04) / 0.09); capEl.style.opacity = "1"; capEl.style.transform = `translate(-50%, -50%) scale(${(0.9 + 0.1 * easeOut(q)).toFixed(3)})`; }
    else capEl.style.opacity = "0";
    if (SP.cta) { const on = t >= SP.cta.t0; ctaEl.style.opacity = on ? "1" : "0"; }
    return idx;
  };
  ZACK.sceneIndex = sceneIndex;
  ensure(0);
})();
})();
