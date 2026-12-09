import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const [storyPath, outDir, fpsArg = '30'] = process.argv.slice(2);
if (!storyPath || !outDir) {
  console.error('Uso: node render.mjs <storyboard.json> <pasta_frames> [fps]');
  process.exit(2);
}

const story = JSON.parse(fs.readFileSync(storyPath, 'utf8'));
const fps = Number(fpsArg) || 30;
const total = Number(story.total_frames);
if (!Number.isFinite(total) || total <= 0) {
  throw new Error(`total_frames invalido no storyboard: ${story.total_frames}`);
}

fs.mkdirSync(outDir, { recursive: true });
// fileURLToPath lida corretamente com caminhos Windows (C:\\...) e evita
// duplicar a unidade, como acontecia ao concatenar file:/// com URL.pathname.
const here = path.dirname(fileURLToPath(import.meta.url));
const htmlPath = path.join(here, 'scene.html');
if (!fs.existsSync(htmlPath)) {
  throw new Error(`Cena Browser nao encontrada: ${htmlPath}`);
}
const sceneUrl = pathToFileURL(htmlPath).href;

let browser;
try {
  browser = await chromium.launch({ headless: true, channel: 'msedge' });
} catch {
  browser = await chromium.launch({ headless: true });
}

try {
  const page = await browser.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
  await page.goto(sceneUrl, { waitUntil: 'load' });
  await page.evaluate(s => window.setStory(s), story);
  for (let f = 0; f < total; f++) {
    await page.evaluate(frame => window.drawFrame(frame), f);
    await page.locator('canvas').screenshot({
      path: path.join(outDir, `f${String(f).padStart(4, '0')}.jpg`),
      type: 'jpeg',
      quality: 92
    });
    if (f % 150 === 0) console.log(`browser frames ${f}/${total}`);
  }
  console.log(`browser render complete: ${total} frames at ${fps} fps`);
} finally {
  await browser.close();
}
