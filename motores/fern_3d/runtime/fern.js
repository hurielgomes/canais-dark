/* Fern 3D — runtime genérico orientado a dados (Three.js r128 + Canvas 2D).
 * Lê ./spec.json (gerado por criar_fern.py) e expõe window.renderAtTime(t) determinístico.
 * Nada aqui depende do tema: o tema entra só pelos dados do spec. */
(function () {
"use strict";

const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const invLerp = (a, b, v) => clamp((v - a) / ((b - a) || 1e-6));
const easeOut = (t) => 1 - Math.pow(1 - clamp(t), 3);
const easeInOut = (t) => { t = clamp(t); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
const MONO = 'Consolas, "Cascadia Mono", Menlo, "DejaVu Sans Mono", "Courier New", monospace';
const SANS = '"Segoe UI", Inter, "Helvetica Neue", Arial, sans-serif';

function rng(seed) { // mulberry32
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function fmtNum(n) { // 1234567 -> 1.234.567 (pt-BR, sem depender do ICU)
  const s = String(Math.floor(Math.abs(n)));
  return (n < 0 ? "-" : "") + s.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
}
const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const FERN = window.FERN = { ready: null, errors: [] };
window.addEventListener("error", (e) => FERN.errors.push(String(e.message || e)));

FERN.ready = (async function main() {
  const SPEC = await (await fetch("./spec.json?" + Date.now())).json();
  const W = SPEC.W, H = SPEC.H, P = H > W; // P = retrato (9:16)
  FERN.W = W; FERN.H = H; FERN.dur = SPEC.duracao;
  document.documentElement.style.setProperty("--W", W + "px");
  document.documentElement.style.setProperty("--H", H + "px");
  const stage = document.getElementById("stage");
  stage.style.width = W + "px"; stage.style.height = H + "px";
  const glCanvas = document.getElementById("glCanvas");
  const fxCanvas = document.getElementById("fxCanvas");
  for (const c of [glCanvas, fxCanvas]) { c.width = W; c.height = H; c.style.width = W + "px"; c.style.height = H + "px"; }
  const fctx = fxCanvas.getContext("2d");
  const absTag = document.getElementById("absTag");
  const pillWrap = document.getElementById("pillWrap");
  const fernPill = document.getElementById("fernPill");
  const tagsLayer = document.getElementById("tagsLayer");
  const statWrap = document.getElementById("statWrap");
  const fsEyebrow = document.getElementById("fsEyebrow");
  const fsBig = document.getElementById("fsBig");
  const fsSub = document.getElementById("fsSub");
  const capLayer = document.getElementById("capLayer");
  document.body.classList.toggle("portrait", P);

  // ---------- imagens (satélite / fotos de arquivo) ----------
  const IMGS = {};
  const paths = new Set();
  for (const c of SPEC.cenas) {
    [c.sat, c.img, c.fb, c.sujeito_img, c.sujeito && c.sujeito.img].forEach((s) => { if (s) paths.add(s); });
    (c.cartoes || []).forEach((k) => { if (k.img) paths.add(k.img); if (k.fb) paths.add(k.fb); });
  }
  await Promise.all([...paths].map((src) => new Promise((res) => {
    const im = new Image();
    im.onload = () => { IMGS[src] = im; res(); };
    im.onerror = () => { FERN.errors.push("imagem ausente: " + src); res(); }; // cai no desenho procedural
    im.src = "./" + src;
  })));

  // ---------- Three.js ----------
  const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(W, H, false);
  renderer.setPixelRatio(1);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x07090d);
  scene.fog = new THREE.FogExp2(0x07090d, 0.042);
  const camera = new THREE.PerspectiveCamera(38, W / H, 0.1, 160);
  const TUNE = SPEC.tune || {};
  const FOV = (v) => (P ? Math.min(70, v * (TUNE.fov || 1.7)) : v);   // retrato: campo vertical maior
  const PULL = P ? (TUNE.pull || 1.1) : 1;                              // retrato: câmera mais afastada do alvo
  function setCam(px, py, pz, lx, ly, lz, pull) {
    const k = pull == null ? PULL : pull;
    camera.position.set(lx + (px - lx) * k, ly + (py - ly) * k, lz + (pz - lz) * k);
    camera.lookAt(lx, ly, lz);
  }

  // =====================================================================
  //  MATERIAIS E LUZES COMPARTILHADOS
  // =====================================================================
  function makeConcreteTex() {
    const c = document.createElement("canvas"); c.width = 512; c.height = 512;
    const g = c.getContext("2d");
    g.fillStyle = "#14181f"; g.fillRect(0, 0, 512, 512);
    for (let i = 0; i < 9000; i++) {
      g.fillStyle = `rgba(255,255,255,${(i % 6) * 0.006})`;
      g.fillRect((i * 1973) % 512, (i * 4219) % 512, 2, 2);
    }
    g.strokeStyle = "rgba(255,255,255,0.06)"; g.lineWidth = 1;
    for (let p = 0; p <= 512; p += 64) {
      g.beginPath(); g.moveTo(p, 0); g.lineTo(p, 512); g.stroke();
      g.beginPath(); g.moveTo(0, p); g.lineTo(512, p); g.stroke();
    }
    const tex = new THREE.CanvasTexture(c);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(4, 4);
    return tex;
  }
  function makeSoftGlowTex(rgb) {
    const c = document.createElement("canvas"); c.width = 512; c.height = 512;
    const g = c.getContext("2d");
    const grad = g.createRadialGradient(256, 40, 10, 256, 210, 250);
    grad.addColorStop(0, `rgba(${rgb[0]},${rgb[1]},${rgb[2]},0.72)`);
    grad.addColorStop(0.45, `rgba(${rgb[0]},${rgb[1]},${rgb[2]},0.24)`);
    grad.addColorStop(1, `rgba(${rgb[0]},${rgb[1]},${rgb[2]},0)`);
    g.fillStyle = grad; g.fillRect(0, 0, 512, 512);
    return new THREE.CanvasTexture(c);
  }
  const concTex = makeConcreteTex();
  const concMat = new THREE.MeshStandardMaterial({ map: concTex, roughness: 0.72, metalness: 0.18 });
  const steelMat = new THREE.MeshStandardMaterial({ color: 0x3b4554, roughness: 0.28, metalness: 0.88 });
  const darkSteelMat = new THREE.MeshStandardMaterial({ color: 0x1b212b, roughness: 0.38, metalness: 0.82 });
  const handleMat = new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.2, metalness: 0.95 });
  const ANIM = []; // funções (t) => void, para LEDs piscando, telas etc.

  const vAmb = new THREE.AmbientLight(0x1b2638, 0.48); scene.add(vAmb);
  const vSpot = new THREE.SpotLight(0xe2ecf8, 3.2, 34, Math.PI * 0.25, 0.72, 1.3);
  vSpot.position.set(1.2, 10.5, 4.2); vSpot.castShadow = true; vSpot.shadow.mapSize.set(2048, 2048);
  scene.add(vSpot); scene.add(vSpot.target);
  const redLight = new THREE.PointLight(0xf43f5e, 0, 16); redLight.position.set(3.2, 3.8, -1.8); scene.add(redLight);
  const cyanLight = new THREE.PointLight(0x38bdf8, 0, 16); cyanLight.position.set(0.2, 1.8, 0.4); scene.add(cyanLight);
  const greenLight = new THREE.PointLight(0x34d399, 0, 15); greenLight.position.set(-3.1, 2.1, 1.4); scene.add(greenLight);
  const warmLight = new THREE.PointLight(0xffb454, 0, 19); warmLight.position.set(0, 2.3, -4.6); scene.add(warmLight);
  const flash = new THREE.SpotLight(0xfff4e0, 0, 22, Math.PI * 0.19, 0.72, 1.4);
  flash.castShadow = true; scene.add(flash); scene.add(flash.target);
  const endLight = new THREE.PointLight(0xffb85c, 0, 14); endLight.position.set(0, 3.2, -7.8); scene.add(endLight);
  const kpLight = new THREE.PointLight(0x34d399, 0, 4.5); kpLight.position.set(-2.35, 1.66, -2.55); scene.add(kpLight);

  // =====================================================================
  //  SATÉLITE NOTURNO (imagem Esri ou mapa procedural se estiver offline)
  // =====================================================================
  const satGroup = new THREE.Group(); scene.add(satGroup);
  const satC = document.createElement("canvas"); satC.width = 2048; satC.height = 2048; // POT obrigatório (WebGL1)
  const sctx = satC.getContext("2d");
  const satTex = new THREE.CanvasTexture(satC);
  satTex.anisotropy = Math.min(16, renderer.capabilities.getMaxAnisotropy());
  const satPlane = new THREE.Mesh(new THREE.PlaneGeometry(32, 25.6), new THREE.MeshBasicMaterial({ map: satTex }));
  satPlane.rotation.x = -Math.PI / 2; satGroup.add(satPlane);

  function paintProceduralMap(seed) { // mapa noturno de reserva (sem rede): bairros rotacionados, rio, avenidas e luzes
    const r = rng(seed || 7);
    const bg = sctx.createRadialGradient(1024, 1024, 100, 1024, 1024, 1500); bg.addColorStop(0, "#0b1424"); bg.addColorStop(1, "#050912");
    sctx.fillStyle = bg; sctx.fillRect(0, 0, 2048, 2048);
    for (let d = 0; d < 7; d++) {
      const cx = 300 + r() * 1450, cy = 300 + r() * 1450, a = r() * Math.PI, bw = 26 + r() * 34, bh = 26 + r() * 34, rad = 260 + r() * 330;
      const ca = Math.cos(a), sa = Math.sin(a), n = Math.ceil(rad / Math.min(bw, bh));
      for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) {
        const lx = i * bw, ly = j * bh; if (Math.hypot(lx, ly) > rad * (0.75 + 0.25 * r())) continue;
        const x = cx + lx * ca - ly * sa, y = cy + lx * sa + ly * ca;
        sctx.save(); sctx.translate(x, y); sctx.rotate(a);
        sctx.fillStyle = `rgba(${34 + r() * 30},${52 + r() * 34},${78 + r() * 40},${0.45 + r() * 0.45})`;
        sctx.fillRect(-bw * 0.4, -bh * 0.4, bw * 0.8, bh * 0.8);
        if (r() < 0.07) { sctx.fillStyle = "rgba(255,206,140,0.85)"; sctx.fillRect(-2, -2, 4, 4); }
        sctx.restore();
      }
    }
    sctx.strokeStyle = "rgba(25,70,120,0.55)"; sctx.lineWidth = 64; sctx.lineCap = "round"; // rio
    sctx.beginPath(); sctx.moveTo(-50, 1500 + r() * 200); sctx.bezierCurveTo(500, 1200, 1000, 1750, 2100, 1250); sctx.stroke();
    sctx.strokeStyle = "rgba(120,170,220,0.12)"; sctx.lineWidth = 7;
    for (let i = 0; i < 6; i++) { sctx.beginPath(); sctx.moveTo(r() * 2048, 0); sctx.lineTo(r() * 2048, 2048); sctx.stroke(); }
    sctx.lineWidth = 4; for (let i = 0; i < 5; i++) { sctx.beginPath(); sctx.moveTo(0, r() * 2048); sctx.lineTo(2048, r() * 2048); sctx.stroke(); }
  }
  function paintSat(cut, lt) {
    sctx.save(); sctx.setTransform(1, 0, 0, 1, 0, 0);
    const im = cut.sat ? IMGS[cut.sat] : null;
    if (im) {
      sctx.filter = "saturate(0.35) contrast(1.22) brightness(0.46) hue-rotate(185deg)";
      sctx.drawImage(im, 0, 0, 2048, 2048); sctx.filter = "none";
    } else paintProceduralMap(cut.mapa_seed);
    const cx = 1024, cy = 1024, d = cut.dur;
    const rA = easeOut(invLerp(Math.min(0.8, 0.2 * d), Math.min(1.6, 0.42 * d), lt));
    if (rA > 0.01) {
      sctx.strokeStyle = "#34d399"; sctx.lineWidth = 3;
      sctx.globalAlpha = rA; sctx.beginPath(); sctx.arc(cx, cy, 48, 0, Math.PI * 2); sctx.stroke();
      const pulse = (lt * 0.9) % 1;
      sctx.globalAlpha = (1 - pulse) * 0.7 * rA; sctx.beginPath(); sctx.arc(cx, cy, 48 + pulse * 140, 0, Math.PI * 2); sctx.stroke();
      sctx.globalAlpha = rA * 0.45; sctx.lineWidth = 2; sctx.beginPath();
      sctx.moveTo(cx - 220, cy); sctx.lineTo(cx - 62, cy); sctx.moveTo(cx + 62, cy); sctx.lineTo(cx + 220, cy);
      sctx.moveTo(cx, cy - 220); sctx.lineTo(cx, cy - 62); sctx.moveTo(cx, cy + 62); sctx.lineTo(cx, cy + 220); sctx.stroke();
    }
    sctx.restore(); satTex.needsUpdate = true;
  }

  // =====================================================================
  //  CAMADAS DE EFEITO (laser / radar / campo) — iguais para todos os ambientes
  // =====================================================================
  const fxGroup = new THREE.Group(); scene.add(fxGroup);
  const irDome = new THREE.Mesh(new THREE.SphereGeometry(0.22, 16, 16), darkSteelMat); irDome.position.set(4.1, 4.32, -3.1); fxGroup.add(irDome);
  const irLed = new THREE.Mesh(new THREE.SphereGeometry(0.08, 12, 12), new THREE.MeshBasicMaterial({ color: 0xf43f5e })); irLed.position.set(4.02, 4.18, -3.02); fxGroup.add(irLed);
  const irPivot = new THREE.Group(); irPivot.position.set(4.1, 4.25, -3.1);
  const irConeMat = new THREE.MeshBasicMaterial({ color: 0xf43f5e, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending });
  const irCone = new THREE.Mesh(new THREE.ConeGeometry(2.6, 7.6, 36, 1, true), irConeMat); irCone.position.set(0, -3.8, 0);
  irPivot.add(irCone); irPivot.rotation.set(0.52, 0, -0.58); fxGroup.add(irPivot);
  const rings = [0, 1, 2].map(() => {
    const mat = new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, depthWrite: false });
    const m = new THREE.Mesh(new THREE.RingGeometry(0.45, 0.56, 64), mat); m.rotation.x = -Math.PI / 2; m.position.set(0.2, 0.04, 0.2); fxGroup.add(m);
    return { m, mat };
  });
  const magBars = [];
  for (let i = 0; i < 7; i++) {
    const matCore = new THREE.MeshBasicMaterial({ color: 0xa7f3d0, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
    const core = new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.025, 2.82), matCore); core.position.set(-4.10, 0.45 + i * 0.46, 0.5);
    const matGlow = new THREE.MeshBasicMaterial({ color: 0x10b981, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
    const glow = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.095, 2.84), matGlow); glow.position.set(-4.11, 0.45 + i * 0.46, 0.5);
    fxGroup.add(core, glow); magBars.push({ matCore, matGlow });
  }

  // =====================================================================
  //  PREENCHIMENTOS DE PAREDE (por ambiente)
  // =====================================================================
  function ledMat(color, phase) {
    const m = new THREE.MeshBasicMaterial({ color });
    const base = new THREE.Color(color);
    ANIM.push((t) => { const k = 0.35 + 0.65 * Math.max(0, Math.sin(t * (2.2 + phase % 3) + phase * 7.1)); m.color.copy(base).multiplyScalar(k); });
    return m;
  }
  function fillCaixas(g, o) {
    const bw = o.w / o.cols, bh = o.h / o.rows;
    for (let r = 0; r < o.rows; r++) for (let c = 0; c < o.cols; c++) {
      const x = o.x0 + bw * (c + 0.5), y = o.y0 + bh * (r + 0.5);
      const box = new THREE.Mesh(new THREE.BoxGeometry(bw * 0.92, bh * 0.88, 0.35), (r + c) % 3 === 0 ? steelMat : darkSteelMat);
      box.position.set(x, y, o.z); box.castShadow = o.shadow !== false; g.add(box);
      const h = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.04, 0.08), handleMat); h.position.set(x, y, o.z + 0.21); g.add(h);
    }
  }
  function fillRacks(g, o) {
    const rw = o.w / o.cols, r = rng(11);
    const leds = [0x34d399, 0x38bdf8, 0xfacc15, 0x34d399].map((c, i) => ledMat(c, i * 1.7 + 0.3));
    for (let c = 0; c < o.cols; c++) {
      const x = o.x0 + rw * (c + 0.5);
      const body = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.9, o.h, 0.8), darkSteelMat); body.position.set(x, o.y0 + o.h / 2, o.z - 0.1); body.castShadow = o.shadow !== false; g.add(body);
      const units = Math.round(o.h / 0.2);
      for (let u = 0; u < units; u++) {
        const y = o.y0 + 0.12 + u * (o.h - 0.2) / units;
        const sv = new THREE.Mesh(new THREE.BoxGeometry(rw * 0.82, 0.15, 0.05), u % 4 === 0 ? steelMat : darkSteelMat); sv.position.set(x, y, o.z + 0.31); g.add(sv);
        for (let k = 0; k < 2; k++) {
          const led = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.04, 0.03), leds[Math.floor(r() * leds.length)]);
          led.position.set(x - rw * 0.34 + k * 0.09, y, o.z + 0.35); g.add(led);
        }
      }
    }
  }
  function fillTubulacao(g, o) {
    const pipe = new THREE.MeshStandardMaterial({ color: 0x56606b, roughness: 0.35, metalness: 0.85 });
    const accent = new THREE.MeshStandardMaterial({ color: 0xb45309, roughness: 0.4, metalness: 0.7 });
    const n = Math.max(3, o.cols - 1);
    for (let i = 0; i < n; i++) {
      const x = o.x0 + o.w * (i + 0.5) / n;
      const p = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, o.h + 0.6, 24), i % 2 ? pipe : darkSteelMat); p.position.set(x, o.y0 + o.h / 2, o.z + 0.1); p.castShadow = true; g.add(p);
      for (let k = 0; k < 4; k++) { const fl = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.27, 0.07, 24), handleMat); fl.position.set(x, o.y0 + 0.2 + k * (o.h / 3.4), o.z + 0.1); g.add(fl); }
      const wheel = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.022, 10, 24), accent); wheel.position.set(x, o.y0 + o.h * (0.35 + 0.3 * (i % 2)), o.z + 0.34); g.add(wheel);
    }
    for (let k = 0; k < 2; k++) {
      const h = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, o.w, 20), pipe); h.rotation.z = Math.PI / 2; h.position.set(o.x0 + o.w / 2, o.y0 + o.h * (0.25 + 0.5 * k), o.z + 0.34); g.add(h);
    }
  }
  function paintingTex(seed, empty) {
    const c = document.createElement("canvas"); c.width = 256; c.height = 256; const g = c.getContext("2d"), r = rng(seed);
    if (empty) { g.fillStyle = "#07090c"; g.fillRect(0, 0, 256, 256); g.strokeStyle = "rgba(255,255,255,0.06)"; g.strokeRect(10, 10, 236, 236); return new THREE.CanvasTexture(c); }
    const gr = g.createLinearGradient(0, 0, 256, 256); gr.addColorStop(0, `hsl(${r() * 360},30%,18%)`); gr.addColorStop(1, `hsl(${r() * 360},35%,9%)`);
    g.fillStyle = gr; g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 14; i++) { g.fillStyle = `hsla(${r() * 360},45%,${25 + r() * 35}%,${0.25 + r() * 0.4})`; g.beginPath(); g.ellipse(r() * 256, r() * 256, 12 + r() * 60, 8 + r() * 40, r() * 3, 0, 6.3); g.fill(); }
    return new THREE.CanvasTexture(c);
  }
  function fillQuadros(g, o) {
    const gold = new THREE.MeshStandardMaterial({ color: 0x8a6d2f, roughness: 0.35, metalness: 0.85 });
    const n = 5, gap = o.w / n;
    for (let i = 0; i < n; i++) {
      const w = gap * (i % 2 ? 0.62 : 0.74), h = o.h * (i % 2 ? 0.66 : 0.82), x = o.x0 + gap * (i + 0.5), y = o.y0 + o.h * 0.55;
      const fr = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.1), gold); fr.position.set(x, y, o.z + 0.12); fr.castShadow = true; g.add(fr);
      const cv = new THREE.Mesh(new THREE.PlaneGeometry(w - 0.16, h - 0.16), new THREE.MeshStandardMaterial({ map: paintingTex(40 + i, i === 2), roughness: 0.8 }));
      cv.position.set(x, y, o.z + 0.175); g.add(cv);
      const lamp = new THREE.Mesh(new THREE.BoxGeometry(w * 0.5, 0.05, 0.08), new THREE.MeshBasicMaterial({ color: 0xffe2b0 })); lamp.position.set(x, y + h / 2 + 0.16, o.z + 0.2); g.add(lamp);
    }
  }
  function fillPrateleiras(g, o) {
    const r = rng(5);
    const wood = [0x5b4630, 0x4a3a28, 0x3d3a36].map((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.8, metalness: 0.05 }));
    const n = 3, gap = o.w / n;
    for (let s = 0; s < n; s++) {
      const x0 = o.x0 + gap * s + 0.1, sw = gap - 0.2;
      for (const px of [x0, x0 + sw]) { const post = new THREE.Mesh(new THREE.BoxGeometry(0.07, o.h + 0.2, 0.07), darkSteelMat); post.position.set(px, o.y0 + o.h / 2, o.z + 0.2); g.add(post); }
      for (let lv = 0; lv < 4; lv++) {
        const y = o.y0 + lv * (o.h / 3.4) + 0.05;
        const beam = new THREE.Mesh(new THREE.BoxGeometry(sw, 0.06, 0.6), steelMat); beam.position.set(x0 + sw / 2, y, o.z + 0.2); g.add(beam);
        if (lv < 3) { let cx = x0 + 0.15; while (cx < x0 + sw - 0.3) { const w = 0.35 + r() * 0.3, h = 0.3 + r() * 0.3;
          const cr = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.45), wood[Math.floor(r() * 3)]); cr.position.set(cx + w / 2, y + 0.03 + h / 2, o.z + 0.2); cr.castShadow = true; g.add(cr);
          const tp = new THREE.Mesh(new THREE.BoxGeometry(w * 0.9, 0.04, 0.46), new THREE.MeshBasicMaterial({ color: 0x8a7a55 })); tp.position.set(cx + w / 2, y + 0.03 + h * 0.6, o.z + 0.2); g.add(tp); cx += w + 0.06; } }
      }
    }
  }
  function fillCelas(g, o) {
    const n = 3, gap = o.w / n, glowM = new THREE.MeshBasicMaterial({ color: 0xcfe0ff });
    for (let c = 0; c < n; c++) {
      const x0 = o.x0 + gap * c + 0.08, cw = gap - 0.16;
      const back = new THREE.Mesh(new THREE.BoxGeometry(cw, o.h, 0.1), new THREE.MeshStandardMaterial({ color: 0x0d1117, roughness: 0.9 })); back.position.set(x0 + cw / 2, o.y0 + o.h / 2, o.z - 0.15); g.add(back);
      const cot = new THREE.Mesh(new THREE.BoxGeometry(cw * 0.7, 0.3, 0.5), darkSteelMat); cot.position.set(x0 + cw / 2, o.y0 + 0.55, o.z - 0.02); g.add(cot);
      const win = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.12, 0.02), glowM); win.position.set(x0 + cw / 2, o.y0 + o.h * 0.82, o.z - 0.08); g.add(win);
      const bars = Math.round(cw / 0.17);
      for (let b = 0; b <= bars; b++) { const br = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, o.h, 8), steelMat); br.position.set(x0 + cw * b / bars, o.y0 + o.h / 2, o.z + 0.25); g.add(br); }
      for (const yy of [o.y0 + 0.02, o.y0 + o.h - 0.02]) { const rl = new THREE.Mesh(new THREE.BoxGeometry(cw, 0.07, 0.07), steelMat); rl.position.set(x0 + cw / 2, yy, o.z + 0.25); g.add(rl); }
    }
  }
  function mapTex(seed) {
    const c = document.createElement("canvas"); c.width = 256; c.height = 256; const g = c.getContext("2d"), r = rng(seed);
    g.fillStyle = "#2b3027"; g.fillRect(0, 0, 256, 256);
    g.fillStyle = "rgba(120,140,100,0.35)"; for (let i = 0; i < 7; i++) { g.beginPath(); g.ellipse(r() * 256, r() * 256, 20 + r() * 50, 14 + r() * 36, r() * 3, 0, 6.3); g.fill(); }
    g.strokeStyle = "rgba(200,210,180,0.18)"; g.lineWidth = 1; for (let p = 0; p <= 256; p += 32) { g.beginPath(); g.moveTo(p, 0); g.lineTo(p, 256); g.moveTo(0, p); g.lineTo(256, p); g.stroke(); }
    g.strokeStyle = "rgba(220,60,50,0.85)"; g.lineWidth = 5; g.beginPath(); g.moveTo(10, 60 + r() * 140); for (let x = 40; x < 256; x += 40) g.lineTo(x, 40 + r() * 170); g.stroke();
    g.strokeStyle = "rgba(90,150,230,0.8)"; g.lineWidth = 4; g.beginPath(); g.moveTo(246, 40 + r() * 170); for (let x = 210; x > 0; x -= 45) g.lineTo(x, 40 + r() * 170); g.stroke();
    return new THREE.CanvasTexture(c);
  }
  function fillMapas(g, o) {
    const wood = new THREE.MeshStandardMaterial({ color: 0x3a2f24, roughness: 0.8, metalness: 0.05 });
    const n = 3, gap = o.w / n;
    for (let i = 0; i < n; i++) {
      const w = gap * 0.86, h = o.h * 0.62, x = o.x0 + gap * (i + 0.5), y = o.y0 + o.h * 0.64;
      const fr = new THREE.Mesh(new THREE.BoxGeometry(w + 0.1, h + 0.1, 0.06), wood); fr.position.set(x, y, o.z + 0.12); fr.castShadow = true; g.add(fr);
      const mp = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: mapTex(70 + i), roughness: 0.85 })); mp.position.set(x, y, o.z + 0.16); g.add(mp);
      const lamp = new THREE.Mesh(new THREE.BoxGeometry(w * 0.5, 0.05, 0.1), new THREE.MeshBasicMaterial({ color: 0xffd9a0 })); lamp.position.set(x, y + h / 2 + 0.16, o.z + 0.22); g.add(lamp);
    }
    const cab = new THREE.Mesh(new THREE.BoxGeometry(o.w, o.h * 0.26, 0.5), wood); cab.position.set(o.x0 + o.w / 2, o.y0 + o.h * 0.13, o.z + 0.2); cab.castShadow = true; g.add(cab);
    for (let i = 0; i < 6; i++) { const hd = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.03, 0.05), handleMat); hd.position.set(o.x0 + o.w * (i + 0.5) / 6, o.y0 + o.h * 0.15, o.z + 0.47); g.add(hd); }
  }
  const FILLS = { mapas: fillMapas, caixas: fillCaixas, racks: fillRacks, tubulacao: fillTubulacao, quadros: fillQuadros, prateleiras: fillPrateleiras, celas: fillCelas };

  // =====================================================================
  //  MECANISMOS (ficam na face do painel esquerdo, olhando para +x)
  // =====================================================================
  function mechDisco(m, glow) {
    const bezel = new THREE.Mesh(new THREE.TorusGeometry(0.76, 0.035, 16, 64), new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.25, metalness: 0.92 }));
    bezel.rotation.y = Math.PI / 2; bezel.position.x = -0.07; m.add(bezel);
    const dial = new THREE.Group();
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.068, 20, 56), new THREE.MeshStandardMaterial({ color: 0xdce2ec, roughness: 0.16, metalness: 0.96 })); ring.rotation.y = Math.PI / 2; dial.add(ring);
    for (let s = 0; s < 4; s++) { const sp = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 1.05, 12), handleMat); sp.rotation.x = s * (Math.PI / 4); dial.add(sp); }
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.24, 28), new THREE.MeshStandardMaterial({ color: 0xeab308, roughness: 0.24, metalness: 0.9 })); hub.rotation.z = Math.PI / 2; dial.add(hub);
    m.add(dial);
    return (t, rate) => { dial.rotation.x = t * (0.6 + 4.9 * rate); };
  }
  function mechTerminal(m, glow) {
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.2, 1.5, 2.3), darkSteelMat); body.position.set(0.1, 0.1, 0); m.add(body);
    const sc = document.createElement("canvas"); sc.width = 512; sc.height = 512; const sg = sc.getContext("2d");
    const tex = new THREE.CanvasTexture(sc);
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(2.1, 1.3), new THREE.MeshBasicMaterial({ map: tex })); screen.rotation.y = Math.PI / 2; screen.position.set(0.215, 0.1, 0); m.add(screen);
    const kb = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.06, 1.5), steelMat); kb.position.set(0.4, -0.85, 0); m.add(kb);
    const col = "#" + new THREE.Color(glow).getHexString();
    return (t, rate) => {
      sg.fillStyle = "#05090d"; sg.fillRect(0, 0, 512, 512);
      sg.font = "bold 22px monospace"; sg.fillStyle = col;
      const speed = 3 + rate * 26; const off = (t * speed) % 1;
      for (let i = 0; i < 20; i++) {
        const r = rng(Math.floor(t * speed) + i * 131 + 9)(); const len = 6 + Math.floor(r * 22);
        let s = ""; const rr = rng(i * 17 + Math.floor(t * speed)); for (let k = 0; k < len; k++) s += "0123456789ABCDEF"[Math.floor(rr() * 16)];
        sg.globalAlpha = 0.35 + 0.65 * (i / 20); sg.fillText(s, 20, 30 + (i - off) * 24);
      }
      sg.globalAlpha = 1; if (Math.floor(t * 2) % 2 === 0) sg.fillRect(20, 500, 14, 4);
      tex.needsUpdate = true;
    };
  }
  function mechNucleo(m, glow) {
    const base = new THREE.Mesh(new THREE.CylinderGeometry(0.75, 0.85, 0.2, 32), darkSteelMat); base.rotation.z = Math.PI / 2; base.position.set(0.05, 0, 0); m.add(base);
    const glass = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.7, 2.4, 32, 1, true), new THREE.MeshStandardMaterial({ color: 0x9fd8ff, transparent: true, opacity: 0.12, roughness: 0.05, metalness: 0.3, side: THREE.DoubleSide, depthWrite: false })); glass.position.set(0.55, 0, 0); m.add(glass);
    const core = new THREE.Mesh(new THREE.SphereGeometry(0.34, 24, 24), new THREE.MeshBasicMaterial({ color: glow })); core.position.set(0.55, 0, 0); m.add(core);
    const rs = [0.5, 0.62, 0.74].map((r, i) => { const t = new THREE.Mesh(new THREE.TorusGeometry(r, 0.025, 10, 48), new THREE.MeshBasicMaterial({ color: glow, transparent: true, opacity: 0.8 })); t.position.set(0.55, 0, 0); m.add(t); return t; });
    return (t, rate) => { const s = 0.8 + 3.5 * rate; rs[0].rotation.set(t * s, 0, 0); rs[1].rotation.set(0, t * s * 1.3, 0.6); rs[2].rotation.set(0.4, 0, t * s * 0.9); core.scale.setScalar(1 + 0.12 * Math.sin(t * 5)); };
  }
  function mechVitrine(m, glow) {
    const ped = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.9, 0.8), darkSteelMat); ped.position.set(0.5, -0.9, 0); m.add(ped);
    const glassG = new THREE.BoxGeometry(0.9, 1.4, 0.9);
    const glass = new THREE.Mesh(glassG, new THREE.MeshStandardMaterial({ color: 0xbfe3ff, transparent: true, opacity: 0.1, roughness: 0.05, depthWrite: false })); glass.position.set(0.5, 0.25, 0); m.add(glass);
    const edges = new THREE.LineSegments(new THREE.EdgesGeometry(glassG), new THREE.LineBasicMaterial({ color: 0xcfe9ff })); edges.position.copy(glass.position); m.add(edges);
    const gem = new THREE.Mesh(new THREE.OctahedronGeometry(0.34), new THREE.MeshStandardMaterial({ color: glow, emissive: glow, emissiveIntensity: 0.9, roughness: 0.2, metalness: 0.6 })); gem.position.set(0.5, 0.2, 0); m.add(gem);
    return (t, rate) => { gem.rotation.y = t * (0.7 + 3.5 * rate); gem.rotation.x = 0.4 * Math.sin(t * 1.3); gem.position.y = 0.2 + 0.05 * Math.sin(t * 2); };
  }
  const MECHS = { disco: mechDisco, terminal: mechTerminal, nucleo: mechNucleo, vitrine: mechVitrine };

  // =====================================================================
  //  AMBIENTES (diorama de corte + corredor POV)
  // =====================================================================
  const ENVS = {
    cofre:      { fill: "caixas",      mech: "disco",    glow: 0xffb85c, rgb: [255, 190, 100], panel: 0x3b4554, ambient: 0x1b2638, tag: "COFRE" },
    servidores: { fill: "racks",       mech: "terminal", glow: 0x5ccfff, rgb: [90, 200, 255],  panel: 0x2c3644, ambient: 0x16263a, tag: "SERVIDORES" },
    industrial: { fill: "tubulacao",   mech: "nucleo",   glow: 0x5cffb0, rgb: [90, 255, 170],  panel: 0x3a4138, ambient: 0x182a22, tag: "INDUSTRIAL" },
    museu:      { fill: "quadros",     mech: "vitrine",  glow: 0xffd08a, rgb: [255, 208, 138], panel: 0x4a3f36, ambient: 0x2a2018, tag: "MUSEU" },
    armazem:    { fill: "prateleiras", mech: "terminal", glow: 0xffa94d, rgb: [255, 169, 77],  panel: 0x3d3f45, ambient: 0x1f2430, tag: "ARMAZÉM" },
    bunker:     { fill: "mapas",       mech: "terminal", glow: 0xffc46b, rgb: [255, 196, 107], panel: 0x3a4034, ambient: 0x20261b, tag: "BUNKER" },
    prisao:     { fill: "celas",       mech: "disco",    glow: 0xff9d6b, rgb: [255, 157, 107], panel: 0x353a40, ambient: 0x1c2128, tag: "PRISÃO" },
  };
  const ENVCACHE = {};
  function getEnv(key, mechKey) {
    const id = ENVS[key] ? key : "cofre";
    const mk = (mechKey && MECHS[mechKey]) ? mechKey : ENVS[id].mech;
    const ck = id + "|" + mk;
    if (ENVCACHE[ck]) return ENVCACHE[ck];
    const E = ENVS[id];
    // ---- diorama de corte ----
    const cut = new THREE.Group(); scene.add(cut); cut.visible = false;
    const floor = new THREE.Mesh(new THREE.BoxGeometry(10, 0.4, 8), new THREE.MeshStandardMaterial({ map: concTex, roughness: 0.36, metalness: 0.42 })); floor.position.set(0, -0.2, 0); floor.receiveShadow = true; cut.add(floor);
    const back = new THREE.Mesh(new THREE.BoxGeometry(10, 4.8, 0.45), concMat); back.position.set(0, 2.4, -3.8); back.receiveShadow = true; back.castShadow = true; cut.add(back);
    const right = new THREE.Mesh(new THREE.BoxGeometry(0.45, 4.8, 8), concMat); right.position.set(4.8, 2.4, 0); right.receiveShadow = true; right.castShadow = true; cut.add(right);
    FILLS[E.fill](cut, { x0: -3.57, w: 7.52, y0: 0.24, h: 3.1, z: -3.45, cols: 8, rows: 5 });
    const panelMat = new THREE.MeshStandardMaterial({ color: E.panel, roughness: 0.28, metalness: 0.88 });
    const frame = new THREE.Mesh(new THREE.BoxGeometry(0.55, 4.2, 3.6), darkSteelMat); frame.position.set(-4.6, 2.1, 0.5); frame.castShadow = true; cut.add(frame);
    const slab = new THREE.Mesh(new THREE.BoxGeometry(0.42, 3.5, 2.7), panelMat); slab.position.set(-4.35, 1.85, 0.5); slab.castShadow = true; cut.add(slab);
    for (let b = 0; b < 5; b++) { const bolt = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.065, 0.28, 16), handleMat); bolt.rotation.z = Math.PI / 2; bolt.position.set(-4.16, 0.65 + b * 0.6, 1.72); cut.add(bolt); }
    const mg = new THREE.Group(); mg.position.set(-4.06, 1.95, 0.5); cut.add(mg);
    const mechUpdate = MECHS[mk](mg, E.glow);

    // ---- corredor POV ----
    const pov = new THREE.Group(); scene.add(pov); pov.visible = false;
    const cFloor = new THREE.Mesh(new THREE.PlaneGeometry(10, 26), new THREE.MeshStandardMaterial({ map: concTex, roughness: 0.16, metalness: 0.62 })); cFloor.rotation.x = -Math.PI / 2; cFloor.receiveShadow = true; pov.add(cFloor);
    const ceil = new THREE.Mesh(new THREE.PlaneGeometry(6.6, 22), concMat); ceil.rotation.x = Math.PI / 2; ceil.position.set(0, 4.65, -1); pov.add(ceil);
    const tubeMat = new THREE.MeshBasicMaterial({ color: 0xdbeafe });
    for (let z = -5.2; z <= 5.2; z += 2.6) {
      const l = new THREE.Mesh(new THREE.BoxGeometry(0.5, 4.6, 0.65), concMat); l.position.set(-2.9, 2.3, z); l.castShadow = true; l.receiveShadow = true;
      const r = l.clone(); r.position.x = 2.9;
      const tb = new THREE.Mesh(new THREE.BoxGeometry(6.3, 0.48, 0.65), concMat); tb.position.set(0, 4.42, z); pov.add(l, r, tb);
      if (z > -5.0 && z < 4.0) { const tube = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.05, 0.14), tubeMat); tube.position.set(0, 4.58, z + 1.3); pov.add(tube); }
    }
    const lw = new THREE.Mesh(new THREE.BoxGeometry(0.3, 4.8, 22), concMat); lw.position.set(-3.2, 2.4, -1); lw.receiveShadow = true; const rw = lw.clone(); rw.position.x = 3.2; pov.add(lw, rw);
    const keypad = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.42, 0.28), darkSteelMat); keypad.position.set(-2.62, 1.55, -2.55);
    const kpLed = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.06, 0.06), new THREE.MeshBasicMaterial({ color: 0x34d399 })); kpLed.position.set(-2.54, 1.66, -2.55); pov.add(keypad, kpLed);
    const bL = new THREE.Mesh(new THREE.BoxGeometry(2.1, 4.8, 0.6), darkSteelMat); bL.position.set(-2.25, 2.4, -5.5);
    const bR = bL.clone(); bR.position.x = 2.25;
    const bT = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.4, 0.6), darkSteelMat); bT.position.set(0, 4.1, -5.5); pov.add(bL, bR, bT);
    const iBack = new THREE.Mesh(new THREE.BoxGeometry(6.8, 4.6, 0.4), concMat); iBack.position.set(0, 2.3, -10.2);
    const iFloor = new THREE.Mesh(new THREE.PlaneGeometry(7.0, 6.0), new THREE.MeshStandardMaterial({ map: concTex, roughness: 0.22, metalness: 0.55 })); iFloor.rotation.x = -Math.PI / 2; iFloor.position.set(0, 0.01, -8.0); pov.add(iBack, iFloor);
    FILLS[E.fill](pov, { x0: -2.7, w: 5.4, y0: 0.22, h: 3.1, z: -9.85, cols: 6, rows: 5, shadow: false });
    const ajar = new THREE.Group(); ajar.position.set(1.22, 1.7, -5.2); ajar.rotation.y = -0.88;
    const door = new THREE.Mesh(new THREE.BoxGeometry(2.35, 3.35, 0.42), new THREE.MeshStandardMaterial({ color: E.panel, roughness: 0.28, metalness: 0.88 })); door.position.set(1.0, 0, 0); door.castShadow = true; ajar.add(door);
    for (let b = 0; b < 5; b++) { const bolt = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.36, 16), handleMat); bolt.rotation.z = Math.PI / 2; bolt.position.set(2.22, -1.2 + b * 0.6, 0); ajar.add(bolt); }
    const wheel = new THREE.Mesh(new THREE.TorusGeometry(0.46, 0.05, 16, 40), handleMat); wheel.position.set(1.15, 0.05, 0.26); ajar.add(wheel); pov.add(ajar);
    const glowTex = makeSoftGlowTex(E.rgb);
    const spill = new THREE.Mesh(new THREE.PlaneGeometry(5.6, 8.8), new THREE.MeshBasicMaterial({ map: glowTex, transparent: true, opacity: 0.62, depthWrite: false, blending: THREE.AdditiveBlending })); spill.rotation.x = -Math.PI / 2; spill.position.set(0, 0.02, -1.9); pov.add(spill);
    for (let k = 0; k < 3; k++) { const mist = new THREE.Mesh(new THREE.PlaneGeometry(4.4 + k * 0.9, 4.2), new THREE.MeshBasicMaterial({ map: glowTex, transparent: true, opacity: 0.13 - k * 0.03, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })); mist.position.set(0, 2.0, -4.6 + k * 1.15); pov.add(mist); }
    const dPos = new Float32Array(260 * 3), dr = rng(3);
    for (let i = 0; i < 260; i++) { dPos[i * 3] = (dr() - 0.5) * 5.2; dPos[i * 3 + 1] = dr() * 3.8 + 0.2; dPos[i * 3 + 2] = dr() * 9 - 6.5; }
    const dGeo = new THREE.BufferGeometry(); dGeo.setAttribute("position", new THREE.BufferAttribute(dPos, 3));
    const dust = new THREE.Points(dGeo, new THREE.PointsMaterial({ color: 0xffdfad, size: 0.038, transparent: true, opacity: 0.45 })); pov.add(dust);

    return (ENVCACHE[ck] = { id, E, cut, pov, mechUpdate, dust });
  }
  [...new Set(SPEC.cenas.filter((c) => c.tipo === "corte3d" || c.tipo === "pov").map((c) => (c.ambiente || "cofre") + "|" + (c.mecanismo || "")))]
    .forEach((k) => { const [a, m] = k.split("|"); getEnv(a, m || null); });
  const hideAll3D = () => { satGroup.visible = false; fxGroup.visible = false; Object.values(ENVCACHE).forEach((e) => { e.cut.visible = false; e.pov.visible = false; }); };

  // =====================================================================
  //  2D: cartões rasgados, ícones vetoriais, grafo de nós, blueprint
  // =====================================================================
  function tornPath(bw, bh) {
    fctx.beginPath(); fctx.moveTo(-bw / 2, -bh / 2);
    for (let i = 0; i <= 14; i++) fctx.lineTo(-bw / 2 + (bw / 14) * i, -bh / 2 + Math.sin(i * 3.7) * 3.5);
    for (let i = 0; i <= 14; i++) fctx.lineTo(bw / 2 + Math.cos(i * 4.3) * 3.5, -bh / 2 + (bh / 14) * i);
    for (let i = 14; i >= 0; i--) fctx.lineTo(-bw / 2 + (bw / 14) * i, bh / 2 + Math.sin(i * 5.1) * 3.5);
    for (let i = 14; i >= 0; i--) fctx.lineTo(-bw / 2 + Math.cos(i * 2.9) * 3.5, -bh / 2 + (bh / 14) * i);
    fctx.closePath();
  }
  function fitText(txt, maxW, px, weight) { // reduz a fonte até caber
    let s = px; fctx.font = `${weight || 700} ${s}px ${MONO}`;
    while (fctx.measureText(txt).width > maxW && s > 11) { s -= 1; fctx.font = `${weight || 700} ${s}px ${MONO}`; }
    return s;
  }
  function paintDocCard(w, h, seed, label) { // sem foto: "folha de dossiê" (nunca rosto/foto aleatória)
    const r = rng(seed);
    fctx.fillStyle = "#d6d2c6"; fctx.fillRect(-w / 2, -h / 2, w, h);
    fctx.fillStyle = "#1b1e24"; fctx.fillRect(-w / 2 + 22, -h / 2 + 22, w * 0.48, 15);
    fctx.fillStyle = "rgba(27,30,36,0.55)"; fctx.fillRect(-w / 2 + 22, -h / 2 + 46, w * 0.3, 8);
    let y = -h / 2 + 84;
    while (y < h / 2 - 50) {
      const lw = (w - 44) * (0.45 + r() * 0.55);
      if (r() < 0.2) { fctx.fillStyle = "#0b0c0f"; fctx.fillRect(-w / 2 + 22, y, lw, 13); }
      else { fctx.fillStyle = "rgba(27,30,36,0.62)"; fctx.fillRect(-w / 2 + 22, y + 3, lw, 6); }
      y += 24;
    }
    fctx.save(); fctx.translate(w * 0.12, h * 0.16); fctx.rotate(-0.22);
    fctx.strokeStyle = "rgba(190,24,56,0.78)"; fctx.lineWidth = 5; fctx.strokeRect(-92, -26, 184, 52);
    fctx.fillStyle = "rgba(190,24,56,0.85)"; fctx.font = `800 26px ${MONO}`; fctx.textAlign = "center"; fctx.textBaseline = "middle"; fctx.fillText("ARQUIVO", 0, 2);
    fctx.restore();
  }
  function paintSubject(w, h, sj) { // silhueta redigida (regra Fern: nunca rostos reais/IA)
    const bg = fctx.createLinearGradient(0, -h / 2, 0, h / 2); bg.addColorStop(0, "#1c222d"); bg.addColorStop(1, "#0b0e14");
    fctx.fillStyle = bg; fctx.fillRect(-w / 2, -h / 2, w, h);
    fctx.strokeStyle = "rgba(255,255,255,0.11)"; fctx.lineWidth = 1.5;
    let cm = 190;
    for (let gy = -h / 2 + 46; gy < h / 2 - 20; gy += 42) {
      fctx.beginPath(); fctx.moveTo(-w / 2, gy); fctx.lineTo(w / 2, gy); fctx.stroke();
      fctx.fillStyle = "rgba(255,255,255,0.22)"; fctx.font = `600 11px ${MONO}`; fctx.textAlign = "right"; fctx.fillText(cm + "cm", w / 2 - 10, gy - 5); cm -= 10;
    }
    fctx.fillStyle = "rgba(255,255,255,0.34)"; fctx.font = `700 12px ${MONO}`; fctx.textAlign = "left"; fctx.fillText(sj.codigo || "ARQUIVO", -w / 2 + 14, -h / 2 + 24);
    fctx.fillStyle = "#06080c";
    fctx.beginPath(); fctx.arc(0, -h * 0.14, w * 0.18, 0, Math.PI * 2); fctx.fill();
    fctx.beginPath(); fctx.ellipse(0, h * 0.36, w * 0.36, h * 0.34, 0, Math.PI, 0); fctx.fill();
    fctx.fillStyle = "#e11d48"; fctx.fillRect(-w * 0.24, -h * 0.18, w * 0.48, 24);
    fctx.fillStyle = "#fff"; fctx.textAlign = "center"; fitText("SUJEITO #01", w * 0.44, 13, 800); fctx.fillText("SUJEITO #01", 0, -h * 0.18 + 17);
  }
  function drawTornCard(card, x, y, w, h, rotDeg, alpha, kind) {
    if (alpha <= 0.01) return;
    fctx.save(); fctx.globalAlpha = alpha; fctx.translate(x, y); fctx.rotate(rotDeg * Math.PI / 180);
    const pad = 16, bw = w + pad * 2, bh = h + pad * 2;
    fctx.shadowColor = "rgba(0,0,0,0.78)"; fctx.shadowBlur = 32; fctx.shadowOffsetY = 14; fctx.fillStyle = "#ece9e1"; tornPath(bw, bh); fctx.fill();
    fctx.shadowBlur = 0; fctx.shadowOffsetY = 0;
    fctx.save(); fctx.beginPath(); fctx.rect(-w / 2, -h / 2, w, h); fctx.clip();
    const im = card.img ? IMGS[card.img] : null, fb = card.fb ? IMGS[card.fb] : null;
    if (im) {
      const sc = Math.max(w / im.width, h / im.height), dw = im.width * sc, dh = im.height * sc;
      const y0 = kind === "sujeito" ? -h / 2 - (dh - h) * 0.2 : -dh / 2; // retrato: alinha perto do topo (rosto)
      fctx.filter = kind === "sujeito" ? "grayscale(1) contrast(1.18) brightness(0.95)" : "contrast(1.12) saturate(0.75)";
      fctx.drawImage(im, -dw / 2, y0, dw, dh); fctx.filter = "none";
    } else if (kind === "sujeito") paintSubject(w, h, card);
    else if (fb) { // sem foto: recorte do satélite do local (mais relevante que uma folha genérica)
      const r = rng(card.seed || 3), cw = fb.width * 0.38, ch = cw * h / w;
      const sx = (0.1 + 0.8 * r()) * (fb.width - cw), sy = (0.1 + 0.8 * r()) * Math.max(1, fb.height - ch);
      fctx.filter = "grayscale(0.65) contrast(1.25) brightness(0.75)"; fctx.drawImage(fb, sx, Math.min(sy, fb.height - ch), cw, ch, -w / 2, -h / 2, w, h); fctx.filter = "none";
    } else paintDocCard(w, h, card.seed || 3, card.legenda);
    fctx.restore();
    const tape = card.legenda;
    if (tape) {
      const fs = fitText(tape, w * 0.96 - 52, 28, 700), tw = fctx.measureText(tape).width + 52, th = Math.round(fs * 1.78), ty = h / 2 + 2;
      fctx.save(); fctx.rotate(-0.025); fctx.shadowColor = "rgba(0,0,0,0.45)"; fctx.shadowBlur = 12; fctx.shadowOffsetY = 4;
      fctx.fillStyle = "#d9e368"; fctx.beginPath();
      fctx.moveTo(-tw / 2 + 6, ty - th / 2); fctx.lineTo(tw / 2 - 4, ty - th / 2 + 2); fctx.lineTo(tw / 2 + 3, ty + th / 2 - 1); fctx.lineTo(-tw / 2 - 5, ty + th / 2 - 2); fctx.closePath(); fctx.fill();
      fctx.shadowBlur = 0; fctx.fillStyle = "#111317"; fctx.textAlign = "center"; fctx.textBaseline = "middle"; fctx.fillText(tape, 0, ty + 1); fctx.restore();
    }
    fctx.restore();
  }

  const ICONS = {
    spray(c) { c.strokeRect(-16, -8, 32, 50); c.strokeRect(-8, -24, 16, 16); c.beginPath(); c.moveTo(12, -20); c.lineTo(32, -30); c.moveTo(14, -16); c.lineTo(36, -16); c.moveTo(12, -12); c.lineTo(32, -2); c.stroke(); },
    tape(c) { c.beginPath(); c.arc(0, 0, 28, 0, 6.29); c.stroke(); c.beginPath(); c.arc(0, 0, 12, 0, 6.29); c.stroke(); c.beginPath(); c.moveTo(18, 22); c.lineTo(44, 22); c.stroke(); },
    key(c) { c.beginPath(); c.arc(-20, 0, 15, 0, 6.29); c.stroke(); c.beginPath(); c.moveTo(-5, 0); c.lineTo(34, 0); c.moveTo(22, 0); c.lineTo(22, 14); c.moveTo(32, 0); c.lineTo(32, 11); c.stroke(); },
    usb(c) { c.strokeRect(-34, -11, 46, 22); c.strokeRect(12, -7, 22, 14); c.beginPath(); c.arc(-14, 0, 3, 0, 6.29); c.moveTo(18, -2); c.lineTo(28, -2); c.moveTo(18, 3); c.lineTo(28, 3); c.stroke(); },
    mail(c) { c.strokeRect(-34, -22, 68, 44); c.beginPath(); c.moveTo(-34, -22); c.lineTo(0, 4); c.lineTo(34, -22); c.stroke(); },
    doc(c) { c.beginPath(); c.moveTo(-22, -30); c.lineTo(10, -30); c.lineTo(22, -18); c.lineTo(22, 30); c.lineTo(-22, 30); c.closePath(); c.stroke(); c.beginPath(); c.moveTo(-12, -6); c.lineTo(12, -6); c.moveTo(-12, 6); c.lineTo(12, 6); c.moveTo(-12, 18); c.lineTo(4, 18); c.stroke(); },
    money(c) { c.strokeRect(-36, -19, 72, 38); c.beginPath(); c.arc(0, 0, 11, 0, 6.29); c.stroke(); c.beginPath(); c.arc(-26, 0, 2, 0, 6.29); c.arc(26, 0, 2, 0, 6.29); c.stroke(); },
    lock(c) { c.strokeRect(-20, -2, 40, 32); c.beginPath(); c.arc(0, -2, 14, Math.PI, 0); c.stroke(); c.beginPath(); c.arc(0, 14, 4, 0, 6.29); c.stroke(); },
    eye(c) { c.beginPath(); c.moveTo(-38, 0); c.quadraticCurveTo(0, -34, 38, 0); c.quadraticCurveTo(0, 34, -38, 0); c.stroke(); c.beginPath(); c.arc(0, 0, 11, 0, 6.29); c.stroke(); },
    phone(c) { c.strokeRect(-17, -30, 34, 60); c.beginPath(); c.arc(0, 22, 3.5, 0, 6.29); c.moveTo(-6, -23); c.lineTo(6, -23); c.stroke(); },
    server(c) { for (let i = 0; i < 3; i++) { c.strokeRect(-30, -28 + i * 20, 60, 16); c.beginPath(); c.arc(-20, -20 + i * 20, 2.5, 0, 6.29); c.moveTo(4, -20 + i * 20); c.lineTo(22, -20 + i * 20); c.stroke(); } },
    bug(c) { c.beginPath(); c.ellipse(0, 4, 14, 20, 0, 0, 6.29); c.stroke(); c.beginPath(); c.arc(0, -22, 8, 0, 6.29); c.stroke(); for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * 14, -4); c.lineTo(s * 30, -12); c.moveTo(s * 14, 6); c.lineTo(s * 32, 6); c.moveTo(s * 13, 16); c.lineTo(s * 28, 28); c.moveTo(s * 4, -28); c.lineTo(s * 12, -38); c.stroke(); } },
    person(c) { c.beginPath(); c.arc(0, -16, 13, 0, 6.29); c.stroke(); c.beginPath(); c.arc(0, 36, 30, Math.PI * 1.1, Math.PI * 1.9); c.stroke(); },
    truck(c) { c.strokeRect(-38, -20, 44, 34); c.beginPath(); c.moveTo(6, -10); c.lineTo(26, -10); c.lineTo(38, 4); c.lineTo(38, 14); c.lineTo(6, 14); c.stroke(); for (const x of [-24, 24]) { c.beginPath(); c.arc(x, 18, 7, 0, 6.29); c.stroke(); } },
    building(c) { c.strokeRect(-24, -32, 48, 62); for (let r = 0; r < 4; r++) for (let k = 0; k < 3; k++) c.strokeRect(-16 + k * 13, -24 + r * 13, 7, 7); c.strokeRect(-6, 18, 12, 12); },
    clock(c) { c.beginPath(); c.arc(0, 0, 30, 0, 6.29); c.stroke(); c.beginPath(); c.moveTo(0, -18); c.lineTo(0, 0); c.lineTo(14, 8); c.stroke(); },
    drill(c) { c.strokeRect(-34, -12, 40, 24); c.strokeRect(6, -6, 16, 12); c.beginPath(); c.moveTo(22, 0); c.lineTo(42, 0); c.moveTo(-20, 12); c.lineTo(-24, 32); c.lineTo(-10, 32); c.lineTo(-8, 12); c.stroke(); },
    mask(c) { c.beginPath(); c.ellipse(0, 0, 24, 30, 0, 0, 6.29); c.stroke(); c.beginPath(); c.moveTo(-16, -6); c.lineTo(-6, -2); c.moveTo(16, -6); c.lineTo(6, -2); c.moveTo(-10, 14); c.quadraticCurveTo(0, 22, 10, 14); c.stroke(); },
  };
  function drawNodeIcon(x, y, step, alpha, sc) {
    if (alpha <= 0.01) return;
    fctx.save(); fctx.globalAlpha = alpha; fctx.translate(x, y);
    fctx.save(); fctx.scale(1.38 * sc, 1.38 * sc);
    fctx.strokeStyle = "#f8fafc"; fctx.fillStyle = "#f8fafc"; fctx.lineWidth = 2.4; fctx.lineJoin = "round"; fctx.lineCap = "round";
    fctx.shadowColor = "rgba(255,255,255,0.45)"; fctx.shadowBlur = 16;
    (ICONS[step.icone] || ICONS.doc)(fctx); fctx.restore();
    const lw = 270 * sc;
    fctx.textAlign = "center"; fctx.fillStyle = "#f8fafc"; fitText(step.titulo || "", lw, Math.round(24 * sc), 700); fctx.fillText(step.titulo || "", 0, 96 * sc);
    fctx.fillStyle = "rgba(148,163,184,0.92)"; fitText(step.sub || "", lw, Math.round(17 * sc), 500); fctx.fillText(step.sub || "", 0, 124 * sc);
    if (step.status) {
      fctx.font = `700 ${Math.round(12 * sc)}px ${MONO}`; const pw = Math.max(116, fctx.measureText("● " + step.status).width + 30) * 1, ph = 26 * sc;
      fctx.fillStyle = "rgba(16,185,129,0.14)"; fctx.strokeStyle = "rgba(52,211,153,0.52)"; fctx.lineWidth = 1.2;
      fctx.fillRect(-pw / 2, 142 * sc, pw, ph); fctx.strokeRect(-pw / 2, 142 * sc, pw, ph);
      fctx.fillStyle = "#34d399"; fctx.fillText("● " + step.status, 0, 142 * sc + ph * 0.65);
    }
    fctx.restore();
  }
  function drawSubjectNode(x, y, nome, alpha, sc, imgPath) {
    if (alpha <= 0.01) return;
    fctx.save(); fctx.globalAlpha = alpha;
    const nw = 176 * sc, nh = 224 * sc, im = imgPath ? IMGS[imgPath] : null;
    fctx.fillStyle = "#12161f"; fctx.fillRect(x - nw / 2, y - nh / 2, nw, nh);
    if (im) {
      fctx.save(); fctx.beginPath(); fctx.rect(x - nw / 2, y - nh / 2, nw, nh); fctx.clip();
      const k = Math.max(nw / im.width, nh / im.height), dw = im.width * k, dh = im.height * k;
      fctx.filter = "grayscale(1) contrast(1.15)"; fctx.drawImage(im, x - dw / 2, y - nh / 2 - (dh - nh) * 0.2, dw, dh); fctx.filter = "none"; fctx.restore();
    } else {
      fctx.fillStyle = "#07090d"; fctx.beginPath(); fctx.arc(x, y - 28 * sc, 34 * sc, 0, 6.29); fctx.fill();
      fctx.beginPath(); fctx.ellipse(x, y + 72 * sc, 62 * sc, 58 * sc, 0, Math.PI, 0); fctx.fill();
    }
    fctx.strokeStyle = "#4f6ef7"; fctx.lineWidth = 3.5; fctx.strokeRect(x - nw / 2, y - nh / 2, nw, nh);
    if (nome) { fctx.fillStyle = "#4f6ef7"; fctx.fillRect(x - nw / 2, y + nh / 2 + 12, nw, 32 * sc);
      fctx.fillStyle = "#fff"; fctx.textAlign = "center"; fitText(nome, nw - 14, 15, 700); fctx.fillText(nome, x, y + nh / 2 + 12 + 21 * sc); }
    fctx.restore();
  }
  function drawBlueprint(p) {
    const bg = fctx.createRadialGradient(W / 2, H / 2, 100, W / 2, H / 2, Math.max(W, H) * 0.62);
    bg.addColorStop(0, "#081c3e"); bg.addColorStop(1, "#020814"); fctx.fillStyle = bg; fctx.fillRect(0, 0, W, H);
    fctx.strokeStyle = "rgba(56,189,248,0.065)"; fctx.lineWidth = 1;
    for (let gx = 0; gx <= W; gx += 120) { fctx.beginPath(); fctx.moveTo(gx, 0); fctx.lineTo(gx, H); fctx.stroke(); }
    for (let gy = 0; gy <= H; gy += 120) { fctx.beginPath(); fctx.moveTo(0, gy); fctx.lineTo(W, gy); fctx.stroke(); }
    const boxes = P ? [[70, 150, 340, 190], [650, 130, 360, 200], [80, 1500, 380, 230], [620, 1560, 360, 210]]
                    : [[140, 140, 380, 190], [1320, 120, 460, 220], [200, 680, 480, 230], [1360, 690, 400, 210]];
    fctx.strokeStyle = "rgba(56,189,248,0.24)"; fctx.lineWidth = 1.6;
    boxes.forEach(([bx, by, bw, bh], i) => fctx.strokeRect(bx + Math.sin(p * 2 + i) * 14, by, bw, bh));
    fctx.strokeStyle = "rgba(52,211,153,0.65)"; fctx.lineWidth = 2.2;
    const b2 = boxes[2], b1 = boxes[1], o2 = Math.sin(p * 2 + 2) * 14, o1 = Math.sin(p * 2 + 1) * 14;
    fctx.beginPath(); fctx.moveTo(b2[0] + o2, b2[1]); fctx.lineTo(b2[0] + b2[2] + o2, b2[1]); fctx.lineTo(b2[0] + b2[2] + o2, b2[1] + b2[3]); fctx.stroke();
    fctx.beginPath(); fctx.moveTo(b1[0] + o1, b1[1] + b1[3]); fctx.lineTo(b1[0] + o1, b1[1]); fctx.lineTo(b1[0] + b1[2] + o1, b1[1]); fctx.stroke();
    const dots = P ? [[200, 230], [830, 220], [270, 1620], [830, 1640], [540, 170], [700, 1500], [370, 280], [900, 340]]
                   : [[320, 220], [1460, 210], [510, 790], [1520, 760], [960, 180], [1210, 840], [710, 270], [1620, 340]];
    dots.forEach(([dx, dy], i) => { fctx.save(); fctx.fillStyle = "#34d399"; fctx.shadowColor = "#34d399"; fctx.shadowBlur = 24; fctx.beginPath(); fctx.arc(dx + Math.cos(p * 3 + i) * 8, dy, 5.5, 0, 6.29); fctx.fill(); fctx.restore(); });
  }

  // ---- retrato: passos em linha do tempo (ícone à esquerda, texto à direita) ----
  function drawNodeRow(x, y, step, alpha, sc) {
    if (alpha <= 0.01) return;
    fctx.save(); fctx.globalAlpha = alpha; fctx.translate(x, y);
    fctx.save(); fctx.scale(1.15 * sc, 1.15 * sc);
    fctx.strokeStyle = "#f8fafc"; fctx.fillStyle = "#f8fafc"; fctx.lineWidth = 2.6; fctx.lineJoin = "round"; fctx.lineCap = "round";
    fctx.shadowColor = "rgba(255,255,255,0.45)"; fctx.shadowBlur = 14; (ICONS[step.icone] || ICONS.doc)(fctx); fctx.restore();
    const tx = 120 * sc, lw = W - 190 - tx - 40;
    fctx.textAlign = "left"; fctx.fillStyle = "#f8fafc"; fitText(step.titulo || "", lw, Math.round(34 * sc), 700); fctx.fillText(step.titulo || "", tx, -14 * sc);
    fctx.fillStyle = "rgba(148,163,184,0.95)"; fitText(step.sub || "", lw, Math.round(24 * sc), 500); fctx.fillText(step.sub || "", tx, 22 * sc);
    if (step.status) {
      fctx.font = `700 ${Math.round(17 * sc)}px ${MONO}`; const tw = fctx.measureText("● " + step.status).width + 26, ph = 30 * sc;
      fctx.fillStyle = "rgba(16,185,129,0.14)"; fctx.strokeStyle = "rgba(52,211,153,0.52)"; fctx.lineWidth = 1.2;
      fctx.fillRect(tx, 36 * sc, tw, ph); fctx.strokeRect(tx, 36 * sc, tw, ph);
      fctx.fillStyle = "#34d399"; fctx.fillText("● " + step.status, tx + 13, 36 * sc + ph * 0.68);
    }
    fctx.restore();
  }

  // =====================================================================
  //  RENDERIZADORES DOS CORTES
  // =====================================================================
  const CUTS = SPEC.cenas;
  const cutAt = (t) => { for (const c of CUTS) if (t < c.t1) return c; return CUTS[CUTS.length - 1]; };
  function worldToScreen(v3) { const p = v3.clone().project(camera); return [(p.x * 0.5 + 0.5) * W, (-p.y * 0.5 + 0.5) * H]; }
  function tagHtml(cls, text, v3, alpha) {
    const [x0, y] = worldToScreen(v3); const half = Math.min(W * 0.46, text.length * (P ? 7.8 : 6.2) + 34);
    const x = clamp(x0, half + 14, W - half - 14);
    return `<div class="v-tag ${cls}" style="left:${x.toFixed(1)}px;top:${y.toFixed(1)}px;opacity:${alpha.toFixed(3)}">${esc(text)}</div>`;
  }
  function sizePill(text) {
    const base = P ? 80 : 74, len = Math.max(1, text.length);
    return Math.max(P ? 40 : 40, Math.round(base * Math.min(1, (P ? 17 : 26) / len)));
  }

  // ---- Corte 1: mergulho de satélite ----
  function drawSat(c, lt, t) {
    satGroup.visible = true; scene.background.setHex(0x06090e); scene.fog.density = 0.022;
    paintSat(c, lt);
    const p = easeInOut(lt / c.dur);
    camera.fov = FOV(38); camera.updateProjectionMatrix();
    setCam(lerp(-1.2, 0, p), lerp(14.5, 4.8, p), lerp(8.5, 3.2, p), 0, 0, 0, P ? 1.25 : 1);
    renderer.render(scene, camera);
    const a = easeOut(invLerp(Math.min(0.85, 0.22 * c.dur), Math.min(1.45, 0.4 * c.dur), lt));
    if (a > 0.01 && c.rotulo) tagsLayer.innerHTML = tagHtml("green", c.rotulo, new THREE.Vector3(0, 0.6, 0), a);
  }

  // ---- Corte 2/7: pílula CRT ----
  function drawPilula(c, lt) {
    glCanvas.style.display = "none"; absTag.style.opacity = 1;
    const p = lt / c.dur;
    pillWrap.style.opacity = easeOut(invLerp(0, Math.min(0.32, 0.25 * c.dur), lt));
    if (fernPill.textContent !== c.texto) fernPill.textContent = c.texto;
    fernPill.style.fontSize = sizePill(c.texto) + "px";
    const flip = c.i % 2 ? 1 : -1;
    fernPill.style.transform = `rotateY(${lerp(-6 * flip, 4 * flip, p)}deg) rotateZ(${lerp(-1.2 * flip, 0.8 * flip, p)}deg) scale(${lerp(0.94, 1.04, p)})`;
  }

  // ---- Corte 3: corte arquitetônico 3D com camadas ----
  const TAG_POS = { laser: [2.8, 3.6, -2.0, "red"], radar: [0.5, 0.8, 0.8, "cyan"], campo: [-4.1, 3.5, 0.5, "green"], contador: [-4.08, 2.85, 0.5, "amber"] };
  function drawCorte(c, lt, t) {
    const env = getEnv(c.ambiente, c.mecanismo), E = env.E;
    env.cut.visible = true; fxGroup.visible = true;
    scene.background.setHex(0x06080c); scene.fog.density = 0.044;
    vAmb.color.setHex(E.ambient); vAmb.intensity = 0.44; vSpot.intensity = 3.0; absTag.style.opacity = 1;
    const L = {}; (c.camadas || []).forEach((k) => { if (!L[k.visual]) L[k.visual] = k; });
    const A = (k) => (k ? easeOut(invLerp(k.t, k.t + 0.5, t)) : 0);
    const irA = A(L.laser), radA = A(L.radar), magA = A(L.campo), cnt = L.contador, d = c.dur;
    irConeMat.opacity = irA * 0.34; irPivot.rotation.z = -0.58 + Math.sin(t * 2.2) * 0.28; redLight.intensity = irA * 4.2;
    cyanLight.intensity = radA * 3.4;
    rings.forEach((r, i) => { const ph = ((t * 0.85) + i * 0.33) % 1; r.m.scale.setScalar(0.6 + ph * 6.5); r.mat.opacity = radA * (1 - ph) * 0.82; });
    greenLight.intensity = magA * 3.6;
    magBars.forEach(({ matCore, matGlow }, i) => { const pu = 0.55 + 0.45 * Math.sin(t * 6 + i); matCore.opacity = magA * pu * 0.95; matGlow.opacity = magA * pu * 0.42; });

    const pushStart = cnt ? clamp(cnt.t - c.t0 - 0.35, 0.35 * d, 0.72 * d) : 0.62 * d;
    const pushLen = Math.min(2.0, Math.max(0.8, 0.3 * d));
    const rate = cnt ? easeInOut(invLerp(cnt.t - 0.1, cnt.t + 0.6, t)) : 0.6 * easeInOut(invLerp(c.t0 + pushStart, c.t0 + pushStart + pushLen, t));
    env.mechUpdate(t, rate);
    const A0 = [5.2, 6.8, 8.8, 0.2, 1.9, -0.6], A1 = [-1.8, 4.4, 7.4, -1.5, 1.9, 0.2], B = [-1.2, 2.25, 3.0, -4.08, 1.95, 0.5];
    const q1 = easeInOut(invLerp(0, pushStart, lt)), q2 = easeInOut(invLerp(pushStart, pushStart + pushLen, lt));
    const cm = lt < pushStart ? A0.map((v, i) => lerp(v, A1[i], q1)) : A1.map((v, i) => lerp(v, B[i], q2));
    camera.fov = FOV(38); camera.updateProjectionMatrix();
    setCam(cm[0], cm[1], cm[2], cm[3], cm[4], cm[5]);
    renderer.render(scene, camera);

    const tags = [], counterOn = cnt && t >= cnt.t;
    for (const vis of ["laser", "radar", "campo"]) {
      const k = L[vis], a = A(k); if (!k || a <= 0.1 || counterOn) continue;
      const tp = TAG_POS[vis]; tags.push(tagHtml(tp[3], k.rotulo, new THREE.Vector3(tp[0], tp[1], tp[2]), a));
    }
    if (counterOn) {
      const cA = easeOut(invLerp(cnt.t, cnt.t + 0.45, t));
      let label = cnt.rotulo || "";
      if (cnt.valor != null) { const n = Math.floor(easeOut(invLerp(cnt.t + 0.05, cnt.t + 1.85, t)) * cnt.valor); label = label.replace("{n}", (cnt.prefixo || "") + fmtNum(n) + (cnt.sufixo || "")); }
      const tp = TAG_POS.contador; tags.push(tagHtml("amber", label, new THREE.Vector3(tp[0], tp[1], tp[2]), cA));
    }
    tagsLayer.innerHTML = tags.join("");
  }

  // ---- Corte 4: colagem de arquivo (papel rasgado + fita limão) ----
  const COL_L = { slots: [[430, 470, 460, 520, -4.5], [1480, 360, 430, 340, 3.8], [1450, 770, 410, 260, -2.5]], dossier: [960, 535, 420, 540, 1.2] };
  const COL_P = { slots: [[540, 330, 760, 400, -3.2], [290, 1320, 430, 290, 3.2], [800, 1340, 380, 270, -2.4]], dossier: [540, 860, 460, 520, 1.2] };
  function drawColagem(c, lt, t) {
    glCanvas.style.display = "none";
    const p = lt / c.dur, lay = P ? COL_P : COL_L;
    fctx.fillStyle = "#08090b"; fctx.fillRect(0, 0, W, H); fctx.fillStyle = "rgba(255,255,255,0.025)";
    for (let i = 0; i < 600; i++) fctx.fillRect((i * 1973) % W, (i * 4219) % H, 2, 2);
    const dx = lerp(-24, 24, p), dy = lerp(12, -12, p);
    (c.cartoes || []).slice(0, 3).forEach((k, i) => {
      const s = lay.slots[i], a = easeOut(invLerp(k.t, k.t + 0.45, t)), m = i === 0 ? 1 : (i === 1 ? 0.8 : 1.1);
      drawTornCard(k, s[0] + dx * m, s[1] + (i === 0 ? dy : -dy), s[2], s[3], s[4], a, "foto");
    });
    if (c.sujeito) {
      const s = lay.dossier, a = easeOut(invLerp(c.sujeito.t, c.sujeito.t + 0.45, t)), sc = lerp(1.12, 1, a);
      fctx.save(); fctx.translate(W / 2, s[1]); fctx.scale(sc, sc); fctx.translate(-W / 2, -s[1]);
      drawTornCard({ legenda: c.sujeito.rotulo, codigo: c.sujeito.codigo, img: c.sujeito.img }, s[0] + dx * 0.4, s[1], s[2], s[3], s[4], a, "sujeito");
      fctx.restore();
    }
  }

  // ---- Corte 5: POV em primeira pessoa ----
  function drawPov(c, lt, t) {
    const env = getEnv(c.ambiente, c.mecanismo), E = env.E;
    env.pov.visible = true; scene.background.setHex(0x030508); scene.fog.density = 0.068;
    warmLight.intensity = 5.2; endLight.color.setHex(E.glow); endLight.intensity = 6.4; kpLight.intensity = 1.8;
    vSpot.intensity = 0.35; vAmb.color.setHex(E.ambient); vAmb.intensity = 0.2; flash.intensity = 4.6;
    const p = lt / c.dur; camera.fov = FOV(46); camera.updateProjectionMatrix();
    const per = c.passo || 0.56, sp = lt * (Math.PI / per);
    const bobY = Math.abs(Math.sin(sp)) * 0.068, swayX = Math.sin(sp) * 0.055, walkZ = lerp(2.4, -4.35, p);
    camera.position.set(swayX, 1.66 + bobY, walkZ);
    camera.lookAt(Math.sin(p * Math.PI * 1.4) * 0.42 * (1 - p * 0.65), 1.62 + Math.cos(sp * 2) * 0.025, -9.5);
    camera.rotation.z = Math.sin(sp) * 0.014;
    flash.position.set(camera.position.x + 0.32, camera.position.y - 0.24, camera.position.z - 0.15);
    flash.target.position.set(lerp(-0.85, 1.05, easeInOut(p)) + Math.sin(t * 2.1) * 0.18, 1.55 + bobY * 0.5, walkZ - 5.2); flash.target.updateMatrixWorld();
    env.dust.position.y = Math.sin(t * 0.9) * 0.09;
    renderer.render(scene, camera);
  }

  // ---- Corte 6: grafo de nós sobre o vazio escuro ----
  function drawNos(c, lt, t) {
    glCanvas.style.display = "none"; absTag.style.opacity = 1;
    fctx.fillStyle = "#0a0c0f"; fctx.fillRect(0, 0, W, H);
    const steps = (c.passos || []).slice(0, 4), n = steps.length;
    const hA = easeOut(invLerp(c.t0 + 0.1, c.t0 + 0.55, t)), sA = easeOut(invLerp(c.t0 + 0.1, c.t0 + 0.55, t));
    if (!P) {
      const sc = n >= 4 ? 0.88 : 1, sy = 520, sx = 300;
      const xs = n === 1 ? [1000] : n === 2 ? [900, 1560] : steps.map((_, i) => 760 + (1640 - 760) * i / (n - 1));
      drawSubjectNode(sx, sy, c.sujeito_no || "SUJEITO", sA, 1, c.sujeito_img);
      steps.forEach((s, i) => {
        const x = xs[i], prevX = i === 0 ? sx : xs[i - 1];
        const lp = easeOut(invLerp(s.t - 0.25, s.t + 0.2, t)); fctx.strokeStyle = "rgba(241,245,249,0.78)"; fctx.lineWidth = 2;
        if (lp > 0.01) { const a = prevX + (i === 0 ? 110 : 85), b = x - 80; fctx.beginPath(); fctx.moveTo(a, sy); fctx.lineTo(lerp(a, b, lp), sy); fctx.stroke(); }
        drawNodeIcon(x, sy, s, easeOut(invLerp(s.t, s.t + 0.5, t)), sc);
      });
    } else { // retrato: sujeito no topo-esquerda, passos em linha do tempo (cabe 4 passos sem colidir com as legendas)
      const sx = 190, sy = 380, rows = n === 1 ? [900] : n === 2 ? [860, 1180] : n === 3 ? [800, 1070, 1340] : [760, 985, 1210, 1435], sc = n >= 4 ? 0.95 : 1.1;
      drawSubjectNode(sx, sy, "", sA, 1, c.sujeito_img);
      if (sA > 0.01) { fctx.save(); fctx.globalAlpha = sA; fctx.fillStyle = "#f8fafc"; fctx.textAlign = "left"; const nm = c.sujeito_no || "SUJEITO"; fitText(nm, W - 330 - 40, 54, 800); fctx.fillText(nm, 330, sy - 6); fctx.fillStyle = "#4f6ef7"; fctx.fillRect(330, sy + 18, 120, 5); fctx.restore(); }
      fctx.strokeStyle = "rgba(241,245,249,0.7)"; fctx.lineWidth = 2;
      steps.forEach((s, i) => {
        const y = rows[i], py = i === 0 ? sy + 160 : rows[i - 1] + 52 * sc, ey = y - 54 * sc;
        const lp = easeOut(invLerp(s.t - 0.25, s.t + 0.2, t));
        if (lp > 0.01) { fctx.beginPath(); fctx.moveTo(sx, py); fctx.lineTo(sx, lerp(py, ey, lp)); fctx.stroke(); }
        drawNodeRow(sx, y, s, easeOut(invLerp(s.t, s.t + 0.5, t)), sc);
      });
    }
    if (c.titulo_topo) {
      fctx.save(); fctx.globalAlpha = hA * 0.88; fctx.fillStyle = "#f8fafc"; fctx.textAlign = "center";
      fitText(c.titulo_topo, W * 0.88, P ? 28 : 24, 700); fctx.fillText(c.titulo_topo, W / 2, P ? 160 : 162); fctx.restore();
    }
  }

  // ---- Corte 7: blueprint azul-marinho + número gigante ----
  function drawStat(c, lt, t) {
    glCanvas.style.display = "none";
    drawBlueprint(lt / c.dur);
    statWrap.style.opacity = easeOut(invLerp(c.t0 + 0.1, c.t0 + 0.7, t));
    fsEyebrow.textContent = c.sobretitulo || ""; fsEyebrow.style.display = c.sobretitulo ? "" : "none";
    fsSub.textContent = c.legenda || ""; fsSub.style.display = c.legenda ? "" : "none";
    let txt;
    const estatico = c.valor == null || c.ano;
    if (c.ano) txt = (c.prefixo || "") + String(Math.round(c.valor)) + (c.sufixo || "");
    else if (c.valor != null) {
      const tl = c.t_valor, start = Math.max(c.t0 + 0.2, tl - 1.9);
      const v = Math.floor(easeOut(invLerp(start, tl, t)) * c.valor);
      txt = (c.prefixo || "") + fmtNum(v) + (c.sufixo || "");
    } else txt = c.valor_texto || "";
    const full = c.ano ? txt : c.valor != null ? (c.prefixo || "") + fmtNum(c.valor) + (c.sufixo || "") : txt;
    const base = P ? 132 : 162;
    fsBig.style.fontSize = Math.round(Math.min(base, (W * 0.9) / (Math.max(4, full.length) * 0.6))) + "px";
    fsBig.textContent = txt;
    if (estatico) { const k = easeOut(invLerp(c.t_valor - 0.1, c.t_valor + 0.4, t)); fsBig.style.opacity = k; fsBig.style.transform = `scale(${lerp(1.08, 1, k)})`; }
    else { fsBig.style.opacity = 1; fsBig.style.transform = "none"; }
    absTag.style.opacity = 0;
  }


  // ---- Corte extra: foto de arquivo em tela cheia (Ken Burns lento, tom de documentário) ----
  function drawTape(text, cx, cy, maxW, alpha) {
    if (alpha <= 0.01 || !text) return;
    fctx.save(); fctx.globalAlpha = alpha;
    const fs = fitText(text, maxW - 52, P ? 34 : 30, 700), tw = fctx.measureText(text).width + 52, th = Math.round(fs * 1.78);
    fctx.translate(cx, cy); fctx.rotate(-0.025); fctx.shadowColor = "rgba(0,0,0,0.5)"; fctx.shadowBlur = 14; fctx.shadowOffsetY = 5;
    fctx.fillStyle = "#d9e368"; fctx.beginPath();
    fctx.moveTo(-tw / 2 + 6, -th / 2); fctx.lineTo(tw / 2 - 4, -th / 2 + 2); fctx.lineTo(tw / 2 + 3, th / 2 - 1); fctx.lineTo(-tw / 2 - 5, th / 2 - 2); fctx.closePath(); fctx.fill();
    fctx.shadowBlur = 0; fctx.fillStyle = "#111317"; fctx.textAlign = "center"; fctx.textBaseline = "middle"; fctx.fillText(text, 0, 1); fctx.restore();
  }
  function coverDraw(src, sw, sh, x, y, w, h, zoom, panx, pany) {
    const k = Math.max(w / sw, h / sh) * zoom, dw = sw * k, dh = sh * k;
    fctx.save(); fctx.beginPath(); fctx.rect(x, y, w, h); fctx.clip();
    fctx.drawImage(src, x + (w - dw) / 2 + (dw - w) * 0.5 * panx, y + (h - dh) / 2 + (dh - h) * 0.5 * pany, dw, dh); fctx.restore();
  }
  function drawFoto(c, lt, t) {
    glCanvas.style.display = "none"; absTag.style.opacity = 1;
    const p = lt / c.dur, z = lerp(1.0, 1.15, easeInOut(p)), dir = c.i % 2 ? 1 : -1, panx = dir * lerp(-0.6, 0.6, p), pany = lerp(0.3, -0.3, p);
    fctx.fillStyle = "#050608"; fctx.fillRect(0, 0, W, H);
    let src = c.img ? IMGS[c.img] : null, sw, sh, real = !!src;
    if (!src && c.fb && IMGS[c.fb]) src = IMGS[c.fb];
    if (!src) { paintProceduralMap(c.i + 3); src = satC; }
    sw = src.width; sh = src.height;
    const grade = real ? "grayscale(0.9) contrast(1.16) brightness(0.86)" : "grayscale(0.5) contrast(1.2) brightness(0.7)";
    if (!P) {
      fctx.filter = grade; coverDraw(src, sw, sh, 0, 0, W, H, z, panx, pany); fctx.filter = "none";
      const g = fctx.createLinearGradient(0, H * 0.55, 0, H); g.addColorStop(0, "rgba(0,0,0,0)"); g.addColorStop(1, "rgba(0,0,0,0.72)"); fctx.fillStyle = g; fctx.fillRect(0, H * 0.55, W, H * 0.45);
    } else {
      fctx.filter = "blur(34px) grayscale(1) brightness(0.32)"; coverDraw(src, sw, sh, -40, -40, W + 80, H + 80, 1.1, 0, 0); fctx.filter = "none";
      const fw = W * 0.92, fh = H * 0.55, fx = (W - fw) / 2, fy = H * 0.12;
      fctx.save(); fctx.shadowColor = "rgba(0,0,0,0.8)"; fctx.shadowBlur = 40; fctx.shadowOffsetY = 16; fctx.fillStyle = "#0b0c0f"; fctx.fillRect(fx - 8, fy - 8, fw + 16, fh + 16); fctx.restore();
      fctx.filter = grade; coverDraw(src, sw, sh, fx, fy, fw, fh, z, panx, pany); fctx.filter = "none";
      fctx.strokeStyle = "rgba(255,255,255,0.35)"; fctx.lineWidth = 2; fctx.strokeRect(fx - 8, fy - 8, fw + 16, fh + 16);
    }
    const a = easeOut(invLerp(c.t_leg - 0.05, c.t_leg + 0.4, t));
    if (!P) drawTape(c.legenda, W * 0.06 + Math.min(W * 0.4, 360), H * 0.88, W * 0.8, a); else drawTape(c.legenda, W / 2, H * 0.12 + H * 0.55 + 70, W * 0.92, a);
  }

  // ---- Fecho: assinatura do canal (a chamada falada "siga o canal"; o logo/botão do canal entra por cima nos 3 s finais) ----
  function drawAssinatura(c, lt, t) {
    glCanvas.style.display = "none"; absTag.style.opacity = 0;
    fctx.fillStyle = "#06080b"; fctx.fillRect(0, 0, W, H);
    const cx = W / 2, cy = H * 0.5, R = Math.min(W, H) * 0.62, fa = easeOut(invLerp(0, 0.8, lt));
    for (let k = 0; k < 4; k++) {
      const ph = ((lt * 0.35) + k / 4) % 1;
      fctx.strokeStyle = `rgba(52,211,153,${(1 - ph) * 0.28 * fa})`; fctx.lineWidth = 2.5; fctx.beginPath(); fctx.arc(cx, cy, 90 + ph * R, 0, 6.29); fctx.stroke();
    }
    const ang = lt * 1.1, g = fctx.createRadialGradient(cx, cy, 0, cx, cy, R);
    fctx.save(); fctx.translate(cx, cy); fctx.rotate(ang);
    g.addColorStop(0, "rgba(52,211,153,0.18)"); g.addColorStop(1, "rgba(52,211,153,0)");
    fctx.fillStyle = g; fctx.beginPath(); fctx.moveTo(0, 0); fctx.arc(0, 0, R, -0.5, 0); fctx.closePath(); fctx.fill(); fctx.restore();
    pillWrap.style.alignItems = "flex-start"; pillWrap.style.paddingTop = P ? "24%" : "13%";
    pillWrap.style.opacity = easeOut(invLerp(0.1, 0.7, lt));
    if (fernPill.textContent !== c.texto) fernPill.textContent = c.texto;
    fernPill.style.fontSize = (P ? 50 : 52) + "px"; fernPill.style.transform = `scale(${lerp(0.96, 1.02, clamp(lt / c.dur))})`;
  }

  // ---- legendas por palavra (opcional) ----
  const CHUNKS = [];
  if (SPEC.legendas && SPEC.palavras) {
    let cur = [];
    const flush = () => { if (cur.length) { CHUNKS.push({ w: cur, t0: cur[0].t0 }); cur = []; } };
    SPEC.palavras.forEach((w) => { cur.push(w); if (cur.length >= 3 || /[.!?;:,]$/.test(w.p)) flush(); });
    flush();
    CHUNKS.forEach((ch, i) => { const nx = CHUNKS[i + 1]; ch.t1 = Math.min(ch.w[ch.w.length - 1].t1 + 0.5, nx ? nx.t0 : 1e9); });
  }
  function drawCaptions(t) {
    if (!CHUNKS.length) { capLayer.innerHTML = ""; return; }
    const ch = CHUNKS.find((k) => t >= k.t0 - 0.02 && t < k.t1);
    if (!ch) { capLayer.innerHTML = ""; return; }
    capLayer.innerHTML = ch.w.map((w) => `<span class="${t >= w.t0 ? "on" : ""}">${esc(w.p)}</span>`).join(" ");
  }

  // =====================================================================
  //  LOOP DETERMINÍSTICO
  // =====================================================================
  const DRAW = { satelite: drawSat, pilula: drawPilula, corte3d: drawCorte, colagem: drawColagem, pov: drawPov, nos: drawNos, estatistica: drawStat, foto: drawFoto, assinatura: drawAssinatura };
  window.renderAtTime = function (t) {
    fctx.clearRect(0, 0, W, H);
    tagsLayer.innerHTML = ""; pillWrap.style.opacity = 0; statWrap.style.opacity = 0; absTag.style.opacity = 0;
    hideAll3D(); glCanvas.style.display = "block"; pillWrap.style.alignItems = "center"; pillWrap.style.paddingTop = "0";
    for (const l of [redLight, cyanLight, greenLight, warmLight, flash, endLight, kpLight]) l.intensity = 0;
    irConeMat.opacity = 0; rings.forEach((r) => { r.mat.opacity = 0; }); magBars.forEach((m) => { m.matCore.opacity = 0; m.matGlow.opacity = 0; });
    vSpot.intensity = 3.0; vAmb.intensity = 0.44;
    camera.fov = FOV(38); camera.rotation.z = 0; camera.updateProjectionMatrix();
    ANIM.forEach((f) => f(t));
    const c = cutAt(t), lt = Math.max(0, t - c.t0);
    (DRAW[c.tipo] || drawPilula)(c, lt, t);
    drawCaptions(t);
    return c.i;
  };
  FERN.cuts = CUTS.map((c) => ({ i: c.i, tipo: c.tipo, t0: c.t0, t1: c.t1 }));
})();
})();
