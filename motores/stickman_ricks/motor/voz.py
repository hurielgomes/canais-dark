"""Vozes por personagem (VoiceBox, com Kokoro de reserva), tempos por palavra e envelope de volume para a boca.
Cada TRECHO do roteiro (narração, fala, pensamento) é sintetizado separado, com a voz de quem fala."""
from __future__ import annotations
import hashlib, json, subprocess
from pathlib import Path

FPS = 30
VOZES_PADRAO = {"narrador": "Randomizando", "mulher": "Nicoly", "homem": "Humor", "homem_2": "Rafael", "homem_velho": "Paulo"}
KOKORO_PADRAO = {"mulher": "pf_dora", "homem": "pm_alex", "homem_2": "pm_santa", "homem_velho": "pm_santa"}
PAUSAS = {"nenhuma": 0.05, "curta": 0.16, "comica": 0.34}


def atribuir(roteiro):
    """id do personagem -> 'espaço' de voz. Regras: herói = narrador em 1ª/2ª pessoa; mulheres sempre 'mulher';
    homens idosos 'homem_velho'; demais homens alternam 'homem' e 'homem_2' pela ordem de entrada."""
    nar = roteiro.get("narrador") or {}
    heroi = nar.get("heroi"); pessoa = nar.get("pessoa", "terceira")
    ordem = []
    for c in roteiro["cenas"]:
        for t in c["trechos"]:
            if t.get("quem") and t["quem"] not in ordem: ordem.append(t["quem"])
    pers = {p["id"]: p for p in roteiro.get("personagens", [])}
    slots, homens = {}, 0
    for i in ordem + [p for p in pers if p not in ordem]:
        p = pers.get(i, {"genero": "homem", "idade": "adulto"})
        if i == heroi and pessoa in ("primeira", "segunda"): slots[i] = "narrador"
        elif p["genero"] == "mulher": slots[i] = "mulher"
        elif p["idade"] == "idoso": slots[i] = "homem_velho"
        else:
            slots[i] = "homem" if homens % 2 == 0 else "homem_2"; homens += 1
    return slots


def _mapa(canal, cfg):
    m = dict(VOZES_PADRAO); m.update((cfg or {}).get("stickman_vozes") or {}); m.update((canal or {}).get("stickman_vozes") or {})
    return m


def _rms(a):
    import numpy as np
    v = a[np.abs(a) > 0.01]
    return float(np.sqrt((v ** 2).mean())) if v.size else 0.0


def _normaliza(a, alvo=0.07):
    import numpy as np
    r = _rms(a)
    g = min(3.0, max(0.3, alvo / r)) if r else 1.0
    a = a * g; pico = float(np.abs(a).max()) if a.size else 0
    return a * (0.97 / pico) if pico > 0.97 else a


def _taxa(a, de, para):
    if de == para: return a
    import numpy as np
    n = int(len(a) * para / de)
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype("float32")


def envelope(amostras, taxa):
    """Nível da boca (0..3) por quadro de vídeo, vindo do volume real da fala."""
    import numpy as np
    jan = max(1, int(taxa / FPS)); n = len(amostras) // jan
    if n < 2: return [0]
    r = np.sqrt((amostras[: n * jan].reshape(n, jan) ** 2).mean(axis=1))
    ref = float(np.percentile(r, 90)) or 1.0
    v = r / ref
    niv = np.where(v < .16, 0, np.where(v < .42, 1, np.where(v < .72, 2, 3)))
    suav = [int(sorted(niv[max(0, i - 1): i + 2])[len(niv[max(0, i - 1): i + 2]) // 2]) for i in range(n)]   # mediana de 3 quadros
    return suav


def gerar(roteiro, pasta, canal, cfg, simular, log, usar_whisper, cv, tempos, tts_mod=None):
    import numpy as np, soundfile as sf
    pasta_audio = Path(pasta) / "audio"; pasta_audio.mkdir(exist_ok=True)
    slots = atribuir(roteiro); mapa = _mapa(canal, cfg)
    log("   vozes: " + ", ".join(f"{p['nome']}={mapa.get(slots.get(p['id'], 'homem'), '?')}" for p in roteiro["personagens"] if p["id"] in slots) + f" | narração={mapa['narrador']}")
    try:
        from pronuncia_pt import preparar_para_voz
    except Exception:  # noqa
        preparar_para_voz = lambda t, c: t
    itens = []
    for ci, c in enumerate(roteiro["cenas"], 1):
        for ki, t in enumerate(c["trechos"], 1):
            slot = slots.get(t["quem"], "homem") if t.get("quem") else "narrador"
            perfil, kok = mapa.get(slot, mapa["narrador"]), (KOKORO_PADRAO.get(slot) or canal.get("voz", "pf_dora"))
            vel = float((canal.get("tts") or {}).get("velocidade", 1.0))
            h = hashlib.sha1(f"{t['texto']}|{perfil}|{kok}|{vel}|{simular}".encode()).hexdigest()[:8]
            itens.append(dict(c=ci, k=ki, t=t, slot=slot, perfil=perfil, kok=kok, wav=pasta_audio / f"{ci:02d}_{ki:02d}_{h}.wav",
                              fala=preparar_para_voz(t["texto"], canal), gancho=(ci == 1 and ki == 1)))
    pend = [x for x in itens if not x["wav"].exists()]
    if simular:
        for x in pend:
            cv.wav_simulado(x["wav"], max(.7, len(x["t"]["texto"].split()) / cv.PALAVRAS_POR_SEGUNDO), 0)
    elif pend:
        usar_vb = str(canal.get("stickman_tts", cfg.get("stickman_tts", "voicebox"))).lower() != "kokoro"      # vozes por personagem = perfis do VoiceBox, independente do motor do canal
        feitos = {}
        if usar_vb:
            try:
                import copy
                tts = tts_mod or __import__("tts_voicebox")
                maxw = max(1, min(3, int((canal.get("tts") or {}).get("paralelismo", 2))))
                for perfil in sorted({x["perfil"] for x in pend}):
                    grupo = [x for x in pend if x["perfil"] == perfil]
                    cc = copy.deepcopy(canal); cc.setdefault("tts", {}).update(motor="voicebox", perfil=perfil)
                    log(f"   VoiceBox '{perfil}': {len(grupo)} trechos")
                    res = tts.narrar_lote([x["fala"] for x in grupo], cc, ganchos=[x["gancho"] for x in grupo], log=log, max_workers=maxw)
                    for x, r in zip(grupo, res): feitos[id(x)] = r
            except Exception as e:  # noqa
                if not (canal.get("tts") or {}).get("fallback_kokoro", True):
                    raise RuntimeError(f"VoiceBox falhou: {e}")
                log(f"   VoiceBox indisponível ({str(e)[:160]}); usando Kokoro (vozes pm_alex/pf_dora/pm_santa) nos trechos restantes.")
        kokoro = None
        for x in pend:
            if id(x) in feitos: am, tx = feitos[id(x)]
            else:
                kokoro = kokoro or cv.carregar_kokoro()
                vel = float(canal.get("velocidade", 1.0)) * (float(canal.get("velocidade_gancho", 1.0)) if x["gancho"] else 1.0)
                am, tx = kokoro.create(x["fala"], voice=x["kok"], speed=vel, lang=canal.get("idioma_tts", "pt-br"))
            sf.write(str(x["wav"]), _normaliza(np.asarray(am, dtype="float32")), tx)
    # ---- monta cena a cena e calcula tempos
    palavras, trechos, duracoes, base, wavs = [], [], [], 0.0, []
    for ci, c in enumerate(roteiro["cenas"], 1):
        partes, pos, taxa_c = [], 0.06, None
        mine = [x for x in itens if x["c"] == ci]
        sig = []
        for x in mine:
            a, tx = sf.read(str(x["wav"]), dtype="float32", always_2d=True); a = a.mean(axis=1)
            if not simular: a = _normaliza(a)
            taxa_c = taxa_c or tx; a = _taxa(a, tx, taxa_c)
            dur = len(a) / taxa_c
            ws = tempos.palavras_cena(x["t"]["texto"], dur, 0.0, x["wav"], x["wav"].with_suffix(".json"), usar_whisper=usar_whisper, log=log)
            i0 = len(palavras)
            for w in ws: palavras.append({"p": w["p"], "t0": round(base + pos + w["t0"], 3), "t1": round(base + pos + w["t1"], 3), "tr": len(trechos)})
            tr = {"cena": ci, "k": x["k"], "tipo": x["t"]["t"], "quem": x["t"].get("quem"), "texto": x["t"]["texto"], "slot": x["slot"],
                  "t0": round(base + pos, 3), "t1": round(base + pos + dur, 3), "i0": i0, "i1": len(palavras) - 1, "engaja": x["t"].get("engaja")}
            if x["t"]["t"] in ("fala", "pensamento"):
                env = envelope(a, taxa_c); tr["f0"] = int(round((base + pos) * FPS)); tr["env"] = env
            trechos.append(tr)
            gap = PAUSAS[x["t"]["pausa"]]
            partes.append(np.zeros(int(taxa_c * (pos if not partes else 0)), dtype="float32")); partes.append(a); partes.append(np.zeros(int(taxa_c * gap), dtype="float32"))
            pos += dur + gap
        fim = cv.PAUSA_GANCHO if ci == 1 else cv.PAUSA_CENA
        partes.append(np.zeros(int(taxa_c * fim), dtype="float32"))
        wav = pasta_audio / f"{ci:02d}.wav"; sf.write(str(wav), np.concatenate(partes), taxa_c)
        d = cv.duracao_arquivo(wav); duracoes.append(d); wavs.append(wav); base += d
    narr = Path(pasta) / "narracao.wav"
    (pasta_audio / "lista.txt").write_text("\n".join(f"file '{w.name}'" for w in wavs), encoding="utf-8")
    cv.rodar(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "lista.txt", "-c", "copy", str(narr.resolve())], cwd=pasta_audio)
    (Path(pasta) / "falas.json").write_text(json.dumps({"vozes": slots, "trechos": [{k: v for k, v in t.items() if k != "env"} for t in trechos]}, ensure_ascii=False, indent=1), encoding="utf-8")
    return dict(narracao=narr, duracoes=duracoes, palavras=palavras, trechos=trechos, slots=slots)
