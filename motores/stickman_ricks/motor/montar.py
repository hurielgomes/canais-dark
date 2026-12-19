"""Monta o pacote de render a partir do kit original (sem alterá-lo), exporta os cartões, renderiza e finaliza."""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess, sys, wave
from pathlib import Path

MOTOR = Path(__file__).resolve().parent
KIT = MOTOR.parent / "original"
FPS = 30
GLOW = "format=gbrp,split[a][b];[b]curves=all='0/0 0.5/0 1/1',gblur=sigma=20[g];[a][g]blend=all_mode=screen:all_opacity=0.4,format=yuv420p"


def rodar(cmd, cwd, log, filtro=None):
    p = subprocess.Popen([str(c) for c in cmd], cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    fim = []
    for linha in p.stdout:
        linha = linha.rstrip()
        fim = (fim + [linha])[-25:]
        if filtro is None: log("   " + linha)
        else: filtro(linha)
    if p.wait() or any(x.startswith(("Traceback", "ERR ")) for x in fim):
        raise RuntimeError(f"{Path(str(cmd[0])).name} falhou:\n" + "\n".join(fim))


def achar_blender(cfg):
    cand = [os.environ.get("BLENDER_PATH"), cfg.get("blender_path"), r"C:\Blender\blender.exe"]
    pf = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation"
    cand += [str(p) for p in sorted(pf.glob("*/blender.exe"), reverse=True)] + [shutil.which("blender")]
    for c in cand:
        if c and Path(c).is_file(): return c
    raise RuntimeError("Blender não encontrado. Instale o Blender 4.2 ou superior, ou defina 'blender_path' no config.json.")


def preparar(plano, work):
    web, data, bl = work / "web", work / "data", work / "blender"
    novo = json.dumps(plano, ensure_ascii=False, sort_keys=True)
    marca = hashlib.sha1((novo + "".join(p.read_text(encoding="utf-8") for p in sorted(MOTOR.glob("*.*")) if p.suffix in (".py", ".js"))).encode()).hexdigest()
    arq = work / "plano.hash"
    if not arq.exists() or arq.read_text() != marca:          # mudou algo: nada de frames antigos
        for d in (work / "frames", data, work / "previa"):
            shutil.rmtree(d, ignore_errors=True)
    for d in (web, data, bl / "parts"):
        d.mkdir(parents=True, exist_ok=True)
    for n in ("export.html", "export_page.js", "motion.js"):
        shutil.copy(KIT / "blender" / "web" / n, web / n)
    shutil.copy(MOTOR / "story.js", web / "story.js")
    js = json.dumps({k: plano[k] for k in ("total", "xf", "shots", "quadros")}, ensure_ascii=False)
    (web / "plan.js").write_text("export default " + js + ";\n", encoding="utf-8")
    # elenco: toonbase + rick.js + rick_ext.js (mesma composição de tools/build_toon.py)
    partes = [KIT / "engine" / "web" / "toonbase.js", KIT / "characters" / "rick.js", KIT / "characters" / "rick_ext.js"]
    (web / "toon.js").write_text("\n".join(p.read_text(encoding="utf-8") for p in partes), encoding="utf-8")
    placas = {f"placa_{i}_{k}": [s["texto"], s["cor"]] for i, c in enumerate(plano["biblia"]["cenarios"]) for k, s in enumerate(c["placas"])}
    base = (KIT / "blender" / "web" / "textures.js").read_text(encoding="utf-8")
    (web / "textures.js").write_text(base + f"""
for (const [n, [texto, cor]] of Object.entries({json.dumps(placas, ensure_ascii=False)})) TEXTURES[n] = () => C(1024, 320, (g, w, h) => {{
  g.fillStyle = cor; g.fillRect(0, 0, w, h); g.strokeStyle = '#f0c75a'; g.lineWidth = 18; g.strokeRect(16, 16, w - 32, h - 32);
  let L = [texto];                                         // texto longo quebra em 2 linhas, no espaço mais perto do meio
  if (texto.length > 16 && texto.includes(' ')) {{ let m = texto.length / 2, best = -1, bd = 1e9;
    for (let i = 0; i < texto.length; i++) if (texto[i] === ' ' && Math.abs(i - m) < bd) {{ bd = Math.abs(i - m); best = i; }}
    L = [texto.slice(0, best), texto.slice(best + 1)]; }}
  let s = 150; const larg = () => Math.max(...L.map(l => g.measureText(l).width));
  do {{ g.font = 'bold ' + s + 'px sans-serif'; s -= 4; }} while ((larg() > w - 110 || s * L.length * 1.08 > h - 70) && s > 20);
  g.fillStyle = '#fff'; g.strokeStyle = '#1c1410'; g.lineWidth = 12; g.lineJoin = 'round'; g.textAlign = 'center'; g.textBaseline = 'middle';
  const passo = (s + 4) * 1.08;
  L.forEach((l, i) => {{ const y = h / 2 + 6 + (i - (L.length - 1) / 2) * passo; g.strokeText(l, w / 2, y); g.fillText(l, w / 2, y); }}); }});
""", encoding="utf-8")
    (data / "plan.json").write_text(json.dumps({k: v for k, v in plano.items() if k != "quadros"}, ensure_ascii=False), encoding="utf-8")
    for p in (KIT / "blender" / "parts").glob("*.py"):
        if not p.name.startswith("d_"): shutil.copy(p, bl / "parts" / p.name)
    shutil.copy(MOTOR / "cenarios.py", bl / "parts" / "d_sets_story.py")
    cena = "\n".join(p.read_text(encoding="utf-8") for p in sorted((bl / "parts").glob("*.py")))
    # compatibilidade: o nome do EEVEE muda entre Blender 4.2-4.5 e 5.x
    for nome in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        cena = cena.replace(f"    S.render.engine = '{nome}'\n",
                            "    try: S.render.engine = 'BLENDER_EEVEE_NEXT'\n    except TypeError: S.render.engine = 'BLENDER_EEVEE'\n")
    (bl / "scene.py").write_text(cena, encoding="utf-8")
    arq.write_text(marca)


def exportar(plano, work, log):
    if (work / "data" / "frames.json").exists():
        return
    node = shutil.which("node")
    if not node: raise RuntimeError("Node.js não encontrado no PATH.")
    if not (MOTOR.parent / "node_modules" / "playwright").is_dir():
        raise RuntimeError("Playwright (Node) ausente: execute motores\\stickman_ricks\\INSTALAR.bat")
    rodar([node, KIT / "blender" / "export.mjs", "data"], work, log)


def render(blender, work, frames, saida, motor, escala, amostras, log):
    motor = os.environ.get("STICKMAN_ENGINE", motor)
    pre = [blender] if Path(blender).stem.lower().startswith("python") else [blender, "-b", "-P"]
    total = len(frames); feitos = [0]
    def filtro(l):
        if l.startswith(("frame ", "done ")) or "Error" in l or l.startswith("Traceback") or l.startswith("  File"):
            log("   " + l)
        if l.startswith("frame "):
            log(f"   [9x16] plano {int(l.split()[1])}/{frames[-1] + 1}")
    esp = ",".join(map(str, frames)) if frames != list(range(frames[0], frames[-1] + 1)) else f"{frames[0]}-{frames[-1]}"
    cmd = pre + ["scene.py", "--", "--data", work / "data", "--out", saida, "--frames", esp, "--engine", motor,
                 "--scale", escala, "--samples", amostras, "--aspect", "9:16", "--resume"]
    for tentativa in (1, 2, 3):
        try:
            rodar(cmd, work / "blender", log, filtro)
        except RuntimeError as e:
            if tentativa == 3: raise
            log(f"   Blender parou ({str(e)[-200:]}); retomando de onde parou...")
        if all((saida / f"f{f:04d}.jpg").is_file() for f in frames):
            return
    raise RuntimeError("Render incompleto. Rode de novo com --projeto para retomar.")


def folha(work, saida_previa, destino, log):
    work, saida_previa, destino = Path(work).resolve(), Path(saida_previa).resolve(), Path(destino).resolve()
    imgs = sorted(saida_previa.glob("f*.jpg"))
    lista = work / "previa.txt"
    lista.write_text("".join(f"file '{p.as_posix()}'\nduration 1\n" for p in imgs), encoding="utf-8")
    col = 6; lin = -(-len(imgs) // col)
    rodar(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lista, "-vf", f"scale=270:480,tile={col}x{lin}", "-frames:v", "1", "-q:v", "3", destino], work, log)


ROTULO = {"numero": "&H0000E5FF", "regra": "&H00FFE035", "errado": "&H00303BFF", "certo": "&H0058D034"}


def _ts(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def legendas(palavras, work, log, rotulos=()):
    (work / "words.json").write_text(json.dumps([{"w": p["p"], "s": p["t0"], "e": p["t1"]} for p in palavras], ensure_ascii=False), encoding="utf-8")
    # captions.py do kit lê o JSON com a codificação do sistema: força UTF-8 no Windows
    rodar([sys.executable, "-X", "utf8", KIT / "tools" / "captions.py", "words.json", "captions.ass"], work, log)
    shutil.copytree(KIT / "tools" / "fonts", work / "fonts", dirs_exist_ok=True)
    if rotulos:                                           # números/regras/vereditos grandes no topo (opcional; fica fora do kit)
        ass = (work / "captions.ass").read_text(encoding="utf-8")
        estilos = "".join(f"Style: R_{k},Lilita One,150,{c},&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,2,0,1,11,4,8,40,40,330,1\n" for k, c in ROTULO.items())
        ass = ass.replace("\n[Events]", "\n" + estilos + "\n[Events]", 1) if "\n\n[Events]" not in ass else ass.replace("\n\n[Events]", "\n" + estilos + "\n[Events]", 1)
        for r in rotulos:
            ass += (f"Dialogue: 5,{_ts(r['t0'])},{_ts(r['t1'])},R_{r['estilo']},,0,0,0,,"
                    r"{\fad(60,180)\fscx55\fscy55\t(0,130,\fscx114\fscy114)\t(130,240,\fscx100\fscy100)}" + r["texto"].upper() + "\n")
        (work / "captions.ass").write_text(ass, encoding="utf-8")
        log(f"   {len(rotulos)} rótulos na tela")


CATEGORIAS_SFX = {"whoosh": "transição, mergulho, cartão final", "pop": "rótulos e exclamação", "ding": "LIKE / HYPE (cai para pop se faltar)",
                  "impacto": "batida, queda, tremor", "moeda": "moedas e notas", "brilho": "faíscas"}


def _arquivos_sfx(pastas):
    return [p for d in pastas if Path(d).is_dir() for p in sorted(Path(d).iterdir()) if p.suffix.lower() in (".wav", ".mp3", ".ogg", ".m4a")]


def _sfx(plano, pastas, extras=None):
    """Efeitos sonoros REAIS (regra do kit): arquivos whoosh*/pop*/ding*/impacto*/moeda*/brilho* de uma pasta sfx. Sem arquivos, sem efeito."""
    arquivos = _arquivos_sfx(pastas)
    def pega(prefixos, n):
        for pref in prefixos:
            cand = [a for a in arquivos if a.stem.lower().startswith(pref)]
            if cand: return cand[n % len(cand)]
        return None
    mapa = {"moedas": "moeda", "notas": "moeda", "impacto": "impacto", "tremor": "impacto", "exclamacao": "pop", "faiscas": "brilho", "fumaca": "whoosh", "suor": "pop"}
    cues = [(s["a"] / FPS, pega(("whoosh",), i), .2) for i, s in enumerate(plano["shots"]) if i % 3 == 1]
    cues += [(e["f0"] / FPS, pega((mapa[e["tipo"]],), i), .3) for i, l in enumerate(plano["efeitos"].values()) for e in l]
    for i, r in enumerate(plano.get("rotulos", [])):
        cues.append((r["t0"], pega(("ding", "pop") if r["texto"] in ("LIKE", "HYPE") else ("pop",), i), .3))
    for i, a in enumerate(plano.get("acoes", [])):
        cues.append((a["t0"], pega(("impacto",) if a["tipo"] == "cair" else ("whoosh",), i), .32))
    if (extras or {}).get("cartao"):
        cues.append((extras["cartao"]["t0"], pega(("whoosh", "pop"), 0), .26))
    return sorted([c for c in cues if c[1]], key=lambda c: c[0])[:120]


def finalizar(plano, work, narracao, musica, pastas_sfx, destino, log, extras=None):
    total = plano["total"] / FPS
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", "frames/f%04d.jpg", "-i", Path(narracao).resolve()]
    # voz comprimida; música ~20 dB abaixo; master -14 LUFS / TP -2 (RULEBOOK C)
    audio = ["[1:a]acompressor=threshold=0.09:ratio=3:attack=5:release=80:makeup=2,apad[v]"]
    extras = extras or {}
    imagens = [(k, extras[k]) for k in ("marca", "cartao") if extras.get(k)]        # PNGs que entram como camadas por cima do vídeo
    for _, e in imagens:
        cmd += ["-framerate", "30", "-loop", "1", "-i", Path(e["png"]).resolve()]
    nomes, n = ["[v]"], 2 + len(imagens)
    if musica:
        cmd += ["-stream_loop", "-1", "-i", Path(musica).resolve()]
        audio.append(f"[{n}:a]loudnorm=I=-34:TP=-6[m]"); nomes.append("[m]"); n += 1
    cues = _sfx(plano, pastas_sfx, extras)
    for i, (t, arq, vol) in enumerate(cues):
        cmd += ["-i", arq.resolve()]
        ms = int(t * 1000); audio.append(f"[{n}:a]volume={vol},adelay={ms}|{ms}[x{i}]"); nomes.append(f"[x{i}]"); n += 1
    audio.append("".join(nomes) + f"amix=inputs={len(nomes)}:duration=longest:normalize=0,loudnorm=I=-14:TP=-2:LRA=7,aresample=48000[a]")
    if not cues: log("   sem efeitos sonoros: coloque arquivos em canais/<canal>/sfx (veja sfx/LEIA.txt); o vídeo sai só com voz e música.")
    else: log(f"   {len(cues)} efeitos sonoros aplicados")
    video = f"[0:v]{GLOW},ass=captions.ass:fontsdir=fonts[b0]"; ultimo = "b0"; fim_marca = None
    cartao = extras.get("cartao")
    for i, (nome, e) in enumerate(imagens):
        idx, saida = 2 + i, ("vid" if i == len(imagens) - 1 else f"b{i + 1}")
        if nome == "marca":                                                   # marca d'água em todo o vídeo, menos durante o encerramento
            cond = f":enable='lt(t,{cartao['t0']:.3f})'" if cartao else ""
            video += f";[{idx}:v]format=rgba[m{i}];[{ultimo}][m{i}]overlay=0:0:format=auto{cond}[{saida}]"
        else:                                                                 # cartão entra com fade e sobe 70 px
            t0 = e["t0"]
            video += (f";[{idx}:v]format=rgba,fade=t=in:st={t0:.3f}:d=0.4:alpha=1[c{i}];"
                      f"[{ultimo}][c{i}]overlay=x=0:y='max(0,({t0:.3f}+0.45-t))*70':format=auto[{saida}]")
        ultimo = saida
    if not imagens: video = video.replace("[b0]", "[vid]")
    grafo = video + ";" + ";".join(audio)
    cmd += ["-filter_complex", grafo, "-map", "[vid]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", Path(destino).resolve()]
    rodar(cmd, work, log)
