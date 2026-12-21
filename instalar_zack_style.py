"""Instala o motor Zack Style 3D na Fábrica.  Rode na raiz da Fábrica (onde fica criar_video.py):  python instalar_zack_style.py

Funciona de dois jeitos: (a) zip extraído DENTRO da Fábrica (por cima), ou (b) zip extraído em OUTRA pasta (copia os arquivos).
Não apaga nada: o que for alterado (catalogo.json, categorias.json, ui/index.html) vai para backups/zack_style_<data>/.
Pode rodar mais de uma vez (idempotente). Não precisa instalar nada novo: usa o mesmo Playwright/FFmpeg do Fern 3D."""
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

AQUI, RAIZ = Path(__file__).resolve().parent, Path.cwd().resolve()
if not (RAIZ / "criar_video.py").is_file() or not (RAIZ / "motores" / "catalogo.json").is_file():
    sys.exit("Rode este script dentro da pasta da Fábrica (onde fica criar_video.py).")
if not (RAIZ / "motores" / "fern_3d" / "runtime" / "three.min.js").is_file():
    sys.exit("O motor Fern 3D não está instalado (o Zack Style reaproveita o three.min.js e o servidor de render dele).")

ARQUIVOS = ["criar_zack.py", "motores/adapters/zack_style.py", "tests/test_zack_style.py", "LEIA-MOTOR-ZACK-STYLE.md"]
PASTAS = ["motores/zack_style"]
bk = RAIZ / "backups" / f"zack_style_{datetime.now():%Y%m%d_%H%M%S}"
bk.mkdir(parents=True, exist_ok=True)


def guardar(rel):
    f = RAIZ / rel
    if f.is_file():
        dest = bk / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dest)


if AQUI != RAIZ:                                  # (b) origem em outra pasta
    for rel in ARQUIVOS:
        if not (AQUI / rel).is_file():
            sys.exit(f"Pasta de origem incompleta: falta {rel}")
        guardar(rel)
        (RAIZ / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(AQUI / rel, RAIZ / rel)
    for rel in PASTAS:
        if (RAIZ / rel).exists():
            shutil.move(str(RAIZ / rel), str(bk / rel))
        shutil.copytree(AQUI / rel, RAIZ / rel)
for rel in ARQUIVOS + [p + "/spec.py" for p in PASTAS]:
    if not (RAIZ / rel).is_file():
        sys.exit(f"Arquivo do motor não encontrado: {rel}. Extraia o zip por cima da Fábrica e rode de novo.")

# ---- catalogo de motores
cat = RAIZ / "motores" / "catalogo.json"
guardar("motores/catalogo.json")
d = json.loads(cat.read_text(encoding="utf-8-sig"))
entrada = json.loads((RAIZ / "motores" / "zack_style" / "catalogo_entry.json").read_text(encoding="utf-8"))
d["engines"] = [e for e in d["engines"] if e.get("id") != "zack_style"] + [entrada]
cat.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# ---- categorias recomendadas
cats = RAIZ / "motores" / "categorias.json"
guardar("motores/categorias.json")
c = json.loads(cats.read_text(encoding="utf-8-sig"))
alvo = {"curiosidades", "what_if", "como_funciona", "educacao", "engenharia", "tecnologia", "historia"}
for x in c.get("categories", []):
    if x.get("id") in alvo and "zack_style" not in x.get("recommended_engines", []):
        x.setdefault("recommended_engines", []).append("zack_style")
cats.write_text(json.dumps(c, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# ---- icone na interface (o motor ja aparece sozinho na grade; isto so cobre o icone do cabecalho)
ui = RAIZ / "ui" / "index.html"
if ui.is_file():
    t = ui.read_text(encoding="utf-8")
    if "zack_style:" not in t and "fern_3d:'🕵️'" in t:
        guardar("ui/index.html")
        ui.write_text(t.replace("fern_3d:'🕵️'", "fern_3d:'🕵️',zack_style:'🏗️'", 1), encoding="utf-8")
        print("Ícone do motor adicionado em ui/index.html.")
    elif "zack_style:" not in t:
        print("Aviso: não achei ICONES_MOTOR em ui/index.html; o motor aparece na grade com o ícone do catálogo.")

print("Zack Style 3D instalado. Backup do que foi alterado:", bk)
print("Reinicie a Fábrica (iniciar.bat), escolha o motor \"Zack Style 3D Explicativo\" e digite o tema.")
print("Teste rápido sem MyHub: python criar_zack.py exemplo \"teste\" --simular --rascunho")
print("Leia LEIA-MOTOR-ZACK-STYLE.md")
