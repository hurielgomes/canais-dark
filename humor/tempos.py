"""tempos.py - tempo de cada palavra da narracao. Usa faster-whisper se estiver instalado; senao distribui pelo tamanho das palavras."""
import hashlib, json, pathlib, re

RESPIRO_INICIAL = 0.15


def _peso(w):
    n = len(re.sub(r'\W', '', w)) + 2.0
    if w.endswith(('.', '?', '!')): n += 4.0
    elif w.endswith((',', ';', ':')): n += 2.2
    return n


def por_peso(texto, dur, pausa_fim):
    pal = texto.split()
    if not pal: return []
    ini, fim = RESPIRO_INICIAL, max(RESPIRO_INICIAL + 0.5, dur - pausa_fim)
    pesos = [_peso(w) for w in pal]; tot = sum(pesos); t = ini; out = []
    for w, p in zip(pal, pesos):
        d = (fim - ini) * p / tot
        out.append({'p': w, 't0': round(t, 3), 't1': round(t + d * 0.9, 3)}); t += d
    return out


def _whisper(wav, n_script):
    from faster_whisper import WhisperModel
    modelo = WhisperModel('small', device='cpu', compute_type='int8')
    segs, _ = modelo.transcribe(str(wav), language='pt', word_timestamps=True)
    return [(w.start, w.end) for s in segs for w in s.words]


def palavras_cena(texto, dur, pausa_fim, wav=None, cache=None, usar_whisper=True, log=print):
    base = por_peso(texto, dur, pausa_fim)
    if not base or not wav or not usar_whisper or not pathlib.Path(wav).exists():
        return base
    chave = hashlib.sha1((texto + str(pathlib.Path(wav).stat().st_size)).encode()).hexdigest()[:12]
    if cache and pathlib.Path(cache).exists():
        try:
            c = json.loads(pathlib.Path(cache).read_text(encoding='utf-8'))
            if c.get('chave') == chave: return c['palavras']
        except Exception:  # noqa
            pass
    try:
        tw = _whisper(wav, len(base))
    except Exception as e:  # noqa
        if not getattr(palavras_cena, '_avisou', False):
            log('   (faster-whisper indisponivel: tempos das palavras estimados pelo tamanho do texto)'); palavras_cena._avisou = True
        return base
    if len(tw) < max(2, len(base) // 2): return base
    n, m = len(base), len(tw); out = []
    for i, b in enumerate(base):
        j = i if n == m else min(m - 1, round(i * (m - 1) / max(1, n - 1)))
        a, z = tw[j]; out.append({'p': b['p'], 't0': round(a, 3), 't1': round(max(z, a + 0.08), 3)})
    if cache:
        pathlib.Path(cache).write_text(json.dumps({'chave': chave, 'palavras': out}, ensure_ascii=False), encoding='utf-8')
    return out
