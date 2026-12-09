"""Factory runner: generate a real script + VoiceBox/Kokoro narration, then render
it through the supplied Ricksclips browser exporter and Blender toon stage.
"""
from __future__ import annotations
import argparse, json, os, re, shutil, subprocess, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "interpreter"))

from script_interpreter import interpret
from dynamic_project import prepare_dynamic_workspace


def emit(s: str) -> None: print(s, flush=True)


def run(cmd: list[str], cwd: Path, env=None) -> None:
    emit("$ " + subprocess.list2cmdline([str(x) for x in cmd]))
    p = subprocess.Popen([str(x) for x in cmd], cwd=str(cwd), env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    assert p.stdout is not None
    for line in p.stdout:
        if line.strip(): emit(line.rstrip())
    code = p.wait()
    if code: raise RuntimeError(f"Processo terminou com código {code}: {cmd[0]}")


def find_blender() -> str | None:
    env = os.environ.get("BLENDER_PATH")
    candidates = [env, r"C:\Blender\blender.exe"]
    pf = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    candidates += [str(p / "blender.exe") for p in sorted((pf / "Blender Foundation").glob("Blender */blender.exe"), reverse=True)]
    candidates += [shutil.which("blender")]
    for c in candidates:
        if c and Path(c).is_file(): return str(Path(c).resolve())
    return None


def safe_slug(s: str, fallback="stickman") -> str:
    t = unicodedata.normalize("NFKD", str(s or "")); t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^a-zA-Z0-9_-]+", "_", t).strip("_-").lower()
    return (t[:48] or fallback)


def make_ass(roteiro: dict, durations: list[float], destination: Path) -> None:
    def ts(t): return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
    head = """[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: W,Lilita One,104,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,9,3,5,40,40,0,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"""
    rows=[]; cursor=0.0
    for i, scene in enumerate(roteiro.get("cenas", [])):
        dur=float(durations[i]) if i<len(durations) else max(1.5,len(scene.get("narracao", "").split())/2.7)
        # Hold the last word to the end of its scene; timing is distributed by syllable weight.
        words=re.findall(r"\S+", str(scene.get("narracao") or ""))
        weights=[max(1,len(re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w))) for w in words]
        total=sum(weights) or 1; t=cursor+0.12
        for w,weight in zip(words,weights):
            d=max(.08,(dur-.3)*weight/total); end=t+d
            rows.append(f"Dialogue: 0,{ts(t)},{ts(end)},W,,0,0,0,,{{\\pos(540,1250)\\fscx88\\fscy88\\t(0,70,\\fscx100\\fscy100)}}{w}")
            t=end
        cursor += dur
    destination.write_text(head+"\n".join(rows)+"\n",encoding="utf-8")


def create_delivery(projects_root: Path, canal: str, title: str, job_id: str, source: Path, roteiro: dict, categoria: str):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,60}", canal): raise ValueError("Nome de canal inválido.")
    channel=(projects_root/canal).resolve()
    if projects_root.resolve() not in channel.parents: raise ValueError("Canal fora de projetos/.")
    folder=channel/f"stickman_{safe_slug(title)}_{safe_slug(job_id,'job')[-12:]}"
    out=folder/"saida"; out.mkdir(parents=True,exist_ok=True)
    target=out/f"{safe_slug(title)}_9x16.mp4"; shutil.copy2(source,target)
    meta={**roteiro,"categoria":categoria,"motor":"stickman","formato":"9x16","job_id":str(job_id),"visual_style":"ricksclips"}
    (folder/"roteiro.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (folder/"publicacao.txt").write_text(f"{title}\nVídeo produzido pelo motor Stickman Ricksclips.\n",encoding="utf-8")
    return folder,target


def main() -> int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--job-id",default="stickman")
    ap.add_argument("--canal",required=True)
    ap.add_argument("--tema",required=True)
    ap.add_argument("--categoria",default="curiosidades")
    ap.add_argument("--duracao",type=int,default=0)
    ap.add_argument("--simular",action="store_true")
    ap.add_argument("--render-mode",choices=["blender"],default="blender",help="Usa o pipeline original Ricksclips: exportação Three.js + render Blender/EEVEE.")
    args=ap.parse_args()
    import criar_video as cv
    if not shutil.which("ffmpeg"): raise RuntimeError("FFmpeg não encontrado no PATH.")
    node=shutil.which("node")
    if not node: raise RuntimeError("Node.js não encontrado no PATH.")
    blender=find_blender()
    if not blender: raise RuntimeError("Blender não encontrado. O pipeline original Ricksclips exige Blender 4.x (EEVEE).")
    project_base=ROOT/"projetos"/"stickman_ricks"/"teste-stickman"
    if not (project_base/"node_modules"/"playwright").is_dir(): raise RuntimeError("Playwright não está instalado em projetos/stickman_ricks/teste-stickman. Execute npm install playwright nessa pasta.")
    original=ROOT/"motores"/"stickman_ricks"/"original"
    if not (original/"blender"/"parts"/"f_drive.py").is_file(): raise RuntimeError("Kit Ricksclips/Blender ausente em motores/stickman_ricks/original.")
    emit("[1/5] Gerando roteiro com o provedor já configurado na Fábrica")
    cfg=cv.carregar_config(); canal=cv.carregar_canal(args.canal)
    cv.PAUSA_CENA=float(canal.get("pausa_entre_cenas", cv.PAUSA_CENA))
    cv.PAUSA_GANCHO=float(canal.get("pausa_gancho", cv.PAUSA_GANCHO))
    duration=args.duracao or int(canal.get("duracao_alvo_segundos",45))
    anteriores=cv.titulos_anteriores(args.canal, Path(""))
    roteiro=cv.gerar_roteiro(canal,args.tema,duration,anteriores,cfg,args.categoria)
    roteiro=cv.validar_roteiro(roteiro)
    emit(f"titulo: {roteiro.get('titulo','Stickman')} ({len(roteiro['cenas'])} cenas)")
    emit("[2/5] Gerando narração pelo VoiceBox/Kokoro da configuração do canal")
    slug=safe_slug(args.job_id)
    job_root=ROOT/"projetos"/"stickman_ricks"/"jobs"/slug
    if job_root.exists(): shutil.rmtree(job_root)
    job_root.mkdir(parents=True)
    (job_root/"roteiro.json").write_text(json.dumps(roteiro,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (job_root/"script.txt").write_text("\n".join(c["narracao"] for c in roteiro["cenas"]),encoding="utf-8")
    narration,durations=cv.gerar_voz(roteiro,job_root,canal,args.simular)
    board=interpret(roteiro)
    if len(board["scenes"]) != len(durations): raise RuntimeError("A quantidade de cenas do storyboard não corresponde às faixas de narração.")
    cursor=0
    for i,(scene,seconds) in enumerate(zip(board["scenes"],durations)):
        frames=max(45,int(round(float(seconds)*30)))
        scene["duration_frames"]=frames; scene["start_frame"]=cursor; scene["end_frame"]=cursor+frames-1
        scene["duration_seconds"]=round(float(seconds),3); cursor+=frames
    board["total_frames"]=cursor; board["duration_seconds"]=round(cursor/30,3)
    (job_root/"storyboard.json").write_text(json.dumps(board,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    emit(f"Storyboard: {len(board['scenes'])} cenas | {cursor} frames | {cursor/30:.1f}s")
    emit("[3/5] Preparando a mesma história para os renderizadores selecionados")
    # Shared audio mix and captions are created once and reused by both renderers.
    total=int(board["total_frames"])
    work=job_root/"render_work"; work.mkdir(parents=True,exist_ok=True)
    if args.render_mode in ("blender","both"):
        total,blender_work=prepare_dynamic_workspace(project_base,original,board,durations)
        work=blender_work
    music=cv.escolher_musica(canal,job_root)
    if music:
        run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(narration),"-stream_loop","-1","-i",str(music),
             "-filter_complex","[0:a]volume=1.0[v];[1:a]volume=0.10[m];[v][m]amix=inputs=2:duration=first:dropout_transition=2[a]",
             "-map","[a]","-c:a","pcm_s16le",str(work/"mix.wav")],work)
    else: shutil.copy2(narration,work/"mix.wav")
    captions=work/"captions.ass"; make_ass(roteiro,durations,captions)
    fonts=original/"tools"/"fonts"
    (work/"fonts").mkdir(exist_ok=True)
    if fonts.is_dir(): shutil.copytree(fonts,work/"fonts",dirs_exist_ok=True)
    render_modes=["blender"]
    outputs=[]
    for mode in render_modes:
        emit(f"[4/5] Renderizando {total} frames — {mode.upper()} (9:16)")
        frames_dir=work/"frames_browser" if mode=="browser" else work/"frames"
        frames_dir.mkdir(parents=True,exist_ok=True)
        # The original kit is a combined pipeline: Three.js exports camera/character
        # cards, then Blender/EEVEE renders the authored 3D sets. Do not render a
        # separate simplified Browser scene here.
        run([node,"export.mjs","data"],work)
        run([sys.executable,"build.py"],work/"blender")
        run([blender,"-b","-P","scene.py","--","--data","../data","--out","../frames","--frames",f"0-{total-1}","--aspect","9:16","--engine","EEVEE","--samples","16"],work/"blender")
        missing=[i for i in range(total) if not (frames_dir/f"f{i:04d}.jpg").is_file()]
        if missing: raise RuntimeError(f"Render {mode} incompleto: faltam {len(missing)} frames; primeiro ausente {missing[0]}.")
        emit(f"[5/5] Montando MP4 final — {mode.upper()}")
        rendered=job_root/"renders"; rendered.mkdir(exist_ok=True)
        raw=rendered/f"{slug}_{mode}.mp4"
        ass_path=str(captions).replace("\\","/").replace(":","\\:")
        fonts_path=str(work/"fonts").replace("\\","/").replace(":","\\:")
        vf=f"format=gbrp,split[a][b];[b]curves=all='0/0 0.5/0 1/1',gblur=sigma=20[g];[a][g]blend=all_mode=screen:all_opacity=0.4,format=yuv420p,ass='{ass_path}':fontsdir='{fonts_path}'"
        run(["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","30","-i",str(frames_dir/"f%04d.jpg"),"-i",str(work/"mix.wav"),"-filter_complex",f"[0:v]{vf}[v]","-map","[v]","-map","1:a","-c:v","libx264","-preset","medium","-crf","18","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",str(raw)],work)
        if not raw.is_file() or raw.stat().st_size<100_000: raise RuntimeError(f"MP4 {mode} não foi criado corretamente.")
        folder,target=create_delivery(ROOT/"projetos",args.canal,roteiro.get("titulo","Stickman"),f"{slug}_{mode}",raw,roteiro,args.categoria)
        meta=json.loads((folder/"roteiro.json").read_text(encoding="utf-8")); meta["render_mode"]=mode; meta["render_fps"]=30; meta["render_frames"]=total
        (folder/"roteiro.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        outputs.append(str(target))
    emit("\nENTREGAS:\n"+"\n".join(outputs))
    return 0

if __name__=="__main__":
    try: raise SystemExit(main())
    except Exception as exc:
        emit(f"ERRO: {exc}"); raise SystemExit(2)
