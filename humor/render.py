"""render.py - renderiza uma cena do motor humor (plano JSON -> mp4 sem audio) com Playwright + ffmpeg.
Cada chamada abre o proprio navegador, entao pode rodar em varios processos ao mesmo tempo.
Robusto a travas do navegador: se um quadro nao sai em 25 s, reabre o navegador e retoma do mesmo quadro (ate 3 vezes); registra um diagnostico."""
import json, pathlib, subprocess, sys, time

AQUI = pathlib.Path(__file__).parent.resolve()
RUNTIME = AQUI / 'runtime'
TIMEOUT_QUADRO = 25000       # ms por quadro
ARGS_BASE = ['--no-sandbox', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding',
             '--disable-features=CalculateNativeWinOcclusion', '--disable-ipc-flooding-protection']


def _lancar(p, gpu=False):
    erros = []
    args = ARGS_BASE + ([] if gpu else ['--disable-gpu'])
    for kw in ({}, {'channel': 'chrome'}, {'channel': 'msedge'}):
        try:
            return p.chromium.launch(args=args, **kw)
        except Exception as e:  # noqa
            erros.append(str(e).splitlines()[0][:120])
    raise RuntimeError('nao consegui abrir o navegador (Chromium/Chrome/Edge): ' + ' | '.join(erros))


def _abrir(p, plano, gpu):
    W, H = int(plano['W']), int(plano['H'])
    b = _lancar(p, gpu)
    pg = b.new_page(viewport={'width': W, 'height': H})
    msgs = []
    pg.on('pageerror', lambda e: msgs.append(str(e)))
    pg.on('crash', lambda *_: msgs.append('a pagina do navegador travou (crash)'))
    pg.goto((RUNTIME / 'index.html').as_uri())
    pg.evaluate('(pl) => HUMOR_CENA.carregar(pl)', plano)
    if msgs: raise RuntimeError('erro no runtime: ' + msgs[0][:300])
    return b, pg, msgs


def _ativos(plano, t):
    a = [g['tipo'] for g in plano.get('gags', []) if g['t0'] - 0.05 <= t <= g['t1'] + 0.3]
    for e in (plano.get('personagens', []) + plano.get('props', [])):
        a += [f"{e.get('id')}:{x['tipo']}" for x in e.get('acoes', []) if x['t0'] - 0.05 <= t <= x['t0'] + x.get('dur', 0.5) + 0.3]
    return a


def _diag(plano, destino, i, fps, motivo):
    try:
        d = {'motivo': motivo, 'quadro': i, 't': round(i / fps, 3), 'W': plano['W'], 'H': plano['H'], 'cenario': plano.get('cenario'),
             'ativos': _ativos(plano, i / fps), 'gags': [g['tipo'] for g in plano.get('gags', [])],
             'props': [{'id': p.get('id'), 'svg_bytes': len(p.get('svg', '')), 'formas': p.get('svg', '').count('<path') + p.get('svg', '').count('<rect') + p.get('svg', '').count('<circle') + p.get('svg', '').count('<ellipse') + p.get('svg', '').count('<polygon') + p.get('svg', '').count('<line'),
                        'tam': p.get('tam'), 'slot': p.get('slot')} for p in plano.get('props', [])],
             'personagens': [{'quem': p.get('quem'), 'slot': p.get('slot')} for p in plano.get('personagens', [])]}
        pathlib.Path(destino).with_suffix('.diag.json').write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
    except Exception:  # noqa
        pass


def renderizar_cena(plano, destino, fps=30, n_frames=None, so_quadro=None, qualidade=92, gpu=False):
    """plano: dict da cena (ver compilar.py). destino: .mp4 (ou .png se so_quadro for um tempo em segundos)."""
    from playwright.sync_api import sync_playwright
    n = n_frames if n_frames is not None else max(1, round(plano['dur'] * fps))
    destino = pathlib.Path(destino)
    ff = log = tmp = None
    if so_quadro is None:
        tmp = destino.with_name(destino.stem + '.parcial.mp4')
        log = open(destino.with_suffix('.log'), 'wb')
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(fps), '-c:v', 'mjpeg', '-i', '-',
                               '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', str(tmp)], stdin=subprocess.PIPE, stderr=log)
    b = None
    try:
        with sync_playwright() as p:
            b, pg, msgs = _abrir(p, plano, gpu)
            if so_quadro is not None:
                pg.evaluate('(t) => HUMOR_CENA.seek(t)', float(so_quadro)); pg.screenshot(path=str(destino), timeout=TIMEOUT_QUADRO); return destino
            i, tentativas, lentos = 0, 0, 0
            while i < n:
                t0 = time.time()
                try:
                    pg.evaluate('(t) => HUMOR_CENA.seek(t)', i / fps)
                    if msgs: raise RuntimeError('erro no runtime (quadro %d): %s' % (i, msgs[0][:300]))
                    img = pg.screenshot(type='jpeg', quality=qualidade, timeout=TIMEOUT_QUADRO)
                except RuntimeError:
                    raise
                except Exception as e:  # timeout / navegador fechou
                    tentativas += 1
                    _diag(plano, destino, i, fps, str(e).splitlines()[0][:200])
                    print(f'   aviso: o navegador travou no quadro {i} (t={i / fps:.2f}s; ativos: {", ".join(_ativos(plano, i / fps)) or "nenhum"}). Reabrindo (tentativa {tentativas}/3)...', flush=True)
                    if tentativas >= 3:
                        raise RuntimeError(f'o navegador travou 3 vezes no quadro {i} (t={i / fps:.2f}s). Diagnostico em {destino.with_suffix(".diag.json").name}. Tente "humor_processos": 1 no canal.')
                    try: b.close()
                    except Exception: pass  # noqa
                    b, pg, msgs = _abrir(p, plano, gpu)
                    continue
                dt = time.time() - t0
                if dt > 4 and lentos < 3:
                    lentos += 1; print(f'   aviso: quadro lento {i} (t={i / fps:.2f}s): {dt:.1f}s; ativos: {", ".join(_ativos(plano, i / fps)) or "nenhum"}', flush=True)
                ff.stdin.write(img); i += 1; tentativas = 0
    except BaseException:
        if ff is not None:
            try: ff.stdin.close()
            except Exception: pass  # noqa
            ff.kill()
        raise
    finally:
        if b is not None:
            try: b.close()
            except Exception: pass  # noqa
    ff.stdin.close(); rc = ff.wait(); log.close()
    if rc != 0: raise RuntimeError('ffmpeg falhou ao codificar %s (veja %s)' % (destino.name, destino.with_suffix('.log').name))
    tmp.replace(destino)
    return destino


if __name__ == '__main__':
    plano = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
    if len(sys.argv) > 3: renderizar_cena(plano, sys.argv[2], so_quadro=float(sys.argv[3]))
    else: renderizar_cena(plano, sys.argv[2])
