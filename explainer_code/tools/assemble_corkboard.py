#!/usr/bin/env python3
"""Monta packs/corkboard/index.html a partir de:
  - tools/corkboard.template.js  (codigo novo: dados vindos de scene.json)
  - trechos do demo styles/magnates-corkboard/demo/index.html do projeto explainer-video (MIT)

Uso: python tools/assemble_corkboard.py <caminho/para/explainer-video>
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
repo = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if not repo:
    sys.exit(__doc__)
demo = (repo / "styles/magnates-corkboard/demo/index.html").read_text(encoding="utf-8").split("\n")


def trecho(a, b):
    return "\n".join(demo[a - 1:b])


def trocar(texto, antigo, novo):
    if texto.count(antigo) != 1:
        sys.exit(f"ERRO: trecho esperado 1x, achei {texto.count(antigo)}x: {antigo[:70]!r}")
    return texto.replace(antigo, novo)


CHUNKS = {
    "HELPERS": trecho(86, 154),
    "CITY": trecho(155, 286),
    "INSTANT": trecho(329, 339),
    "MARKS": trecho(340, 403),
    "PROPCARDS": trecho(520, 553),
    "CORK": trecho(554, 604),
    "MATERIALS": trecho(605, 627),
    "MOUNTS": trecho(638, 758),
    "YARN": trecho(847, 875),
    "TRACE": trecho(901, 925),
    "DUST": trecho(926, 962),
    "OPTICS": trecho(964, 1034),
    "EXPOSE": trecho(1035, 1050),
    "IMPACT": trecho(1101, 1104),
}

# adaptacoes minimas ao codigo copiado
CHUNKS["MATERIALS"] = trocar(CHUNKS["MATERIALS"], "const wallCenter = 1.5 * pitch, deskY = -2.24;", "")
CHUNKS["INSTANT"] = trocar(CHUNKS["INSTANT"], "type(g, title, 49, 876, 68, mono);",
                           'type(g, title, 49, 876, 68, mono, ink, "left", 700, 700);')
CHUNKS["PROPCARDS"] = trocar(CHUNKS["PROPCARDS"],
                             'const label = ["BOX 409", "ORIN LTD", "FILE 02", "00:00:17", "QUAY INC"][kind];',
                             "const label = PROPS.memo[kind % 5];")
CHUNKS["PROPCARDS"] = trocar(CHUNKS["PROPCARDS"],
                             'const title = ["DEPOSIT JOURNAL","MAIL REGISTER","SHAREHOLDERS","BANK LEDGER","PAYMENT LOG"][kind];',
                             "const title = PROPS.carbon[kind % 5];")
CHUNKS["DUST"] = trocar(CHUNKS["DUST"], "rand() * 40 - 8", "rand() * boardW - 8")
CHUNKS["DUST"] = trocar(CHUNKS["DUST"], "i < 1800", "i < Math.round(1800 * boardW / 40)")

tpl = (RAIZ / "tools/corkboard.template.js").read_text(encoding="utf-8")
for nome, codigo in CHUNKS.items():
    tpl = trocar(tpl, f"/*@@{nome}@@*/", codigo)

html = f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Mural de investigacao (explainer_code / corkboard)</title>
  <script type="importmap">{{"imports":{{"three":"/node_modules/three/build/three.module.js"}}}}</script>
</head>
<body>
<!-- Pack derivado de explainer-video / styles/magnates-corkboard (MIT). Conteudo guiado por scene.json. -->
<script type="module">
{tpl}
</script>
</body>
</html>
"""
saida = RAIZ / "packs/corkboard/index.html"
saida.parent.mkdir(parents=True, exist_ok=True)
saida.write_text(html, encoding="utf-8")
print(f"ok: {saida} ({len(html)//1024} KB)")
