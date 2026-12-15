#!/usr/bin/env python3
"""Importa estilos do repositorio explainer-video para explainer_code/estilos/<slug>/.

Cada estilo vira uma pasta com: skill.md, STYLE.md, style.json, demo.html e estilo.json (triagem).
O skill.md e GERADO a partir de um modelo + dados do estilo, e nunca sobrescreve um skill.md ja existente
(os curados a mao, como o de mindset-minimal-ink, ficam intactos).

Uso:
  python tools/importar_estilos.py <repo explainer-video> --lista
  python tools/importar_estilos.py <repo> --estilos infographics-flat-motion rise-fall-map-essay
  python tools/importar_estilos.py <repo> --todos            # so os elegiveis; mostra o que foi pulado e por que
  python tools/importar_estilos.py <repo> --todos --incluir-pesados --incluir-glifos
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "estilos"
LIMITE_KB = 80

RE_GLIFOS = re.compile(r"const letters\s*=\s*\{|const glyphs?\s*=\s*\{|const font\w*\s*=\s*\{\s*[A-Za-z0-9\"]\s*:\s*\[")
RE_FUNCOES = re.compile(r"^(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(|^const\s+([A-Za-z_$][\w$]*)\s*=\s*(?:\([^)]*\)|[\w$]+)\s*=>", re.M)

MODELO_SKILL = """# SKILL · {titulo}

**O que e o estilo:** {tagline}
{melhor_para}
**Tecnicas do demo:** {tecnicas}.
Palette de referencia: {paleta}.

**Serve para QUALQUER tema**: traduza o tema do roteiro em cenas que usem a linguagem visual deste demo
(mesma paleta, tipografia, tipo de movimento e de camera). O demo conta UMA historia especifica; voce vai contar outra.

## O que COPIAR do demo sem mudar
Todo o kit de desenho e de movimento: {funcoes}.
Mantenha a estrutura (importmap, imports de /core/runtime, `ExplainerStage`, `stage.start`). Remova apenas as cenas e os desenhos
que sao especificos da historia do demo e que voce nao for reutilizar.
{aviso_glifos}
## O que ESCREVER de novo (e so isso)
1. A linha do tempo: **uma cena por trecho do roteiro**, com os tempos EXATOS do pedido. `duration` = duracao total do pedido.
2. Os desenhos/conceitos de cada cena, reaproveitando as funcoes do kit e escrevendo novas so quando for preciso.
3. Os textos de tela em portugues do Brasil (curtos, fortes, via `st.drawText`/`st.drawParagraph`), no mesmo tom e tipografia do demo.
4. Os `events` (efeitos sonoros) coerentes com as acoes das suas cenas (6 a 14).

## Como transformar a narracao em imagem
Para cada cena escolha **um sujeito**, **uma acao que se revela aos poucos** e **um movimento continuo discreto**.
Prefira formas simples e legiveis. Nada fica parado por mais de ~1,5 s. A camera se move com pequenas variacoes entre as cenas.
Layout: recomponha para 16:9 e 9:16 como o demo faz (`st.isPortrait`, `st.safe`).

## Checklist antes de responder
- [ ] uma cena por trecho do roteiro, tempos exatos; `duration` correto
- [ ] nenhum `Math.random`, `Date.now`, timers ou rede; aleatoriedade so com `createRng(semente)`
- [ ] textos em pt-BR, dentro da area segura, sem sobreposicao
- [ ] arquivo completo, terminando em `</script></body></html>`
"""

AVISO_GLIFOS = """
> **ATENCAO:** este demo tem uma **tabela de glifos fixa** (`letters`/`glyphs`) com so as letras das palavras do demo.
> Qualquer texto novo derruba a cena. Para o texto da SUA historia, desenhe com `st.drawText` (fonte do sistema) ou
> substitua essa funcao por uma versao baseada em fonte que aceite qualquer caractere e acentos.
"""


def info_estilo(repo: Path, slug: str) -> dict:
    pasta = repo / "styles" / slug
    demo = pasta / "demo" / "index.html"
    meta = json.loads((pasta / "style.json").read_text(encoding="utf-8"))
    html = demo.read_text(encoding="utf-8", errors="ignore")
    kb = len(html.encode("utf-8")) / 1024
    motivos = []
    if kb > LIMITE_KB:
        motivos.append(f"pesado ({kb:.0f} KB > {LIMITE_KB} KB)")
    if re.search(r"data:(?:image|audio|font)/[a-z0-9+.-]+;base64", html):
        motivos.append("assets base64 embutidos")
    glifos = bool(RE_GLIFOS.search(html))
    return {"slug": slug, "kb": round(kb, 1), "three": bool(re.search(r"from [\"']three[\"']", html)), "glifos": glifos,
            "titulo": meta.get("titleEn", slug), "estacao": meta.get("station", ""), "bgm": meta.get("bgm", ""),
            "duracao": meta.get("duration"), "motivos_pesado": motivos, "meta": meta, "html": html}


def gerar_skill(i: dict) -> str:
    m = i["meta"]
    funcoes = sorted({a or b for a, b in RE_FUNCOES.findall(i["html"]) if (a or b)})
    melhor = ", ".join(m.get("bestForEn", []))
    return MODELO_SKILL.format(
        titulo=i["titulo"], tagline=m.get("taglineEn", ""), melhor_para=(f"Melhor para: {melhor}.\n" if melhor else ""),
        tecnicas="; ".join(m.get("tech", [])) or "veja o demo", paleta=" ".join(m.get("palette", [])) or "veja o demo",
        funcoes=", ".join(f"`{f}`" for f in funcoes[:70]) or "(veja o demo)", aviso_glifos=AVISO_GLIFOS if i["glifos"] else "")


def importar(repo: Path, i: dict) -> str:
    pasta = DESTINO / i["slug"]
    pasta.mkdir(parents=True, exist_ok=True)
    origem = repo / "styles" / i["slug"]
    shutil.copy2(origem / "STYLE.md", pasta / "STYLE.md")
    shutil.copy2(origem / "style.json", pasta / "style.json")
    ficha = pasta / "estilo.json"
    anterior = json.loads(ficha.read_text(encoding="utf-8")) if ficha.is_file() else {}
    curado = bool(anterior.get("demo_curado"))
    if not curado:  # demos adaptados a mao (ex.: marker com acentos) nunca sao sobrescritos
        (pasta / "demo.html").write_text(i["html"], encoding="utf-8")
    skill = pasta / "skill.md"
    novo = not skill.exists()
    if novo:
        skill.write_text(gerar_skill(i), encoding="utf-8")
    ficha.write_text(json.dumps(
        {**anterior, "slug": i["slug"], "kb": i["kb"], "three": i["three"], "glifos_fixos": False if curado else i["glifos"],
         "skill_gerada": novo if not anterior else anterior.get("skill_gerada", novo),
         "validado": anterior.get("validado", False)}, ensure_ascii=False, indent=2), encoding="utf-8")
    return ("novo" if novo else "skill mantido") + (", demo curado mantido" if curado else "")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo")
    ap.add_argument("--estilos", nargs="*", default=[])
    ap.add_argument("--todos", action="store_true")
    ap.add_argument("--lista", action="store_true")
    ap.add_argument("--incluir-pesados", action="store_true")
    ap.add_argument("--incluir-glifos", action="store_true")
    a = ap.parse_args()
    repo = Path(a.repo)
    if not (repo / "styles").is_dir():
        sys.exit("repo invalido: nao achei a pasta styles/")
    todos = sorted(p.name for p in (repo / "styles").iterdir() if (p / "demo" / "index.html").is_file())
    escolhidos = todos if a.todos else a.estilos
    if not (escolhidos or a.lista):
        sys.exit("informe --estilos ..., --todos ou --lista")
    infos = [info_estilo(repo, s) for s in (todos if a.lista else escolhidos)]
    if a.lista:
        print(f"{'estilo':34} {'KB':>6}  3D  glifos  observacao")
        for i in infos:
            print(f"{i['slug']:34} {i['kb']:6.0f}  {'sim' if i['three'] else '-- '}  {'SIM' if i['glifos'] else '-- '}    {'; '.join(i['motivos_pesado'])}")
        return
    ok, pulados = [], []
    for i in infos:
        if i["motivos_pesado"] and not a.incluir_pesados:
            pulados.append((i["slug"], "; ".join(i["motivos_pesado"]))); continue
        if i["glifos"] and not a.incluir_glifos and a.todos:
            pulados.append((i["slug"], "tabela de glifos fixa (precisa de patch de texto)")); continue
        ok.append((i["slug"], importar(repo, i)))
    (DESTINO / "INDICE.json").write_text(json.dumps(
        sorted(p.name for p in DESTINO.iterdir() if (p / "skill.md").is_file()), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"importados: {len(ok)}")
    for s, st in ok:
        print(f"  + {s} ({st})")
    if pulados:
        print(f"pulados: {len(pulados)}")
        for s, why in pulados:
            print(f"  - {s}: {why}")


if __name__ == "__main__":
    main()
