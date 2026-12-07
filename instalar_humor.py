"""instalar_humor.py - registra o motor humor_cartoon em motores/catalogo.json SEM reformatar o arquivo (insere so o bloco novo; idempotente; com backup).
Uso (na raiz do projeto):  python instalar_humor.py        |  desfazer: python instalar_humor.py --remover"""
import json, re, shutil, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CAT = RAIZ / "motores" / "catalogo.json"
ENTRADA = [
    ("id", "humor_cartoon"), ("name", "Humor cartoon (animacao)"), ("status", "active"), ("entrypoint", "criar_humor.py"),
    ("description", "Animacao cartoon de humor: mascote e elenco com expressoes e poses, objetos em SVG gerados pela IA, gags (explosoes, numeros, efeitos) e legenda sincronizada. Renderizado em navegador headless, sem IA na renderizacao."),
    ("recommended_categories", ["humor", "what_if", "historias", "curiosidades", "educacao"]), ("formats", ["16x9", "9x16"]),
    ("features", ["json_scene_composition", "svg_prop_generation", "rigged_characters", "gag_library", "kinetic_captions", "word_timed_captions", "kokoro_tts"]),
    ("limitations", ["Precisa do Playwright (pip install playwright) e de um navegador Chromium, Chrome ou Edge.",
                     "Objetos novos dependem da qualidade do SVG gerado pela IA; os aprovados ficam na biblioteca humor/biblioteca_props."]),
    ("adapter", "motores.adapters.humor_cartoon:HumorCartoonEngine"), ("supports_independent_deliverables", True), ("icon", "😂"),
]
BLOCO = re.compile(r',[ \t]*\r?\n[ \t]*\{[^{}]*"id"\s*:\s*"humor_cartoon"[^{}]*\}')


def bloco(eol):
    linhas = [f'      "{k}": {json.dumps(v, ensure_ascii=False)}' for k, v in ENTRADA]
    return "    {" + eol + ("," + eol).join(linhas) + eol + "    }"


def main():
    txt = CAT.read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in txt else "\n"
    if not (CAT.with_suffix(".json.bak_humor")).exists():
        shutil.copy(CAT, CAT.with_suffix(".json.bak_humor"))
    ja = '"id": "humor_cartoon"' in txt or '"id":"humor_cartoon"' in txt
    if ja:
        txt, n = BLOCO.subn("", txt)
        if n == 0 and "--remover" in sys.argv:
            print("nao consegui isolar o bloco do humor_cartoon; edite o catalogo a mao."); return
    if "--remover" in sys.argv:
        CAT.write_bytes(txt.encode("utf-8")); json.loads(txt); print("humor_cartoon removido (backup: catalogo.json.bak_humor)."); return
    fim = txt.rstrip().rfind("]")
    ult = txt.rfind("}", 0, fim)
    if fim < 0 or ult < 0:
        print("formato inesperado em catalogo.json; nada foi alterado."); return
    novo = txt[:ult + 1] + "," + eol + bloco(eol) + txt[ult + 1:]
    json.loads(novo)   # garante JSON valido antes de gravar
    CAT.write_bytes(novo.encode("utf-8"))
    print(("atualizado" if ja else "registrado") + f": humor_cartoon em {CAT.name} (backup: catalogo.json.bak_humor).")


if __name__ == "__main__":
    main()
