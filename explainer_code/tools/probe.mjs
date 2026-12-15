// Abre uma cena, imprime erros do console e salva quadros em tempos escolhidos.
import fs from "node:fs";
import path from "node:path";
import { startStaticServer, REPO_ROOT } from "../core/render/server.mjs";
import { launchHeadlessBrowser } from "../core/render/browser.mjs";
const [,, pageUrl, aspect = "16:9", outDir = "out", ...times] = process.argv;
fs.mkdirSync(outDir, { recursive: true });
const srv = await startStaticServer({ rootDir: REPO_ROOT });
const browser = await launchHeadlessBrowser();
const [W, H] = aspect === "9:16" ? [1080, 1920] : [1920, 1080];
const ctx = await browser.newContext({ viewport: { width: W, height: H } });
const page = await ctx.newPage();
page.on("console", m => { if (["error", "warning"].includes(m.type())) console.log("[console." + m.type() + "]", m.text().slice(0, 300)); });
page.on("pageerror", e => console.log("[pageerror]", String(e).slice(0, 400)));
const t0 = Date.now();
await page.goto(`${srv.baseUrl}${pageUrl}${pageUrl.includes("?") ? "&" : "?"}aspect=${encodeURIComponent(aspect)}&capture=1`, { waitUntil: "networkidle", timeout: 60000 });
await page.waitForFunction(() => window.READY === true && typeof window.seekTo === "function", null, { timeout: 60000 });
console.log("pronto em", Date.now() - t0, "ms; duracao:", await page.evaluate(() => window.DUR));
for (const t of times) {
  const s = Date.now();
  await page.evaluate(x => window.seekTo(x), Number(t));
  await page.screenshot({ path: path.join(outDir, `f_${aspect.replace(":", "x")}_${t}.png`) });
  console.log("t=" + t, Date.now() - s, "ms");
}
await browser.close();
await srv.close();
