#!/usr/bin/env node
/**
 * explainer_code · agente/qa_cena.mjs
 * Valida um HTML de cena escrito pelo agente (MyHub) e devolve um relatorio em JSON
 * pensado para ser reenviado ao agente: cada problema vem com a linha do codigo.
 *
 * Uso: node agente/qa_cena.mjs <html relativo a raiz do motor> [--duracao 24] [--aspects 16:9,9:16] [--json saida.json]
 */
import fs from "node:fs";
import path from "node:path";
import { startStaticServer, REPO_ROOT } from "../core/render/server.mjs";
import { launchHeadlessBrowser } from "../core/render/browser.mjs";
import { runReadcheck } from "../core/render/readcheck.mjs";

const SFX_VALIDOS = new Set(["whoosh", "pop", "click", "ui_click", "keystroke", "typewriter", "marker", "highlighter", "riser",
  "sub_drop", "impact", "stomp", "chime", "radar_ping", "paper_flip", "paper", "data_tick", "glitch", "shutter", "stamp"]);
const BGM_VALIDOS = new Set(["editorial_pulse", "minimal_pad", "cyber_grid", "docu_drone", "bento_warm", "finance_drive"]);

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const alvo = args[0];
if (!alvo) { console.error("uso: node agente/qa_cena.mjs <html> [--duracao N] [--aspects 16:9,9:16] [--json arq]"); process.exit(2); }
const duracaoEsperada = opt("--duracao") ? Number(opt("--duracao")) : null;
const aspects = (opt("--aspects", "16:9,9:16")).split(",");
const jsonOut = opt("--json");
const absHtml = path.resolve(REPO_ROOT, alvo.replace(/^\/+/, ""));
const fonte = fs.existsSync(absHtml) ? fs.readFileSync(absHtml, "utf-8").split("\n") : [];

function trecho(linha) {
  if (!linha || !fonte.length) return "";
  const a = Math.max(1, linha - 1), b = Math.min(fonte.length, linha + 1);
  return fonte.slice(a - 1, b).map((t, i) => `   ${a + i}: ${t.slice(0, 160)}`).join("\n");
}
function comLinha(erro) {
  // A URL do quadro traz "?aspect=16:9...", entao o numero da linha e sempre o ultimo ":L:C" do frame.
  const frames = String(erro.stack || "").split("\n").filter(l => l.includes(".html"));
  const pos = frames.map(l => { const m = l.match(/:(\d+):(\d+)\)?\s*$/); return m ? Number(m[1]) : 0; });
  const nomes = frames.map(l => (l.match(/at (?:Object\.)?([\w$.]+)(?: \[as \w+\])? \(/) || [])[1]).filter(Boolean);
  const msg = String(erro.message || erro).slice(0, 300);
  const linha = pos.find(Boolean) || 0;
  const cadeia = nomes.length ? `\n   chamada: ${nomes.slice(0, 5).join(" <- ")}` : "";
  return linha ? `${msg} (linha ${linha})${cadeia}\n${trecho(linha)}` : msg;
}

async function amostra(page) {
  return page.evaluate(() => {
    const src = document.getElementById("explainer-canvas");
    const w = 128, h = Math.round(128 * src.height / src.width);
    const c = document.createElement("canvas"); c.width = w; c.height = h;
    const g = c.getContext("2d"); g.drawImage(src, 0, 0, w, h);
    return Array.from(g.getImageData(0, 0, w, h).data);
  });
}
const diffMedia = (a, b) => { let s = 0; for (let i = 0; i < a.length; i += 4) s += Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]); return s / (a.length / 4) / 3; };
import { composicaoQuadro, avaliarComposicao } from "./composicao.mjs";
const diffMax = (a, b) => { let m = 0; for (let i = 0; i < a.length; i++) m = Math.max(m, Math.abs(a[i] - b[i])); return m; };

const relatorio = { alvo, passou: true, aspectos: {}, problemas: [], infraestrutura: {} };
let browser = null;
let srv = null;

try {
  browser = await launchHeadlessBrowser();
} catch (error) {
  relatorio.passou = false;
  relatorio.infraestrutura.etapa = "launchHeadlessBrowser";
  relatorio.infraestrutura.erro = String(error?.stack || error?.message || error).slice(0, 5000);
  relatorio.problemas.push("Falha de infraestrutura: o Chromium nao iniciou. O HTML ainda nao foi avaliado.");
  if (jsonOut) fs.writeFileSync(jsonOut, JSON.stringify(relatorio, null, 2));
  console.log(JSON.stringify(relatorio, null, 2));
  process.exit(2);
}

try {
  srv = await startStaticServer({ rootDir: REPO_ROOT });
  for (const aspect of aspects) {
    const [W, H] = aspect === "9:16" ? [1080, 1920] : [1920, 1080];
    const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 0.5 });
    const externas = new Set();
    await ctx.route("**/*", route => {
      const u = new URL(route.request().url());
      if (u.hostname === "127.0.0.1" || u.hostname === "localhost" || u.protocol === "data:" || u.protocol === "blob:") return route.continue();
      externas.add(u.href.slice(0, 120));
      return route.abort();
    });
    const page = await ctx.newPage();
    const erros = [];
    page.on("pageerror", e => erros.push("Erro de JavaScript: " + comLinha(e)));
    page.on("console", m => { if (m.type() === "error" && !/Failed to load resource/.test(m.text())) erros.push("console.error: " + m.text().slice(0, 240)); });
    const probs = [];
    let compProb = null;
    try {
      await page.goto(`${srv.baseUrl}/${path.relative(REPO_ROOT, absHtml).split(path.sep).join("/")}?aspect=${encodeURIComponent(aspect)}&capture=1`, { waitUntil: "networkidle", timeout: 45000 });
      await page.waitForFunction(() => window.READY === true && typeof window.seekTo === "function", null, { timeout: 15000 });
    } catch (e) {
      if (!erros.length)
        probs.push("A cena nao ficou pronta (window.READY nunca virou true). Causa provavel: import errado, erro de sintaxe ou arquivo cortado (falta </script></body></html>).");
    }
    probs.push(...erros);
    if (externas.size) probs.push("Requisicao externa proibida (a cena deve ser autonoma): " + [...externas].slice(0, 3).join(", "));

    if (!probs.length) {
      const meta = await page.evaluate(() => ({ dur: window.DUR, m: window.EXPLAINER_META || {} }));
      const dur = meta.dur;
      if (duracaoEsperada && Math.abs(dur - duracaoEsperada) > 0.35)
        probs.push(`Duracao errada: a cena declara ${dur}s, mas o roteiro pede ${duracaoEsperada}s. Ajuste \`duration\`.`);
      for (const ev of meta.m.events || []) {
        if (!SFX_VALIDOS.has(String(ev.sfx).toLowerCase())) { probs.push(`sfx invalido: "${ev.sfx}". Use apenas os da lista do contrato.`); break; }
        if (!(ev.t >= 0 && ev.t <= dur)) { probs.push(`evento sonoro fora da duracao: t=${ev.t}`); break; }
      }
      if (meta.m.bgm && !BGM_VALIDOS.has(meta.m.bgm)) probs.push(`bgm invalido: "${meta.m.bgm}".`);
      if (meta.m.narration) probs.push("Nao defina stage.meta.narration (a voz vem de fora). Remova essa linha.");
      if (!(meta.m.events || []).length) probs.push("Sem eventos sonoros (events). Inclua de 6 a 14 efeitos.");

      // determinismo: o mesmo t deve dar o mesmo quadro, mesmo depois de visitar outros instantes
      const tA = Math.min(1.3, dur * 0.2), tB = Math.min(dur - 0.5, dur * 0.65);
      await page.evaluate(t => window.seekTo(t), tA);
      const a1 = await amostra(page);
      await page.evaluate(t => window.seekTo(t), tB);
      await amostra(page);
      await page.evaluate(t => window.seekTo(t), tA);
      const a2 = await amostra(page);
      if (diffMax(a1, a2) > 6)
        probs.push(`Cena NAO deterministica: o quadro em t=${tA.toFixed(1)}s mudou depois de visitar t=${tB.toFixed(1)}s ` +
          `(diferenca ${diffMedia(a1, a2).toFixed(2)}). Procure Math.random, Date.now, estado acumulado entre quadros ou ruido sem createRng.`);

      // cena parada: janelas de ~1,2 s sem mudanca visivel
      const passos = []; for (let t = 0.3; t < dur - 0.2; t += 0.6) passos.push(Number(t.toFixed(2)));
      let prev = null, parado = [];
      for (const t of passos) {
        await page.evaluate(x => window.seekTo(x), t);
        const cur = await amostra(page);
        if (prev && diffMedia(prev.d, cur) < 0.05) parado.push([prev.t, t]);
        prev = { t, d: cur };
      }
      const seg = []; for (const [a, b] of parado) { const u = seg[seg.length - 1]; if (u && Math.abs(u[1] - a) < 0.01) u[1] = b; else seg.push([a, b]); }
      const longos = seg.filter(([a, b]) => b - a >= 1.2);
      if (longos.length)
        probs.push("Imagem parada por muito tempo em: " + longos.slice(0, 4).map(([a, b]) => `${a}s-${b}s`).join(", ") +
          ". Adicione movimento continuo (respiracao, deslocamento de camera, desenho progressivo).");

      // composicao: desenhos pequenos / quadro vazio (amostra no fim da revelacao de cada cena)
      const cap = (Array.isArray(meta.m.chapters) && meta.m.chapters.length)
        ? meta.m.chapters.map(c0 => [c0.start, c0.end]) : Array.from({ length: 8 }, (_, i) => [dur * i / 8, dur * (i + 1) / 8]);
      const ocup = [];
      for (const [a, b] of cap) {
        await page.evaluate(x => window.seekTo(x), a + (b - a) * 0.8);
        const dat = await amostra(page);
        ocup.push(composicaoQuadro(dat, 128, dat.length / 4 / 128, aspect));
      }
      compProb = avaliarComposicao(ocup, aspect);
    }
    await ctx.close();

    // readcheck do repositorio: texto fora do quadro, colisao de textos, quadro vazio, animacao congelada
    let rc = null;
    if (!probs.length) {
      try {
        // 6 amostras = as MESMAS do render final (build-film); 24 = varredura mais densa para nao deixar passar nada
        const todos = [];
        for (const n of [6, 24]) {
          rc = await runReadcheck({ target: absHtml, aspects: [aspect], samples: n, browserInstance: browser });
          todos.push(...rc.aspects[aspect].issues);
        }
        const grupos = new Map();
        for (const m of todos) {
          const chave = m.replace(/\[t=[\d.]+s [\d:]+\]\s*/, "").replace(/\(\d+%\)/, "");
          const g = grupos.get(chave) || { n: 0, ex: m };
          g.n++; grupos.set(chave, g);
        }
        for (const { n, ex } of grupos.values()) probs.push(n > 1 ? `${ex}  [repete em ${n} amostras]` : ex);
      } catch (e) { probs.push("readcheck falhou: " + String(e.message).slice(0, 200)); }
    }
    if (compProb) probs.push(compProb);
    relatorio.aspectos[aspect] = { passou: probs.length === 0, problemas: probs };
    if (probs.length) relatorio.passou = false;
    relatorio.problemas.push(...probs.map(p => `[${aspect}] ${p}`));
  }
} finally {
  if (browser) await browser.close().catch(() => {});
  if (srv) await srv.close().catch(() => {});
}
// deduplica problemas identicos entre proporcoes
relatorio.problemas = [...new Set(relatorio.problemas)].slice(0, 14);
if (jsonOut) fs.writeFileSync(jsonOut, JSON.stringify(relatorio, null, 2));
console.log(JSON.stringify(relatorio, null, 2));
process.exit(relatorio.passou ? 0 : 1);
