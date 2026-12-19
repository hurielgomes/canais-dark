"""Instala o motor Stickman Ricks v2 na Fábrica.  Rode na raiz da Fábrica:  python instalar_stickman.py
Funciona de dois jeitos: (a) zip extraído em OUTRA pasta, ou (b) zip extraído DENTRO da Fábrica.
Não apaga nada: o que for substituído vai para backups/stickman_chatgpt_<data>/. Pode rodar mais de uma vez."""
import json, shutil, sys
from datetime import datetime
from pathlib import Path

AQUI, RAIZ = Path(__file__).resolve().parent, Path.cwd().resolve()
NOVOS = ("original", "motor", "exemplo", "INSTALAR.bat", "package.json", "node_modules")
if not (RAIZ / "criar_video.py").is_file() or not (RAIZ / "motores" / "catalogo.json").is_file():
    sys.exit("Rode este script dentro da pasta da Fábrica (onde fica criar_video.py).")

def move(origem, bk):
    if origem.exists():
        destino = bk / origem.relative_to(RAIZ); destino.parent.mkdir(parents=True, exist_ok=True)
        if destino.exists(): destino = destino.with_name(destino.name + "_" + datetime.now().strftime("%H%M%S%f"))
        shutil.move(str(origem), str(destino))

def eh_novo(p, marca):
    return p.is_file() and marca in p.read_text(encoding="utf-8", errors="ignore")

def restaurar_do_backup():
    """Caso o instalador antigo tenha movido os arquivos novos para o backup."""
    for bk in sorted((RAIZ / "backups").glob("stickman_chatgpt_*"), reverse=True):
        pasta = bk / "motores" / "stickman_ricks"
        if not (pasta / "motor" / "plano.py").is_file(): continue
        dest = RAIZ / "motores" / "stickman_ricks"; dest.mkdir(parents=True, exist_ok=True)
        for n in NOVOS:
            if (pasta / n).exists():
                (shutil.copytree if (pasta / n).is_dir() else shutil.copy)(pasta / n, dest / n, **({"dirs_exist_ok": True} if (pasta / n).is_dir() else {}))
        for rel, marca in (("motores/adapters/stickman_ricks.py", "criar_stickman.py"), ("criar_stickman.py", "Motor Stickman Ricks")):
            if eh_novo(bk / rel, marca): shutil.copy(bk / rel, RAIZ / rel)
        print("Arquivos novos restaurados de", bk); return True
    return False

bk = RAIZ / "backups" / f"stickman_chatgpt_{datetime.now():%Y%m%d_%H%M%S}"
bk.mkdir(parents=True, exist_ok=True)
motor_dir = RAIZ / "motores" / "stickman_ricks"

if AQUI == RAIZ:                                    # (b) arquivos já estão no lugar
    if not (motor_dir / "motor" / "plano.py").is_file() and not restaurar_do_backup():
        sys.exit("Não encontrei os arquivos do motor novo. Extraia o zip de novo e rode outra vez.")
    for item in list(motor_dir.iterdir()):          # sobras do motor antigo do ChatGPT
        if item.name not in NOVOS: move(item, bk)
    if not eh_novo(RAIZ / "motores" / "adapters" / "stickman_ricks.py", "criar_stickman.py"):
        sys.exit("O adaptador novo (motores/adapters/stickman_ricks.py) não está na pasta. Extraia o zip por cima de novo.")
else:                                               # (a) origem em outra pasta
    if not (AQUI / "motores" / "stickman_ricks" / "motor" / "plano.py").is_file():
        sys.exit("Pasta de origem incompleta: faltam os arquivos do motor.")
    for velho in ("motores/stickman_ricks", "motores/adapters/stickman_ricks.py", "criar_stickman.py"): move(RAIZ / velho, bk)
    shutil.copytree(AQUI / "motores" / "stickman_ricks", motor_dir)
    shutil.copy(AQUI / "motores" / "adapters" / "stickman_ricks.py", RAIZ / "motores" / "adapters" / "stickman_ricks.py")
    shutil.copy(AQUI / "criar_stickman.py", RAIZ / "criar_stickman.py")
    (RAIZ / "tests").mkdir(exist_ok=True)
    shutil.copy(AQUI / "tests" / "test_stickman_v2.py", RAIZ / "tests" / "test_stickman_v2.py")
    shutil.copy(AQUI / "LEIA-MOTOR-STICKMAN.md", RAIZ / "LEIA-MOTOR-STICKMAN.md")
    shutil.copy(AQUI / "conferir_sfx.py", RAIZ / "conferir_sfx.py")
    (RAIZ / "sfx").mkdir(exist_ok=True); shutil.copy(AQUI / "sfx" / "LEIA.txt", RAIZ / "sfx" / "LEIA.txt")

for nome in ("REPARAR_E_RETOMAR_STICKMAN.py", "STICKMAN_RICKS_TESTE_FINAL.txt"): move(RAIZ / nome, bk)
for t in (RAIZ / "tests").glob("test_stickman_ricks_*.py"): move(t, bk)

cat = RAIZ / "motores" / "catalogo.json"
shutil.copy(cat, bk / "catalogo.json")
d = json.loads(cat.read_text(encoding="utf-8-sig"))
achou = False
for e in d["engines"]:
    if e["id"] == "stickman":
        achou = True
        e.update(entrypoint="criar_stickman.py", status="active", formats=["9x16"],
                 description="Stickman no estilo Ricks Clips: roteiro e direção pelo MyHub (sem token), voz local, personagens do kit e cenários 3D toon no Blender. Cada ação e objeto da narração aparece na palavra certa.",
                 features=["ricksclips_style_kit_original", "roteiro_myhub_formula_ricks", "direcao_por_palavra", "elenco_cenarios_objetos_novos_por_video",
                           "blender_eevee_gpu_render", "voicebox_kokoro_audio", "legendas_lilita_one", "qa_motion_gate"],
                 limitations=["Somente 9x16.", "Exige Node.js 22+, Blender 4.2+, FFmpeg e Playwright (rode motores\\stickman_ricks\\INSTALAR.bat uma vez).",
                              "Render local: cerca de 1 s por frame com GPU (60 s de vídeo = 30 a 60 min)."])
        e.pop("render_mode", None)
if not achou: sys.exit("Entrada 'stickman' não encontrada em motores/catalogo.json.")
cat.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("Instalado. Backup do que foi substituído:", bk)
print("Próximo passo: execute motores\\stickman_ricks\\INSTALAR.bat (uma vez) e leia LEIA-MOTOR-STICKMAN.md")
