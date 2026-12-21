#!/usr/bin/env python3
"""Instala o motor Town 3D ("Nesta cidade...", estilo Roblox) na Fabrica de Videos (Canais Dark).

Uso (de dentro da raiz da Fabrica, onde esta criar_video.py):
    python <pasta-do-pacote>\\instalar_town_3d.py

O que faz (idempotente, com backup .bak_town3d dos arquivos alterados):
  1. copia criar_town.py, motores/adapters/town_3d.py e motores/town_3d/ (runtime Three.js, prompts, skill do MyHub)
  2. registra o motor em motores/catalogo.json e o recomenda nas categorias
  3. ui/index.html : icone do motor no seletor
  4. confere dependencias (playwright, pillow, numpy)
Nao altera app.py: o Town 3D nao tem opcoes extras alem das que a interface ja envia.
"""
import importlib.util
import json
import shutil
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = Path.cwd()
if not (RAIZ / "criar_video.py").is_file() or not (RAIZ / "motores" / "catalogo.json").is_file():
    sys.exit(f"Rode com a pasta atual sendo a raiz da Fabrica (onde esta criar_video.py).\nPasta atual: {RAIZ}")


def backup(p: Path):
    b = p.with_name(p.name + ".bak_town3d")
    if p.exists() and not b.exists():
        shutil.copy2(p, b)


print("1/4 copiando arquivos")
if AQUI.resolve() != RAIZ.resolve():
    for rel in ("criar_town.py", "motores/adapters/town_3d.py"):
        d = RAIZ / rel; d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(AQUI / rel, d); print(f"  {rel}")
    shutil.copytree(AQUI / "motores" / "town_3d", RAIZ / "motores" / "town_3d", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    print("  motores/town_3d/")

print("2/4 catalogo de motores")
cat_p = RAIZ / "motores" / "catalogo.json"
cat = json.loads(cat_p.read_text(encoding="utf-8-sig"))
entrada = json.loads((RAIZ / "motores" / "town_3d" / "catalogo_entry.json").read_text(encoding="utf-8"))
ids = [e.get("id") for e in cat["engines"]]
backup(cat_p)
if "town_3d" in ids:
    cat["engines"][ids.index("town_3d")] = entrada; print("  town_3d atualizado")
else:
    cat["engines"].append(entrada); print("  town_3d registrado")
cat_p.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")
cg_p = RAIZ / "motores" / "categorias.json"
if cg_p.is_file():
    cg = json.loads(cg_p.read_text(encoding="utf-8-sig")); mudou = False
    for c in cg.get("categories", []):
        if c.get("id") in ("humor", "curiosidades", "what_if", "economia", "como_funciona", "politica_institucional") and "town_3d" not in c.get("recommended_engines", []):
            c.setdefault("recommended_engines", []).append("town_3d"); mudou = True
    if mudou:
        backup(cg_p); cg_p.write_text(json.dumps(cg, ensure_ascii=False, indent=2), encoding="utf-8"); print("  categorias: Town 3D recomendado")

print("3/4 interface")
ui = RAIZ / "ui" / "index.html"
if ui.is_file():
    t = ui.read_text(encoding="utf-8")
    if "town_3d:" in t:
        print("  ui/index.html: ja atualizado.")
    elif "fern_3d:'🕵️'," in t:
        backup(ui); ui.write_text(t.replace("fern_3d:'🕵️',", "fern_3d:'🕵️',town_3d:'🏘️',", 1), encoding="utf-8"); print("  ui/index.html: icone adicionado (backup .bak_town3d).")
    elif "stickman:'🧍'," in t:
        backup(ui); ui.write_text(t.replace("stickman:'🧍',", "stickman:'🧍',town_3d:'🏘️',", 1), encoding="utf-8"); print("  ui/index.html: icone adicionado (backup .bak_town3d).")
    else:
        print("  ui/index.html: nao achei ICONES_MOTOR; o card do motor aparece mesmo assim (usa o icone do catalogo).")

print("4/4 dependencias")
faltam = [m for m in ("playwright", "PIL", "numpy") if importlib.util.find_spec(m) is None]
if faltam:
    print(f"  FALTAM no Python atual ({sys.executable}): {', '.join(faltam)}\n  Instale: \"{sys.executable}\" -m pip install playwright pillow numpy && \"{sys.executable}\" -m playwright install chromium")
else:
    print("  playwright, pillow e numpy ok.")
for prog in ("ffmpeg", "ffprobe"):
    print(f"  {prog}: " + ("ok" if shutil.which(prog) else "NAO ENCONTRADO no PATH"))
print("\nPronto. Reinicie a Fabrica (iniciar.bat) e atualize a pagina com Ctrl+F5. O motor 'Town 3D · Cidade Roblox' aparece na lista.")
