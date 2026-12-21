"""render.py - renderiza o runtime Zack Style (Three.js + DOM) quadro a quadro com Playwright e codifica com FFmpeg.

Reaproveita do Fern 3D o servidor local (nunca file://) e a abertura do navegador. `auditar()` gera uma folha de contato
(um quadro por cena) e avisa sobre quadros vazios ANTES do render completo.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import time
from pathlib import Path

from motores.fern_3d.render import _servir, _lancar, _luminancia, TIMEOUT_QUADRO

AQUI = Path(__file__).resolve().parent
RUNTIME = AQUI / "runtime"
THREE = AQUI.parent / "fern_3d" / "runtime" / "three.min.js"   # mesma biblioteca (r128) do Fern, sem duplicar 600 KB


def preparar_pasta(job_dir: Path, spec: dict) -> Path:
    job_dir = Path(job_dir)
    job_dir.mkdir(parents=True, exist_ok=True)
    for nome in ("index.html", "zack.js"):
        shutil.copy2(RUNTIME / nome, job_dir / nome)
    shutil.copy2(THREE, job_dir / "three.min.js")
    (job_dir / "fonts").mkdir(exist_ok=True)
    for f in (RUNTIME / "fonts").iterdir():
        shutil.copy2(f, job_dir / "fonts" / f.name)
    (job_dir / "spec.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    return job_dir


def _abrir(p, url, W, H, escala, log):
    b = _lancar(p)
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=escala)
    pg = ctx.new_page()
    msgs: list[str] = []
    pg.on("pageerror", lambda e: msgs.append(str(e)))
    pg.on("crash", lambda *_: msgs.append("a pagina do navegador travou (crash)"))
    pg.goto(url, wait_until="load", timeout=60000)
    pg.evaluate("() => window.ZACK.ready")
    if msgs:
        raise RuntimeError("erro no runtime Zack: " + msgs[0][:300])
    for e in pg.evaluate("() => window.ZACK.errors") or []:
        log(f"   aviso do runtime: {e}")
    if not pg.evaluate("() => typeof window.renderAtTime === 'function'"):
        raise RuntimeError("o runtime Zack nao inicializou (veja a Console do navegador).")
    return b, pg, msgs


def auditar(job_dir: Path, spec: dict, destino: Path, log=print, frac: float = 0.62) -> list[str]:
    """Um quadro por cena (aos 55%) -> folha de contato. Devolve avisos (ex.: cena vazia)."""
    from io import BytesIO
    from playwright.sync_api import sync_playwright
    from PIL import Image, ImageDraw
    W, H = int(spec["W"]), int(spec["H"])
    httpd, port = _servir(job_dir)
    avisos: list[str] = []
    quadros = []
    try:
        with sync_playwright() as p:
            b, pg, msgs = _abrir(p, f"http://127.0.0.1:{port}/index.html", W, H, 1, log)
            try:
                for c in spec["cenas"]:
                    t = c["t0"] + frac * (c["t1"] - c["t0"])
                    pg.evaluate("(t) => window.renderAtTime(t)", float(t))
                    if msgs:
                        raise RuntimeError("erro no runtime Zack: " + msgs[0][:300])
                    png = pg.screenshot(type="jpeg", quality=88, timeout=TIMEOUT_QUADRO)
                    if _luminancia(png) < 6:
                        avisos.append(f"cena {c['i'] + 1} saiu quase preta.")
                    quadros.append((f"{c['i'] + 1}. {c.get('batida') or ''}", Image.open(BytesIO(png)).convert("RGB")))
            finally:
                b.close()
    finally:
        httpd.shutdown()
    if quadros:
        tw = 480 if W >= H else 252
        th = int(tw * H / W)
        cols = min(4 if W >= H else 8, len(quadros))
        rows = math.ceil(len(quadros) / cols)
        folha = Image.new("RGB", (cols * tw, rows * (th + 22)), (12, 12, 14))
        d = ImageDraw.Draw(folha)
        for k, (nome, im) in enumerate(quadros):
            x, y = (k % cols) * tw, (k // cols) * (th + 22)
            folha.paste(im.resize((tw, th)), (x, y + 22))
            d.text((x + 6, y + 5), nome, fill=(210, 214, 220))
        Path(destino).parent.mkdir(parents=True, exist_ok=True)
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
    cmd += ["-c:v", "libx264", "-preset", "medium" if not rascunho else "veryfast", "-crf", "19" if not rascunho else "27", "-pix_fmt", "yuv420p"]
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
                except Exception as e:  # noqa: BLE001
                    tentativas += 1
                    log(f"   aviso: o navegador travou no quadro {i} (t={i / fps:.2f}s): {str(e).splitlines()[0][:120]}. Reabrindo ({tentativas}/3)...")
                    if tentativas >= 3:
                        raise RuntimeError(f"o navegador travou 3 vezes no quadro {i}. Feche programas pesados ou use --rascunho.")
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
