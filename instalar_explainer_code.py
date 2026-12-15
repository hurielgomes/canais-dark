#!/usr/bin/env python3
"""Instala o motor explainer_code na Fabrica de Videos.

Funciona nas duas disposicoes:
  A) pacote em OUTRA pasta:   cd <pasta da Fabrica>  &&  python <pasta do pacote>\\instalar_explainer_code.py
  B) pacote ja copiado para dentro da Fabrica (mesma pasta):  python instalar_explainer_code.py

O que faz: copia criar_explainer.py, diretor_explainer.py, agente_explainer.py, o adapter e a pasta explainer_code/ (quando
estao em outro lugar), registra o motor em motores/catalogo.json (com backup) e roda `npm install` em explainer_code/.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = Path.cwd()
if not (RAIZ / "criar_video.py").is_file() or not (RAIZ / "motores" / "catalogo.json").is_file():
    sys.exit("Rode este script com a pasta atual sendo a raiz da Fabrica (onde esta criar_video.py).\n"
             f"Pasta atual: {RAIZ}")


def mesmo_arquivo(a: Path, b: Path) -> bool:
    try:
        return a.exists() and b.exists() and os.path.samefile(a, b)
    except OSError:
        return a.resolve() == b.resolve()


def copiar(origem: Path, destino: Path) -> str:
    if mesmo_arquivo(origem, destino):
        return "ja esta no lugar"
    destino.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copy2(origem, destino)
    except PermissionError:
        sys.exit(f"Nao consegui escrever {destino}: o arquivo esta aberto em outro programa. Feche-o (ou o terminal/Fabrica que o usa) e rode de novo.")
    return "copiado"


for nome in ("criar_explainer.py", "diretor_explainer.py", "agente_explainer.py"):
    print(f"  {nome}: {copiar(AQUI / nome, RAIZ / nome)}")
adapter = Path("motores") / "adapters" / "explainer_code.py"
print(f"  {adapter}: {copiar(AQUI / adapter, RAIZ / adapter)}")

destino = RAIZ / "explainer_code"
origem = AQUI / "explainer_code"
if origem.is_dir() and not mesmo_arquivo(origem, destino):
    shutil.copytree(origem, destino, dirs_exist_ok=True, ignore=shutil.ignore_patterns("node_modules", "jobs", "out"))
    print("  explainer_code/: copiada")
elif not destino.is_dir():
    sys.exit("A pasta explainer_code/ do pacote nao foi encontrada. Extraia o zip inteiro e rode o instalador de dentro dele.")
else:
    print("  explainer_code/: ja esta no lugar")
(destino / "jobs").mkdir(exist_ok=True)

cat_path = RAIZ / "motores" / "catalogo.json"
cat = json.loads(cat_path.read_text(encoding="utf-8-sig"))
entrada = json.loads((AQUI / "catalogo_entrada.json").read_text(encoding="utf-8"))
ids = [e["id"] for e in cat["engines"]]
if "explainer_code" in ids:
    cat["engines"][ids.index("explainer_code")] = entrada
    print("  catalogo: entrada explainer_code atualizada")
else:
    backup = cat_path.with_suffix(".json.bak_explainer")
    if not backup.exists():
        shutil.copy2(cat_path, backup)
    cat["engines"].append(entrada)
    print("  catalogo: entrada explainer_code adicionada (backup .bak_explainer)")
cat_path.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if shutil.which("node") is None:
    print("\nAVISO: Node.js 18+ nao encontrado. Instale em nodejs.org, abra um novo terminal e rode: cd explainer_code && npm install")
else:
    print("\n  instalando dependencias Node (so na primeira vez)...")
    subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=destino, check=True, shell=(os.name == "nt"))
print('\nPronto. Teste:  python criar_explainer.py arquivo-secreto "Teste" --simular --formatos 16x9 --so-direcao')
