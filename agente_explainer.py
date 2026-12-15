"""Modo agente do explainer_code: o MyHub (via Bridge) escreve o HTML da cena para qualquer tema.

Fluxo por video:
  1. monta UM pedido: skill do estilo + contrato + cola da API + STYLE.md + demo de referencia + roteiro com tempos
  2. recebe o HTML (continua se a resposta vier cortada)
  3. checagem estatica (rapida) e QA no Chromium (erros com linha, determinismo, rede, duracao, texto, cena parada)
  4. se reprovar, devolve o relatorio ao MyHub e pede o HTML corrigido (ate `max_rodadas`)

Cada estilo vive em explainer_code/estilos/<slug>/ (skill.md, STYLE.md, style.json, demo.html).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

RAIZ = Path(__file__).resolve().parent
NODE_DIR = RAIZ / "explainer_code"
ESTILOS_DIR = NODE_DIR / "estilos"
AGENTE_DIR = NODE_DIR / "agente"

MAX_CONTINUACOES = 3


class AgenteReprovado(RuntimeError):
    """O MyHub nao entregou uma cena aprovada no QA dentro do limite de rodadas."""

    def __init__(self, mensagem: str, problemas: list[str]):
        super().__init__(mensagem)
        self.problemas = problemas


# ───────────────────────── estilos ─────────────────────────
def listar_estilos() -> dict[str, dict[str, Any]]:
    estilos: dict[str, dict[str, Any]] = {}
    if not ESTILOS_DIR.is_dir():
        return estilos
    for pasta in sorted(ESTILOS_DIR.iterdir()):
        if (pasta / "skill.md").is_file() and (pasta / "demo.html").is_file():
            try:
                meta = json.loads((pasta / "style.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                meta = {}
            estilos[pasta.name] = {"slug": pasta.name, "titulo": meta.get("titleEn") or pasta.name,
                                   "bgm": meta.get("bgm", "minimal_pad"), "pasta": pasta}
    return estilos


def carregar_estilo(slug: str) -> dict[str, Any]:
    estilos = listar_estilos()
    if slug not in estilos:
        raise ValueError(f"Estilo '{slug}' nao tem pasta em explainer_code/estilos/. Disponiveis: {', '.join(sorted(estilos)) or 'nenhum'}")
    pasta = estilos[slug]["pasta"]
    ler = lambda n: (pasta / n).read_text(encoding="utf-8") if (pasta / n).is_file() else ""  # noqa: E731
    return {**estilos[slug], "skill": ler("skill.md"), "style_md": ler("STYLE.md"), "demo": ler("demo.html"),
            "contrato": (AGENTE_DIR / "contrato.md").read_text(encoding="utf-8"),
            "api": (AGENTE_DIR / "api_cheatsheet.md").read_text(encoding="utf-8")}


# ───────────────────────── pedido ─────────────────────────
def _fmt_cenas(roteiro: dict[str, Any], duracoes: list[float]) -> str:
    linhas, t = [], 0.0
    for i, (c, d) in enumerate(zip(roteiro["cenas"], duracoes), 1):
        linhas.append(f"CENA {i}  [{t:.2f}s -> {t + d:.2f}s]  ({d:.2f}s)\n  narracao: \"{re.sub(chr(10), ' ', c['narracao']).strip()}\"")
        t += d
    return "\n".join(linhas)


def montar_pedido(estilo: dict[str, Any], roteiro: dict[str, Any], duracoes: list[float],
                  canal: dict[str, Any], tema: str, idioma: str = "pt-BR") -> str:
    total = sum(duracoes)
    return f"""Voce vai atuar como um AGENTE DE CODIGO. Tarefa: escrever o arquivo HTML de um video animado no estilo "{estilo['titulo']}".
O HTML sera renderizado quadro a quadro por um motor proprio; por isso o contrato abaixo e rigido. Leia tudo antes de escrever.

======== 1. SKILL DO ESTILO (como adaptar este demo para qualquer tema) ========
{estilo['skill'].strip()}

======== 2. CONTRATO DO HTML ========
{estilo['contrato'].strip()}

======== 3. API DO RUNTIME ========
{estilo['api'].strip()}

======== 4. BRIEFING ORIGINAL DO ESTILO (referencia de linguagem visual) ========
{estilo['style_md'].strip()}

======== 5. DEMO DE REFERENCIA (padrao de qualidade; reaproveite as funcoes de desenho) ========
```html
{estilo['demo'].strip()}
```

======== 6. O VIDEO A PRODUZIR ========
CANAL: {canal.get('nome') or canal.get('id') or ''}
TEMA: {tema}
IDIOMA DOS TEXTOS NA TELA: {idioma}
DURACAO TOTAL: {total:.2f} s   (use `duration = {total:.2f}`)
BGM sugerido: {estilo['bgm']}

CENAS (os tempos seguem a narracao ja gravada; use EXATAMENTE estes intervalos):
{_fmt_cenas(roteiro, duracoes)}

Para cada cena, crie um desenho/conceito visual que ilustre a narracao e uma ou duas linhas curtas de texto de tela
(nao copie a narracao inteira). Siga a identidade visual do demo (paleta, tipografia, tracos, movimento de camera).

======== ENTREGA ========
Devolva o HTML COMPLETO em um unico bloco ```html. Nada de "..." nem trechos omitidos. Se faltar espaco, simplifique os desenhos.
"""


def montar_reparo(problemas: list[str], rodada: int, html_anterior: str | None = None) -> str:
    lista = "\n".join(f"{i}. {p}" for i, p in enumerate(problemas, 1))
    base = (f"O QA automatico REPROVOU o HTML (tentativa {rodada}). Corrija TODOS os problemas abaixo, sem mudar o que ja esta bom:\n\n"
            f"{lista}\n\nDevolva o HTML COMPLETO corrigido em um unico bloco ```html (arquivo inteiro, sem omitir nada).")
    if html_anterior is not None:
        base += f"\n\nHTML anterior (para voce corrigir):\n```html\n{html_anterior}\n```"
    return base


# ───────────────────────── resposta ─────────────────────────
_CERCA = re.compile(r"```(?:html|HTML)?\s*\n(.*?)(?:```|\Z)", re.S)


def extrair_html(resposta: str) -> str | None:
    """Extrai o maior bloco que parece HTML (aceita bloco sem fechar, comum em resposta cortada)."""
    candidatos = [m.group(1) for m in _CERCA.finditer(resposta or "")]
    candidatos = [c for c in candidatos if re.search(r"<html|<!doctype|<script", c, re.I)]
    if not candidatos:
        i = (resposta or "").lower().find("<!doctype html")
        return resposta[i:].strip() if i >= 0 else None
    return max(candidatos, key=len).strip()


def esta_completo(html: str) -> bool:
    return bool(re.search(r"</html>\s*$", html.strip(), re.I)) and html.lower().count("<script") <= html.lower().count("</script>")


def _unir_continuacao(base: str, extra: str) -> str:
    """Junta a continuacao evitando repetir as ultimas linhas que o modelo as vezes reescreve."""
    ultimas = [l for l in base.rstrip().split("\n")[-6:] if l.strip()]
    linhas = extra.strip("\n").split("\n")
    for k in range(min(len(ultimas), 6), 0, -1):
        if [l.strip() for l in linhas[:k]] == [l.strip() for l in ultimas[-k:]]:
            linhas = linhas[k:]
            break
    return base.rstrip() + "\n" + "\n".join(linhas)


def checagem_estatica(html: str) -> list[str]:
    """Problemas detectaveis sem abrir o navegador (devolvem feedback imediato ao agente)."""
    p: list[str] = []
    if not esta_completo(html):
        p.append("O arquivo esta INCOMPLETO (nao termina em </script></body></html>). Entregue o arquivo inteiro.")
    if "ExplainerStage" not in html or "stage.start(" not in html:
        p.append("Faltam `new ExplainerStage(...)` e/ou `stage.start((t, st) => ...)`. Siga a estrutura do demo.")
    if 'type="importmap"' not in html or "/core/runtime/stage.js" not in html:
        p.append('Mantenha o <script type="importmap"> e o import de "/core/runtime/stage.js" exatamente como no demo.')
    sem_comentarios = re.sub(r"//[^\n]*|/\*.*?\*/", "", html, flags=re.S)
    if re.search(r"Math\.random\s*\(", sem_comentarios):
        p.append("Math.random() e proibido (cena nao deterministica). Use createRng(semente).")
    if re.search(r"Date\.now\s*\(|performance\.now\s*\(|new Date\s*\(", sem_comentarios):
        p.append("Date.now()/performance.now()/new Date() sao proibidos. Todo o tempo vem do parametro t.")
    if re.search(r"setTimeout|setInterval|requestAnimationFrame", sem_comentarios):
        p.append("setTimeout/setInterval/requestAnimationFrame sao proibidos. Anime apenas em funcao de t dentro de stage.start.")
    if re.search(r"\bfetch\s*\(|XMLHttpRequest|localStorage|sessionStorage", sem_comentarios):
        p.append("Rede e armazenamento sao proibidos (fetch/XMLHttpRequest/localStorage).")
    if re.search(r"(?:src|href)\s*=\s*[\"']https?://|@import\s+url|url\(\s*[\"']?https?://", html):
        p.append("Nao use recursos externos (scripts, fontes web ou imagens por URL).")
    if re.search(r"stage\.meta\.narration\s*=", sem_comentarios):
        p.append("Remova `stage.meta.narration`: a voz vem de fora.")
    if re.search(r"^\s*\.\.\.\s*$|//\s*\.\.\.|\(omitido\)|restante igual|resto do c[oó]digo", html, re.M | re.I):
        p.append("Ha trechos omitidos (\"...\"/\"resto do codigo\"). O arquivo deve ter TODO o codigo.")
    return p


# ───────────────────────── QA (Node) ─────────────────────────
def rodar_qa(rel_html: str, duracao: float, node: str, env: dict[str, str], aspects: str = "16:9,9:16",
             saida_json: Path | None = None) -> dict[str, Any]:
    cmd = [node, "agente/qa_cena.mjs", rel_html, "--duracao", f"{duracao:.2f}", "--aspects", aspects]
    if saida_json:
        cmd += ["--json", str(saida_json)]
    r = subprocess.run(cmd, cwd=NODE_DIR, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout or ""
    i = out.find("{")
    try:
        return json.loads(out[i:]) if i >= 0 else {"passou": False, "problemas": [f"QA nao devolveu relatorio: {(r.stderr or out)[-300:]}"]}
    except ValueError:
        return {"passou": False, "problemas": [f"QA devolveu saida invalida: {(r.stderr or out)[-300:]}"]}


# ───────────────────────── orquestracao ─────────────────────────
def gerar_cena_agente(llm: Callable[..., str], estilo: dict[str, Any], roteiro: dict[str, Any], duracoes: list[float],
                      canal: dict[str, Any], tema: str, job_id: str, pasta_log: Path, node: str, env: dict[str, str],
                      log: Callable[[str], None] = print, max_rodadas: int = 3, reenviar_codigo: bool = False,
                      idioma: str = "pt-BR", qa: Callable[..., dict[str, Any]] | None = None) -> Path:
    """Devolve o caminho de jobs/<id>/cena.html aprovada. Levanta AgenteReprovado se nao conseguir."""
    qa = qa or rodar_qa
    total = sum(duracoes)
    job_dir = NODE_DIR / "jobs" / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    pasta_log.mkdir(parents=True, exist_ok=True)
    destino = job_dir / "cena.html"
    rel = f"jobs/{job_id}/cena.html"

    pedido = montar_pedido(estilo, roteiro, duracoes, canal, tema, idioma)
    (pasta_log / "pedido_1.md").write_text(pedido, encoding="utf-8")
    log(f"   pedido montado: {len(pedido) // 1024} KB (~{len(pedido) // 4000}k tokens)")

    html: str | None = None
    problemas: list[str] = []
    prompt = pedido
    for rodada in range(1, max_rodadas + 1):
        log(f"   rodada {rodada}/{max_rodadas}: pedindo ao MyHub...")
        resposta = llm(prompt, json_mode=False)
        (pasta_log / f"resposta_{rodada}.txt").write_text(resposta or "", encoding="utf-8")
        novo = extrair_html(resposta)
        if novo is None and rodada > 1 and not reenviar_codigo and html:
            log("   sem HTML na resposta; reenviando com o codigo anterior...")
            resposta = llm(montar_reparo(problemas, rodada, html), json_mode=False)
            (pasta_log / f"resposta_{rodada}b.txt").write_text(resposta or "", encoding="utf-8")
            novo = extrair_html(resposta)
        if novo is None:
            problemas = ["A resposta nao trouxe nenhum bloco ```html. Devolva o arquivo HTML completo em um bloco ```html."]
            prompt = montar_reparo(problemas, rodada + 1, html if reenviar_codigo else None)
            continue
        cont = 0
        while not esta_completo(novo) and cont < MAX_CONTINUACOES:
            cont += 1
            log(f"   resposta cortada; pedindo continuacao {cont}/{MAX_CONTINUACOES}...")
            cauda = "\n".join(novo.rstrip().split("\n")[-12:])
            r2 = llm("Sua resposta foi cortada. Continue o HTML EXATAMENTE de onde parou, sem repetir o que ja escreveu e sem "
                     "explicacoes, em um bloco ```html. Ultimas linhas que voce escreveu:\n```\n" + cauda + "\n```", json_mode=False)
            (pasta_log / f"resposta_{rodada}_cont{cont}.txt").write_text(r2 or "", encoding="utf-8")
            extra = extrair_html(r2) or (r2 or "")
            novo = _unir_continuacao(novo, re.sub(r"^```\w*\n|```\s*$", "", extra.strip()))
        html = novo
        destino.write_text(html, encoding="utf-8")
        (pasta_log / f"cena_rodada_{rodada}.html").write_text(html, encoding="utf-8")

        problemas = checagem_estatica(html)
        if not problemas:
            log("   QA no navegador (16:9 e 9:16)...")
            rel_qa = qa(rel, total, node, env, saida_json=pasta_log / f"qa_{rodada}.json")
            problemas = list(rel_qa.get("problemas") or []) if not rel_qa.get("passou") else []
        if not problemas:
            shutil.copy(destino, pasta_log / "cena_aprovada.html")
            log(f"   APROVADA na rodada {rodada}.")
            return destino
        log(f"   reprovada ({len(problemas)} problema(s)): {problemas[0][:110]}")
        (pasta_log / f"problemas_{rodada}.txt").write_text("\n\n".join(problemas), encoding="utf-8")
        prompt = montar_reparo(problemas, rodada + 1, html if reenviar_codigo else None)

    if html:
        shutil.copy(destino, pasta_log / "cena_reprovada.html")
    raise AgenteReprovado(f"O MyHub nao entregou uma cena aprovada em {max_rodadas} rodadas. Veja {pasta_log}.", problemas)


# ───────────────────────── apoio: simulacao e HTML manual ─────────────────────────
def _escalar_demo(demo: str, total: float) -> str:
    """Esticar/encolher a linha do tempo do demo para `total` s (so serve para testes do encanamento)."""
    m = re.search(r"const duration = ([\d.]+);", demo)
    if not m:
        return demo
    k = total / float(m.group(1))
    demo = demo.replace(m.group(0), f"const duration = {total:.2f};")
    demo = re.sub(r"(start:\s*)([\d.]+)", lambda x: f"{x.group(1)}{float(x.group(2)) * k:.2f}", demo)
    demo = re.sub(r"(\{\s*t:\s*)([\d.]+)", lambda x: f"{x.group(1)}{float(x.group(2)) * k:.2f}", demo)
    return demo


def criar_llm_simulado(estilo: dict[str, Any], total: float, quebrar_primeira: bool = False) -> Callable[..., str]:
    """LLM falso para --simular: devolve o demo do estilo ajustado a duracao. Opcionalmente erra de proposito na 1a vez."""
    estado = {"n": 0}

    def llm(prompt: str, json_mode: bool = False) -> str:  # noqa: ARG001
        estado["n"] += 1
        html = _escalar_demo(estilo["demo"], total)
        if quebrar_primeira and estado["n"] == 1:
            html = html.replace("const hideType =", "const __x = Math.random();\nconst hideType =", 1)
        return "Aqui esta o arquivo:\n```html\n" + html + "\n```"
    return llm


def validar_html_manual(html: str, job_id: str, total: float, pasta_log: Path, node: str, env: dict[str, str]) -> list[str]:
    """Valida um HTML obtido a mao (colado do chat do MyHub). Devolve a lista de problemas (vazia = aprovado)."""
    job_dir = NODE_DIR / "jobs" / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    pasta_log.mkdir(parents=True, exist_ok=True)
    (job_dir / "cena.html").write_text(html, encoding="utf-8")
    problemas = checagem_estatica(html)
    if not problemas:
        rel = rodar_qa(f"jobs/{job_id}/cena.html", total, node, env, saida_json=pasta_log / "qa_manual.json")
        problemas = [] if rel.get("passou") else list(rel.get("problemas") or [])
    if problemas:
        (pasta_log / "reparo.md").write_text(montar_reparo(problemas, 2), encoding="utf-8")
    else:
        shutil.copy(job_dir / "cena.html", pasta_log / "cena_aprovada.html")
    return problemas
