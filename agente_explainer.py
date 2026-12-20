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
    referencias = [
        pasta / "skill.md",
        pasta / "STYLE.md",
        pasta / "demo.html",
        pasta / "style.json",
        AGENTE_DIR / "contrato.md",
        AGENTE_DIR / "api_cheatsheet.md",
    ]
    referencias = [x.resolve() for x in referencias if x.is_file()]
    return {**estilos[slug], "skill": ler("skill.md"), "style_md": ler("STYLE.md"), "demo": ler("demo.html"),
            "contrato": (AGENTE_DIR / "contrato.md").read_text(encoding="utf-8"),
            "api": (AGENTE_DIR / "api_cheatsheet.md").read_text(encoding="utf-8"),
            "reference_files": referencias}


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
    arquivos = "\n".join(f"- {Path(x).name}" for x in estilo.get("reference_files", []))
    try:
        reserva = max(0.0, min(float(canal.get("assinatura_final_segundos", 2.5)), total / 2))
    except (TypeError, ValueError):
        reserva = 2.5
    bloco_assinatura = (
        f"\nASSINATURA FINAL DO CANAL\nNos ultimos {reserva:.1f} s do video ({max(total - reserva, 0):.2f}s -> {total:.2f}s) a Fabrica "
        f"SOBREPOE um cartao de assinatura que cobre e escurece o quadro. Termine a ideia principal e todo texto importante "
        f"(inclusive a chamada final) antes de {max(total - reserva, 0):.2f}s; depois desse instante mantenha apenas movimento leve de fundo, "
        f"sem texto, chamada ou desenho importante.\n"
    ) if reserva > 0 else ""
    return f"""Voce e um AGENTE DE CODIGO especializado em motion design programatico.

TAREFA
Crie um arquivo HTML COMPLETO para um novo video no estilo visual **{estilo['titulo']}**.
O HTML sera renderizado localmente, quadro a quadro, pelo runtime Explainer Code da Fabrica de Videos.

ARQUIVOS DE REFERENCIA ANEXADOS (leia todos antes de programar)
{arquivos}

Como usar as referencias:
- `skill.md`: instrucoes praticas de adaptacao do estilo.
- `STYLE.md`: direcao de arte, composicao, camera, ritmo e linguagem visual.
- `demo.html`: exemplo funcional e padrao de qualidade; reutilize o kit de desenho e animacao.
- `style.json`: metadados, paleta, duracao e caracteristicas do estilo.
- `contrato.md`: contrato tecnico obrigatorio do HTML.
- `api_cheatsheet.md`: API do runtime disponivel.

REGRAS DE PRODUCAO
1. Use o demo anexado como base tecnica e visual. Preserve seus imports e a integracao com o runtime.
2. Nao crie um template generico: adapte cada cena ao conteudo especifico da narracao.
3. A animacao deve ser deterministica em funcao do tempo `t`; nao use relogio, timers, rede ou aleatoriedade nao semeada.
4. Respeite os tempos exatos das cenas abaixo, pois correspondem a narracao ja gravada.
5. Componha nativamente para 16:9 e 9:16 usando os recursos do runtime e a area segura.
6. Mantenha movimento visual perceptivel ao longo das cenas e textos curtos, legiveis e em {idioma}.
7. Reutilize as funcoes do demo sempre que possivel; altere a historia, nao descaracterize o estilo.
8. Nao use imagens externas, CDN, fetch, fontes web, scripts remotos ou dependencias que nao estejam no runtime. Nao inclua Tailwind, scripts do Canvas/MyHub ou qualquer URL http(s).
9. Entregue um unico arquivo HTML completo chamado `cena.html`, sem trechos omitidos, terminando corretamente em `</html>`.
10. A entrega pode ser um bloco ```html completo OU um artefato HTML nativo do MyHub/Canvas com o nome `cena.html`. Se criar o cartão/artefato, o conteúdo dele deve ser o HTML final real, não uma página que apenas descreve ou incorpora a interface do Canvas.
11. Se precisar simplificar para caber na resposta, simplifique os desenhos, nunca corte o arquivo.

REGRAS ANTI-ERRO (o QA automatico reprova o video inteiro por qualquer uma destas falhas)
12. ENTREGUE O ARQUIVO NESTA MESMA MENSAGEM. Nao responda apenas "vou ler os arquivos", nao entregue em etapas e nao termine sem o HTML final. Leia os anexos, escreva o codigo e entregue de uma vez.
13. NENHUMA EXCECAO DE EXECUCAO em nenhum instante t, em 16:9 ou 9:16: nao deixe expressao solta (ex.: `fn(...).toString;`), nao use funcao ou variavel que nao esteja definida no arquivo, nao chame metodo em valor que pode ser undefined (confira o que cada funcao do demo realmente retorna) e importe apenas o que o runtime oferece.
14. O CANVAS NAO ACEITA VALORES INVALIDOS: raios de arc/ellipse/roundRect/createRadialGradient sempre >= 0 (use Math.max(0, r)); addColorStop com offset entre 0 e 1 e cor CSS valida; nenhum NaN/Infinity (limite as rampas com clamp e nunca divida por zero).
15. ESTRUTURA IDENTICA AO DEMO: `const stage = new ExplainerStage({...})` e `stage.start((t, st) => {...})`. NAO defina window.seekTo, window.READY nem window.EXPLAINER_META (o runtime ja cria). NAO use stage.clear()/stage.finish() (nao existem) e nao coloque a narracao no HTML.
16. MOVIMENTO CONTINUO: nenhum trecho de 1,5 s pode ficar visualmente parado. Dentro do `stage.start`, envolva toda a cena em uma "respiracao" de camera (ex.: translate ao centro, scale(1.008 + .006*Math.sin(t*1.7)), deslocamento de no maximo 4 px com seno/cosseno, translate de volta; nunca ultrapasse 1.02 de zoom, pois o zoom empurra o texto para fora) e, alem disso, mantenha cada cena animando ate o ultimo instante (pulso, flutuacao, desenho progressivo), mesmo depois de a revelacao terminar.
17. TEXTO SEMPRE VISIVEL: todo texto fica DENTRO da area segura (`st.safe`: left, right, top, bottom), com maxWidth menor que `st.safe.w` e centro calculado a partir de st.safe (nunca coordenadas fixas coladas na borda). O QA reprova qualquer texto a menos de 14 px da borda do quadro em qualquer instante, inclusive durante a respiracao de camera e as animacoes de entrada (pop/escala). Teste mentalmente o texto mais largo de cada cena em 9:16 (1080 px) e quebre frases longas em linhas.
18. COORDENADAS LOCAIS: se o demo posiciona o quadro com translate/scale, desenhe em coordenadas locais desse quadro e nao acrescente translate negativo para o centro depois.
19. ANTES DE ENTREGAR, releia o arquivo procurando erros de digitacao, simule mentalmente t=0, o meio e o fim de cada cena nos dois formatos e confira todos os itens acima.
20. COMPOSICAO NATIVA EM 9:16: em `st.isPortrait` recomponha a cena (empilhe os elementos na vertical, centralize, use pelo menos 60% da altura da area segura); nunca reaproveite as coordenadas do 16:9. Nenhum orgao, objeto ou desenho pode ser cortado pela borda do quadro: tudo inteiro dentro de `st.safe`, sem grandes areas vazias.
21. SEM SOBREPOSICAO: rotulos ficam em area livre (ao lado ou abaixo do desenho), nunca sobre orgaos, maos, setas ou outro texto; dois textos grandes nunca ocupam o mesmo lugar ao mesmo tempo (alterne no tempo).
22. PROFUNDIDADE: cada cena mostra UMA ideia em 2 ou 3 passos visuais encadeados (origem, trajeto, efeito) com um traco/seta/marcador percorrendo o desenho, e cenas seguidas do mesmo assunto continuam o mesmo desenho em vez de reiniciar um icone parado com legenda.
23. ESCALA E OCUPACAO DO QUADRO: o desenho principal de cada cena deve ser GRANDE: em 9:16 ocupe cerca de 75% da largura e 35% da altura da area segura (multiplique o tamanho do kit por 1.8x a 2.6x; 16:9 ~55% da largura). Meta: os desenhos cobrem pelo menos 20% do quadro em 9:16 (o demo do estilo cobre ~29%). O QA mede isso e reprova cena com muito espaco branco.
24. RIQUEZA POR CENA: cada cena tem no minimo 4 camadas animadas: (a) CONTEXTO grande e detalhado (corpo, membro ou orgao inteiro, com gradiente, contorno e brilho); (b) o MECANISMO acontecendo (particulas, celulas ou moleculas entrando, saindo, se transformando); (c) setas ou tracos que se DESENHAM ate o alvo; (d) marcador ou rotulo curto. Nunca deixe uma cena com apenas 1 ou 2 objetos pequenos soltos.
25. BIBLIOTECA PROPRIA DO TEMA: antes das cenas, crie funcoes de desenho reutilizaveis e detalhadas para os objetos do assunto (ex.: braco com musculo, fibra, vaso, celula, prato de comida), no mesmo estilo do kit do demo (gradiente, contorno grosso, brilho), e reuse-as em escalas e poses diferentes ao longo das cenas, em vez de linhas simples.

BRIEF DO VIDEO
Canal: {canal.get('nome') or canal.get('id') or ''}
Tema: {tema}
Idioma dos textos na tela: {idioma}
Duracao total: {total:.2f} segundos
BGM sugerida: {estilo['bgm']}
{bloco_assinatura}
ROTEIRO E TIMING (nao altere os intervalos)
{_fmt_cenas(roteiro, duracoes)}

DIRECAO CRIATIVA
Para cada trecho, crie um conceito visual especifico que traduza a narracao em imagem. Priorize uma acao visual clara, uma revelacao progressiva e movimento de camera/elementos coerente com o estilo. Use poucas palavras na tela; nao transcreva a narracao inteira.

ENTREGA OBRIGATORIA
Entregue o arquivo `cena.html` COMPLETO: preferencialmente em um único bloco ```html; se o MyHub criar um cartão/artefato HTML nativo, esse artefato também é uma entrega válida. Não entregue apenas explicações, pseudocódigo ou partes isoladas. Não injete scripts do Canvas, Tailwind remoto ou URLs externas. Antes de finalizar, confira os requisitos do contrato e a integridade do HTML.
"""


def montar_reparo(problemas: list[str], rodada: int, html_anterior: str | None = None) -> str:
    lista = "\n".join(f"{i}. {p}" for i, p in enumerate(problemas, 1))
    base = (f"O QA automatico REPROVOU o HTML (tentativa {rodada}). Corrija TODOS os problemas abaixo, sem mudar o que ja esta bom:\n\n"
            f"{lista}\n\nAo corrigir, releia o arquivo inteiro procurando outros erros de digitacao, expressoes soltas e valores invalidos no canvas (raio negativo, NaN). "
            "Devolva o HTML COMPLETO corrigido, nesta mesma mensagem, em um unico bloco ```html (arquivo inteiro, sem omitir nada).")
    if html_anterior is not None:
        base += f"\n\nHTML anterior (para voce corrigir):\n```html\n{html_anterior}\n```"
    return base


# ───────────────────────── resposta ─────────────────────────
_CERCA = re.compile(r"```(?:html|HTML)?\s*\n(.*?)(?:```|\Z)", re.S)


def limpar_canvas(html: str) -> str:
    """Remove o que o preview/Canvas do MyHub injeta no HTML (Tailwind remoto e bootstrap do iframe)."""
    html = re.sub(r"<script\b[^>]*src=[\"']https?://myhub\.ia\.br/canvas-vendor/[^\"']*[\"'][^>]*>\s*</script>\s*", "", html or "", flags=re.I)
    def _bootstrap(m):
        b = m.group(0)
        return "" if any(k in b for k in ("canvasSyncFormState", "canvas-frame-ready", "canvas-request-dom")) else b
    return re.sub(r"<script\b[^>]*>[\s\S]*?</script\s*>", _bootstrap, html, flags=re.I)


def extrair_html(resposta: str) -> str | None:
    """Extrai o maior bloco que parece HTML (aceita bloco sem fechar, comum em resposta cortada)."""
    candidatos = [m.group(1) for m in _CERCA.finditer(resposta or "")]
    candidatos = [c for c in candidatos if re.search(r"<html|<!doctype|<script", c, re.I)]
    if not candidatos:
        i = (resposta or "").lower().find("<!doctype html")
        return limpar_canvas(resposta[i:].strip()) if i >= 0 else None
    return limpar_canvas(max(candidatos, key=len).strip())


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
    # A instancia pode ter qualquer nome (`stage`, `st`...), como permite o contrato.
    instancia = re.search(r"(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*new\s+ExplainerStage\s*\(", html)
    if not instancia or not re.search(rf"{re.escape(instancia.group(1))}\s*\.\s*start\s*\(", html):
        p.append("Faltam `new ExplainerStage(...)` e/ou `stage.start((t, st) => ...)`. Siga a estrutura do demo.")
    usa_three = re.search(r"""(?:from|import)\s*\(?\s*["']three(?:/[^"']*)?["']""", html)
    if (usa_three and 'type="importmap"' not in html) or "/core/runtime/stage.js" not in html:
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
    if re.search(r"\.(?:toString|valueOf)\s*;", sem_comentarios):
        p.append("Ha uma expressao solta (ex.: `algo(...).toString;`) que lanca erro em execucao. Provavel erro de digitacao: remova ou complete a linha.")
    if re.search(r"window\s*\.\s*(?:seekTo|READY|EXPLAINER_META|render)\s*=", sem_comentarios):
        p.append("Nao defina window.seekTo/READY/EXPLAINER_META: o ExplainerStage ja cria. Remova essas linhas.")
    if instancia and re.search(rf"\b{re.escape(instancia.group(1))}\s*\.\s*(?:clear|finish)\s*\(", sem_comentarios):
        p.append("stage.clear()/stage.finish() nao existem no runtime. Desenhe apenas dentro de stage.start((t, st) => ...).")
    if re.search(r"stage\.meta\.narration\s*=", sem_comentarios):
        p.append("Remova `stage.meta.narration`: a voz vem de fora.")
    if re.search(r"^\s*\.\.\.\s*$|//\s*\.\.\.|\(omitido\)|restante igual|resto do c[oó]digo", html, re.M | re.I):
        p.append("Ha trechos omitidos (\"...\"/\"resto do codigo\"). O arquivo deve ter TODO o codigo.")
    return p


# ───────────────────────── QA (Node) ─────────────────────────
def _resumo_erro(texto: str, limite: int = 700) -> str:
    """Pega a MENSAGEM do erro (ReferenceError/TypeError...) e as primeiras linhas do stack, nao so o rabo."""
    linhas = (texto or "").splitlines()
    for i, ln in enumerate(linhas):
        if re.search(r"\b\w*Error\b|Uncaught|is not defined|is not a function", ln):
            return "\n".join(l.strip() for l in linhas[i:i + 6])[:limite]
    return (texto or "")[-limite:]


def rodar_qa(rel_html: str, duracao: float, node: str, env: dict[str, str], aspects: str = "16:9,9:16",
             saida_json: Path | None = None) -> dict[str, Any]:
    cmd = [node, "agente/qa_cena.mjs", rel_html, "--duracao", f"{duracao:.2f}", "--aspects", aspects]
    if saida_json:
        cmd += ["--json", str(saida_json)]
    r = subprocess.run(cmd, cwd=NODE_DIR, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout or ""
    i = out.find("{")
    try:
        return json.loads(out[i:]) if i >= 0 else {"passou": False, "problemas": [f"A cena lancou erro ao ser executada (corrija o JavaScript): {_resumo_erro(r.stderr or out)}"]}
    except ValueError:
        return {"passou": False, "problemas": [f"QA devolveu saida invalida: {_resumo_erro(r.stderr or out)}"]}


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
        anexos = estilo.get("reference_files", [])
        try:
            resposta = llm(prompt, json_mode=False, attachments=anexos)
        except TypeError:
            # Compatibilidade com LLMs simulados/legados sem suporte a anexos.
            resposta = llm(prompt, json_mode=False)
        (pasta_log / f"resposta_{rodada}.txt").write_text(resposta or "", encoding="utf-8")
        novo = extrair_html(resposta)
        if novo is None and rodada > 1 and not reenviar_codigo and html:
            log("   sem HTML na resposta; reenviando com o codigo anterior...")
            resposta = llm(pedido + "\n\n" + montar_reparo(problemas, rodada, html), json_mode=False,
                           **({"attachments": anexos} if anexos else {}))
            (pasta_log / f"resposta_{rodada}b.txt").write_text(resposta or "", encoding="utf-8")
            novo = extrair_html(resposta)
        if novo is None:
            problemas = ["A resposta nao trouxe nenhum bloco ```html. Devolva o arquivo HTML completo em um bloco ```html."]
            prompt = pedido + "\n\n" + montar_reparo(problemas, rodada + 1, html)
            continue
        cont = 0
        while not esta_completo(novo) and cont < MAX_CONTINUACOES:
            cont += 1
            log(f"   resposta cortada; pedindo continuacao {cont}/{MAX_CONTINUACOES}...")
            r2 = llm(pedido + "\n\nSua resposta foi cortada. Continue o HTML EXATAMENTE de onde parou, sem repetir o que ja escreveu e sem "
                     "explicacoes, em um bloco ```html. Trecho que voce ja escreveu:\n```\n" + novo + "\n```", json_mode=False)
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
            if problemas and rodada == max_rodadas and all("Composicao fraca" in p for p in problemas):
                log("   AVISO: composicao ainda fraca na ultima rodada; cena aceita (revise o video).")
                problemas = []
        if not problemas:
            shutil.copy(destino, pasta_log / "cena_aprovada.html")
            log(f"   APROVADA na rodada {rodada}.")
            return destino
        log(f"   reprovada ({len(problemas)} problema(s)): {problemas[0][:110]}")
        (pasta_log / f"problemas_{rodada}.txt").write_text("\n\n".join(problemas), encoding="utf-8")
        prompt = pedido + "\n\n" + montar_reparo(problemas, rodada + 1, html)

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
    html = limpar_canvas(html)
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
