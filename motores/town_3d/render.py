"""render.py - renderiza o runtime Town 3D (Three.js + Canvas) quadro a quadro com Playwright e codifica com FFmpeg.

Mesmo esquema do Fern 3D: serve a pasta do job por http://127.0.0.1 (nunca file://), reabre o navegador se travar num quadro
(ate 3 vezes) e gera uma folha de contato (um quadro por cena) ANTES do render completo.
"""
from __future__ import annotations

import functools
import http.server
import json
import math
import shutil
import subprocess
import threading
import time
from io import BytesIO
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RUNTIME = AQUI / "runtime"
TIMEOUT_QUADRO = 40000  # ms
ARGS_BASE = ["--no-sandbox", "--ignore-gpu-blocklist", "--enable-webgl", "--enable-unsafe-swiftshader",
             "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows",
             "--disable-renderer-backgrounding", "--disable-ipc-flooding-protection"]
FONTES = ("Fredoka.ttf", "Fredoka-Bold.ttf", "Nunito.ttf", "Baloo2.ttf")


def preparar_pasta(job_dir: Path, spec: dict) -> Path:
    """Copia o runtime para a pasta do job e grava spec.json. Se houver runtime/fonts/*.ttf, liga a fonte (senao usa a do sistema)."""
    job_dir = Path(job_dir)
    job_dir.mkdir(parents=True, exist_ok=True)
    for nome in ("index.html", "town.js", "three.min.js"):
        shutil.copy2(RUNTIME / nome, job_dir / nome)
    fonts = RUNTIME / "fonts"
    achadas = [f for f in FONTES if (fonts / f).is_file()] if fonts.is_dir() else []
    if achadas:
        (job_dir / "fonts").mkdir(exist_ok=True)
        for f in achadas:
            shutil.copy2(fonts / f, job_dir / "fonts" / f)
        css = '@font-face { font-family: "TownFont"; src: url("./fonts/%s"); font-weight: 100 900; }\n' % achadas[0]
        html = (job_dir / "index.html").read_text(encoding="utf-8").replace("</style>", css + "</style>", 1)
        (job_dir / "index.html").write_text(html, encoding="utf-8")
    (job_dir / "spec.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    return job_dir


class _Silencioso(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a, **k):  # noqa: D401
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def _servir(pasta: Path):
    handler = functools.partial(_Silencioso, directory=str(pasta))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def _lancar(p, extra=None):
    erros = []
    args = ARGS_BASE + list(extra or [])
    for kw in ({}, {"channel": "chrome"}, {"channel": "msedge"}):
        try:
            return p.chromium.launch(args=args, **kw)
        except Exception as e:  # noqa: BLE001
            erros.append(str(e).splitlines()[0][:120])
    raise RuntimeError("nao consegui abrir o navegador (Chromium/Chrome/Edge): " + " | ".join(erros))


def _abrir(p, url, W, H, escala, log):
    b = _lancar(p)
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=escala)
    pg = ctx.new_page()
    msgs: list[str] = []
    pg.on("pageerror", lambda e: msgs.append(str(e)))
    pg.on("crash", lambda *_: msgs.append("a pagina do navegador travou (crash)"))
    pg.goto(url, wait_until="load", timeout=60000)
    pg.evaluate("() => window.TOWN.ready")
    if msgs:
        raise RuntimeError("erro no runtime Town 3D: " + msgs[0][:300])
    for e in pg.evaluate("() => window.TOWN.errors") or []:
        log(f"   aviso do runtime: {e}")
    if not pg.evaluate("() => typeof window.renderAtTime === 'function'"):
        raise RuntimeError("o runtime Town 3D nao inicializou (veja a Console do navegador).")
    return b, pg, msgs


def _luminancia(img_bytes: bytes) -> float:
    try:
        from PIL import Image
        im = Image.open(BytesIO(img_bytes)).convert("L").resize((96, 54))
        px = list(im.getdata())
        return sum(px) / max(1, len(px))
    except Exception:  # noqa: BLE001
        return 99.0


def passos(job_dir: Path, spec: dict, log=print) -> list[float]:
    """Instantes em que um pe toca o chao (do mesmo calculo de distancia que anima a caminhada): audio sincronizado sem chute."""
    from playwright.sync_api import sync_playwright
    httpd, port = _servir(job_dir)
    try:
        with sync_playwright() as p:
            b, pg, _ = _abrir(p, f"http://127.0.0.1:{port}/index.html", int(spec["W"]), int(spec["H"]), 0.25, log)
            try:
                return [float(x) for x in pg.evaluate("() => window.TOWN.stepTimes()")]
            finally:
                b.close()
    finally:
        httpd.shutdown()


def auditar(job_dir: Path, spec: dict, destino: Path, log=print) -> list[str]:
    """Um quadro por cena (e um logo apos cada objeto aparecer) -> folha de contato. Devolve avisos (quadro preto, erro)."""
    from playwright.sync_api import sync_playwright
    from PIL import Image, ImageDraw
    W, H = int(spec["W"]), int(spec["H"])
    httpd, port = _servir(job_dir)
    avisos: list[str] = []
    quadros: list[tuple[str, Image.Image]] = []
    alvos: list[tuple[str, float]] = []
    for c in spec["cenas"]:
        alvos.append((f"{c['i'] + 1}. {c['tipo']}", c["t0"] + 0.6 * (c["t1"] - c["t0"])))
        for o in c.get("objetos") or []:
            alvos.append((f"{c['i'] + 1}. +{o['tipo']}", min(o["t"] + 0.9, c["t1"] - 0.05)))
    alvos.sort(key=lambda x: x[1])
    try:
        with sync_playwright() as p:
            b, pg, msgs = _abrir(p, f"http://127.0.0.1:{port}/index.html", W, H, 0.5, log)
            try:
                for nome, t in alvos:
                    pg.evaluate("(t) => window.renderAtTime(t)", float(t))
                    if msgs:
                        raise RuntimeError("erro no runtime Town 3D: " + msgs[0][:300])
                    png = pg.screenshot(type="jpeg", quality=85, timeout=TIMEOUT_QUADRO)
                    if _luminancia(png) < 8:
                        avisos.append(f"quadro de '{nome}' saiu quase preto.")
                    quadros.append((f"{nome} @{t:.1f}s", Image.open(BytesIO(png)).convert("RGB")))
            finally:
                b.close()
    finally:
        httpd.shutdown()
    if quadros:
        tw = 300 if W >= H else 200
        th = int(tw * H / W)
        cols = min(6 if W >= H else 8, len(quadros))
        rows = math.ceil(len(quadros) / cols)
        folha = Image.new("RGB", (cols * tw, rows * (th + 20)), (20, 20, 28))
        d = ImageDraw.Draw(folha)
        for k, (nome, im) in enumerate(quadros):
            x, y = (k % cols) * tw, (k // cols) * (th + 20)
            folha.paste(im.resize((tw, th)), (x, y + 20))
            d.text((x + 4, y + 4), nome, fill=(230, 232, 240))
        destino = Path(destino)
        destino.parent.mkdir(parents=True, exist_ok=True)
        folha.save(destino, quality=88)
    return avisos


def renderizar(job_dir: Path, spec: dict, audio: Path | None, destino: Path, fps: int = 30, rascunho: bool = False,
               log=print, rotulo: str = "") -> Path:
    from playwright.sync_api import sync_playwright
    W, H = int(spec["W"]), int(spec["H"])
    dur = float(spec["duracao"])
    n = max(1, math.ceil(dur * fps))
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(destino.stem + ".parcial.mp4")
    logf = open(destino.with_suffix(".log"), "wb")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-"]
    if audio:
        cmd += ["-i", str(audio)]
    cmd += ["-c:v", "libx264", "-preset", "medium" if not rascunho else "veryfast", "-crf", "18" if not rascunho else "26", "-pix_fmt", "yuv420p"]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-t", f"{dur:.3f}"]
    cmd += ["-movflags", "+faststart", str(tmp)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=logf)
    httpd, port = _servir(job_dir)
    escala = 0.5 if rascunho else 1
    b = None
    try:
        with sync_playwright() as p:
            url = f"http://127.0.0.1:{port}/index.html"
            b, pg, msgs = _abrir(p, url, W, H, escala, log)
            i, tentativas, t_ini = 0, 0, time.time()
            while i < n:
                try:
                    pg.evaluate("(t) => window.renderAtTime(t)", i / fps)
                    if msgs:
                        raise RuntimeError("erro no runtime (quadro %d): %s" % (i, msgs[0][:300]))
                    img = pg.screenshot(type="jpeg", quality=94, timeout=TIMEOUT_QUADRO)
                except RuntimeError:
                    raise
                except Exception as e:  # noqa: BLE001  timeout / navegador fechou
                    tentativas += 1
                    log(f"   aviso: o navegador travou no quadro {i} (t={i / fps:.2f}s): {str(e).splitlines()[0][:120]}. Reabrindo ({tentativas}/3)...")
                    if tentativas >= 3:
                        raise RuntimeError(f"o navegador travou 3 vezes no quadro {i}. Tente fechar outros programas pesados ou use --rascunho.")
                    try:
                        b.close()
                    except Exception:  # noqa: BLE001
                        pass
                    b, pg, msgs = _abrir(p, url, W, H, escala, log)
                    continue
                ff.stdin.write(img)
                i += 1
                tentativas = 0
                if i % 30 == 0 or i == n:
                    dt = time.time() - t_ini
                    eta = dt / i * (n - i)
                    log(f"   [{rotulo or ('%dx%d' % (W, H))}] plano {i}/{n}  (~{int(eta // 60)}min{int(eta % 60):02d}s restantes)")
    except BaseException:
        try:
            ff.stdin.close()
        except Exception:  # noqa: BLE001
            pass
        ff.kill()
        raise
    finally:
        if b is not None:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass
        httpd.shutdown()
    ff.stdin.close()
    rc = ff.wait()
    logf.close()
    if rc != 0:
        raise RuntimeError(f"ffmpeg falhou ao codificar {destino.name} (veja {destino.with_suffix('.log').name})")
    tmp.replace(destino)
    return destino
