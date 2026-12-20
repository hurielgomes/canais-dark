#!/usr/bin/env python3
"""Instala o motor Fern 3D na Fabrica de Videos (Canais Dark).

Uso (de dentro da raiz da Fabrica, onde esta criar_video.py):
    python <pasta-do-pacote>\\instalar_fern_3d.py

O que faz (idempotente, com backup .bak_fern3d dos arquivos alterados):
  1. copia criar_fern.py, motores/adapters/fern_3d.py e motores/fern_3d/ (runtime Three.js, prompts, skill do MyHub)
  2. registra o motor em motores/catalogo.json e o recomenda nas categorias
  3. app.py  : repassa a opcao "ambiente" do job
  4. ui/index.html : seletor "Ambiente 3D" + icone do motor
  5. confere dependencias (playwright, pillow, numpy)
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
    b = p.with_name(p.name + ".bak_fern3d")
    if p.exists() and not b.exists():
        shutil.copy2(p, b)


def patch(p: Path, marcador: str, trocas: list[tuple[str, str]], nome: str):
    if not p.is_file():
        print(f"  {nome}: arquivo nao encontrado, pulado."); return
    t = p.read_text(encoding="utf-8")
    if marcador in t:
        print(f"  {nome}: ja atualizado."); return
    novo, falhou = t, []
    for a, b in trocas:
        if a in novo:
            novo = novo.replace(a, b, 1)
        else:
            falhou.append(a[:70])
    if falhou:
        print(f"  {nome}: ATENCAO, nao achei o trecho: {falhou}. Seu arquivo mudou; veja LEIA-ME.md (aplicacao manual).")
        if len(falhou) == len(trocas):
            return
    backup(p)
    p.write_text(novo, encoding="utf-8")
    print(f"  {nome}: atualizado (backup .bak_fern3d).")


print("1/5 copiando arquivos")
for rel in ("criar_fern.py", "motores/adapters/fern_3d.py"):
    d = RAIZ / rel; d.parent.mkdir(parents=True, exist_ok=True)
    if AQUI.resolve() != RAIZ.resolve():
        shutil.copy2(AQUI / rel, d)
    print(f"  {rel}")
if AQUI.resolve() != RAIZ.resolve():
    shutil.copytree(AQUI / "motores" / "fern_3d", RAIZ / "motores" / "fern_3d", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
print("  motores/fern_3d/")

print("2/5 catalogo de motores")
cat_p = RAIZ / "motores" / "catalogo.json"
cat = json.loads(cat_p.read_text(encoding="utf-8-sig"))
entrada = json.loads((AQUI / "motores" / "fern_3d" / "catalogo_entry.json").read_text(encoding="utf-8"))
ids = [e.get("id") for e in cat["engines"]]
if "fern_3d" in ids:
    cat["engines"][ids.index("fern_3d")] = entrada; print("  fern_3d atualizado")
else:
    backup(cat_p); cat["engines"].append(entrada); print("  fern_3d registrado")
cat_p.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding="utf-8")
cg_p = RAIZ / "motores" / "categorias.json"
if cg_p.is_file():
    cg = json.loads(cg_p.read_text(encoding="utf-8-sig")); mudou = False
    for c in cg.get("categories", []):
        if c.get("id") in ("curiosidades", "historia", "documentario", "tecnologia", "economia") and "fern_3d" not in c.get("recommended_engines", []):
            c.setdefault("recommended_engines", []).append("fern_3d"); mudou = True
    if mudou:
        backup(cg_p); cg_p.write_text(json.dumps(cg, ensure_ascii=False, indent=2), encoding="utf-8"); print("  categorias: Fern 3D recomendado")

print("3/5 app.py")
patch(RAIZ / "app.py", "fern_3d", [(
    '"diretor": str(opc.get("diretor") or "agente") if motor == "explainer_code" else str(opc.get("diretor") or ""),',
    '"diretor": str(opc.get("diretor") or "agente") if motor == "explainer_code" else str(opc.get("diretor") or ""),\n'
    '            "ambiente": str(opc.get("ambiente") or "auto") if motor == "fern_3d" else "",')], "app.py")

print("4/5 ui/index.html")
patch(RAIZ / "ui" / "index.html", "fern-ambiente", [
    ("#explainer-style-wrap[hidden]{display:none}", "#explainer-style-wrap[hidden]{display:none}\n#fern-options-wrap[hidden]{display:none}"),
    ('<div id="motor-alerta" class="motor-alerta">',
     '<div class="config-grid" id="fern-options-wrap" hidden>\n        <label>Ambiente 3D (Fern)<select id="fern-ambiente" aria-label="Ambiente 3D do Fern">'
     '<option value="auto">Autom\u00e1tico (a IA escolhe pelo tema)</option><option value="cofre">Cofre / banco / joalheria</option>'
     '<option value="servidores">Servidores / ciberataque</option><option value="industrial">Usina / f\u00e1brica / reator</option>'
     '<option value="museu">Museu / galeria de arte</option><option value="armazem">Armaz\u00e9m / carga / aeroporto</option>'
     '<option value="prisao">Pris\u00e3o / fuga</option><option value="bunker">Bunker / guerra / hist\u00f3ria militar</option></select></label>\n      </div>\n      <div id="motor-alerta" class="motor-alerta">'),
    ("diretor:motorSelecionado==='explainer_code'?'agente':undefined,", "diretor:motorSelecionado==='explainer_code'?'agente':undefined,ambiente:motorSelecionado==='fern_3d'?($('#fern-ambiente')?.value||'auto'):undefined,"),
    ("const styleWrap=$('#explainer-style-wrap');if(styleWrap)styleWrap.hidden=atual?.id!=='explainer_code';",
     "const styleWrap=$('#explainer-style-wrap');if(styleWrap)styleWrap.hidden=atual?.id!=='explainer_code';const fernWrap=$('#fern-options-wrap');if(fernWrap)fernWrap.hidden=atual?.id!=='fern_3d';"),
    ("stickman:'🧍',", "stickman:'🧍',fern_3d:'🕵️',"),
], "index.html")

# atualizacao de quem ja tinha instalado: acrescenta a opcao Bunker no seletor
_ui = RAIZ / "ui" / "index.html"
if _ui.is_file():
    _t = _ui.read_text(encoding="utf-8")
    if "fern-ambiente" in _t and 'value="bunker"' not in _t and '<option value="prisao">' in _t:
        import re as _re
        _t2 = _re.sub(r'(<option value="prisao">[^<]*</option>)', lambda m: m.group(1) + '<option value="bunker">Bunker / guerra / história militar</option>', _t, count=1)
        backup(_ui); _ui.write_text(_t2, encoding="utf-8"); print("  index.html: opcao Bunker adicionada.")

print("5/5 dependencias do Python que roda a Fabrica")
falta = [m for m, pip in (("playwright", "playwright"), ("PIL", "pillow"), ("numpy", "numpy")) if importlib.util.find_spec(m) is None]
if falta:
    print("  FALTAM:", ", ".join(falta), f'\n  Instale com:  "{sys.executable}" -m pip install playwright pillow numpy')
else:
    print("  playwright, pillow e numpy: ok. (Chromium/Chrome/Edge ja instalado serve; senao: python -m playwright install chromium)")
print("\nPronto. Reinicie a Fabrica (iniciar.bat) e atualize a pagina com Ctrl+F5. Veja motores/fern_3d/LEIA-ME.md.")
