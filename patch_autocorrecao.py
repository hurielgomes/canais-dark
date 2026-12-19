#!/usr/bin/env python3
"""Patch de autocorrecao da Fabrica de Videos (Explainer Code).

Uso (na pasta C:\\canais-dark):   .venv\\Scripts\\python.exe patch_autocorrecao.py [pasta_da_fabrica]

O que faz (idempotente: pode rodar varias vezes; cria backup *.bak antes da primeira alteracao):
  1. explainer_code/core/runtime/stage.js  -> drawText() mantem todo texto DENTRO do quadro (margem 16 px):
       desloca o texto que passaria da borda e reduz a fonte do que for largo demais.
       Elimina para sempre o erro "Text out of frame bounds" do render, sem depender da IA.
  2. agente_explainer.py                   -> regras 20-22 no pedido (composicao nativa 9:16, sem sobreposicao, profundidade)
                                              e aviso da assinatura final (cartao do canal cobre os ultimos 2,5 s; ajuste com
                                              "assinatura_final_segundos" no canal.json, 0 desliga).
  3. myhub_llm.py                          -> a Fabrica espera pelo menos response_seconds do Bridge + 240 s (evita "timed out").
Nada e sobrescrito por inteiro: so os trechos abaixo sao editados.
"""
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent


def ler(p):
    return p.read_text(encoding="utf-8")


def aplicar(arquivo, nome, edicoes):
    p = ROOT / arquivo
    if not p.exists():
        print(f"[ERRO] {arquivo}: nao encontrado em {ROOT}")
        return False
    bruto = p.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in bruto else "\n"
    txt = bruto.replace("\r\n", "\n")
    mudou = False
    for marcador, ancora, novo in edicoes:
        if marcador in txt:
            continue
        if txt.count(ancora) != 1:
            print(f"[AVISO] {arquivo}: trecho de ancoragem '{ancora[:50].strip()}...' nao encontrado exatamente 1 vez "
                  f"({txt.count(ancora)}). Arquivo diferente do esperado; edicao '{marcador}' ignorada.")
            return False
        txt = txt.replace(ancora, novo)
        mudou = True
    if not mudou:
        print(f"[OK]  {arquivo}: ja estava aplicado ({nome}).")
        return True
    bak = p.with_suffix(p.suffix + ".bak")
    if not bak.exists():
        bak.write_bytes(bruto.encode("utf-8"))
    p.write_bytes(txt.replace("\n", nl).encode("utf-8"))
    print(f"[OK]  {arquivo}: aplicado ({nome}). Backup: {bak.name}")
    return True


# ---------------------------------------------------------------- 1) stage.js
STAGE_MARCA = "FRAME_MARGIN"
stage_edicoes = [
    (STAGE_MARCA, "export const ASPECT_PRESETS", "const FRAME_MARGIN = 16; // px minimos entre qualquer texto e a borda do quadro (readcheck exige 14)\nexport const ASPECT_PRESETS"),
]
STAGE_TRECHO_A = """    if (shadowBlur > 0) {
      ctx.shadowBlur = shadowBlur;
      ctx.shadowColor = shadowColor;
    }

    if (strokeColor && strokeWidth > 0) {"""
STAGE_NOVO_A = """    // Caixa local do texto (usada para o auto-ajuste e para o registro do readcheck)
    const boxOf = () => {
      const rawW = m.width;
      const ascent = m.actualBoundingBoxAscent || effectiveSize * 0.78;
      const descent = m.actualBoundingBoxDescent || effectiveSize * 0.22;
      let lx0 = x;
      if (align === "center") lx0 = x - rawW / 2;
      else if (align === "right" || align === "end") lx0 = x - rawW;
      const lx1 = lx0 + rawW;
      let ly0 = y - ascent;
      let ly1 = y + descent;
      if (baseline === "top" || baseline === "hanging") {
        ly0 = y;
        ly1 = y + effectiveSize;
      } else if (baseline === "middle") {
        ly0 = y - (ascent + descent) * 0.5;
        ly1 = y + (ascent + descent) * 0.5;
      } else if (baseline === "bottom" || baseline === "ideographic") {
        ly0 = y - effectiveSize;
        ly1 = y;
      }
      return { rawW, ascent, descent, lx0, lx1, ly0, ly1 };
    };
    let box = boxOf();

    // AUTO-AJUSTE: mantem o texto visivel dentro do quadro (margem FRAME_MARGIN). Desative com { clampToFrame: false }.
    if (!decorative && opts.clampToFrame !== false && ctx.globalAlpha >= 0.25 && box.rawW > 2) {
      const ctm = ctx.getTransform();
      const det = ctm.a * ctm.d - ctm.b * ctm.c;
      if (Math.abs(det) > 1e-6) {
        const screen = (b) => {
          const pts = [[b.lx0, b.ly0], [b.lx1, b.ly0], [b.lx1, b.ly1], [b.lx0, b.ly1]].map(([px, py]) => ({
            x: ctm.a * px + ctm.c * py + ctm.e,
            y: ctm.b * px + ctm.d * py + ctm.f,
          }));
          return {
            x0: Math.min(...pts.map((p) => p.x)), x1: Math.max(...pts.map((p) => p.x)),
            y0: Math.min(...pts.map((p) => p.y)), y1: Math.max(...pts.map((p) => p.y)),
          };
        };
        const M = FRAME_MARGIN;
        let s = screen(box);
        const maxW = this.W - 2 * M;
        if (s.x1 - s.x0 > maxW) {
          const r = maxW / (s.x1 - s.x0);
          effectiveSize = Math.max(11, effectiveSize * r);
          ctx.font = `${style} ${weight} ${effectiveSize.toFixed(1)}px ${family}`;
          m = ctx.measureText(str);
          box = boxOf();
          s = screen(box);
        }
        let sdx = 0;
        let sdy = 0;
        if (s.x0 < M) sdx = M - s.x0;
        else if (s.x1 > this.W - M) sdx = this.W - M - s.x1;
        if (s.y0 < M) sdy = M - s.y0;
        else if (s.y1 > this.H - M) sdy = this.H - M - s.y1;
        if (sdx || sdy) {
          x += (ctm.d * sdx - ctm.c * sdy) / det;
          y += (-ctm.b * sdx + ctm.a * sdy) / det;
          box = boxOf();
        }
      }
    }

    if (shadowBlur > 0) {
      ctx.shadowBlur = shadowBlur;
      ctx.shadowColor = shadowColor;
    }

    if (strokeColor && strokeWidth > 0) {"""
STAGE_TRECHO_B = """    // Measure local box & project through current CTM into canvas pixels
    const rawW = m.width;
    const ascent = m.actualBoundingBoxAscent || effectiveSize * 0.78;
    const descent = m.actualBoundingBoxDescent || effectiveSize * 0.22;

    let lx0 = x;
    if (align === "center") lx0 = x - rawW / 2;
    else if (align === "right" || align === "end") lx0 = x - rawW;
    const lx1 = lx0 + rawW;

    let ly0 = y - ascent;
    let ly1 = y + descent;
    if (baseline === "top" || baseline === "hanging") {
      ly0 = y;
      ly1 = y + effectiveSize;
    } else if (baseline === "middle") {
      ly0 = y - (ascent + descent) * 0.5;
      ly1 = y + (ascent + descent) * 0.5;
    } else if (baseline === "bottom" || baseline === "ideographic") {
      ly0 = y - effectiveSize;
      ly1 = y;
    }
"""
STAGE_NOVO_B = """    // Measure local box & project through current CTM into canvas pixels (caixa ja ajustada acima)
    const { rawW, ascent, descent, lx0, lx1, ly0, ly1 } = box;
"""
stage_edicoes += [
    ("AUTO-AJUSTE: mantem o texto", STAGE_TRECHO_A, STAGE_NOVO_A),
    ("caixa ja ajustada acima", STAGE_TRECHO_B, STAGE_NOVO_B),
]

# ------------------------------------------------- 2) regras novas no pedido
REGRAS = """19. ANTES DE ENTREGAR, releia o arquivo procurando erros de digitacao, simule mentalmente t=0, o meio e o fim de cada cena nos dois formatos e confira todos os itens acima.
"""
NOVAS = REGRAS + """20. COMPOSICAO NATIVA EM 9:16: em `st.isPortrait` recomponha a cena (empilhe os elementos na vertical, centralize, use pelo menos 60% da altura da area segura); nunca reaproveite as coordenadas do 16:9. Nenhum orgao, objeto ou desenho pode ser cortado pela borda do quadro: tudo inteiro dentro de `st.safe`, sem grandes areas vazias.
21. SEM SOBREPOSICAO: rotulos ficam em area livre (ao lado ou abaixo do desenho), nunca sobre orgaos, maos, setas ou outro texto; dois textos grandes nunca ocupam o mesmo lugar ao mesmo tempo (alterne no tempo).
22. PROFUNDIDADE: cada cena mostra UMA ideia em 2 ou 3 passos visuais encadeados (origem, trajeto, efeito) com um traco/seta/marcador percorrendo o desenho, e cenas seguidas do mesmo assunto continuam o mesmo desenho em vez de reiniciar um icone parado com legenda.
"""
pedido_edicoes = [("20. COMPOSICAO NATIVA EM 9:16", REGRAS, NOVAS)]

# ----------------------------------------- 3) assinatura final do canal (cartao sobreposto pela Fabrica)
# Segundos do fim cobertos pelo cartao de assinatura: canal.json -> "assinatura_final_segundos" (padrao 2.5; 0 desliga).
ASSIN_A = '''    total = sum(duracoes)
    arquivos = "\\n".join(f"- {Path(x).name}" for x in estilo.get("reference_files", []))
    return f"\"\"Voce e um AGENTE DE CODIGO'''
ASSIN_A_NOVO = '''    total = sum(duracoes)
    arquivos = "\\n".join(f"- {Path(x).name}" for x in estilo.get("reference_files", []))
    try:
        reserva = max(0.0, min(float(canal.get("assinatura_final_segundos", 2.5)), total / 2))
    except (TypeError, ValueError):
        reserva = 2.5
    bloco_assinatura = (
        f"\\nASSINATURA FINAL DO CANAL\\nNos ultimos {reserva:.1f} s do video ({max(total - reserva, 0):.2f}s -> {total:.2f}s) a Fabrica "
        f"SOBREPOE um cartao de assinatura que cobre e escurece o quadro. Termine a ideia principal e todo texto importante "
        f"(inclusive a chamada final) antes de {max(total - reserva, 0):.2f}s; depois desse instante mantenha apenas movimento leve de fundo, "
        f"sem texto, chamada ou desenho importante.\\n"
    ) if reserva > 0 else ""
    return f"\"\"Voce e um AGENTE DE CODIGO'''
ASSIN_B = "BGM sugerida: {estilo['bgm']}\n"
ASSIN_B_NOVO = "BGM sugerida: {estilo['bgm']}\n{bloco_assinatura}"
pedido_edicoes += [("ASSINATURA FINAL DO CANAL", ASSIN_A, ASSIN_A_NOVO), ("{bloco_assinatura}", ASSIN_B, ASSIN_B_NOVO)]

# ------------------------- 4) timeout da Fabrica nunca menor que o do Bridge (myhub_llm.py)
# O Bridge pode esperar ate "response_seconds" (config.json dele) + captura/upload; se a Fabrica desistir antes
# aparece "Falha de comunicacao com a sessao persistente do Bridge: timed out".
TIMEOUT_A = """

def bridge_disponivel("""
TIMEOUT_A_NOVO = """

def _piso_timeout_bridge(bridge_root) -> int:
    \"\"\"Segundos que a Fabrica deve esperar no minimo: response_seconds do Bridge + margem de upload/captura.\"\"\"
    try:
        t = json.loads((Path(bridge_root) / "config.json").read_text(encoding="utf-8")).get("timeouts", {})
        return int(float(t.get("response_seconds", 240))) + 240
    except Exception:
        return 0


def bridge_disponivel("""
TIMEOUT_B = """    timeout = max(180, int(cfg.get(timeout_key, cfg.get("m1_myhub_timeout_seconds", 900))))
    bridge = _BridgeClient(bridge_root, python, cfg, log, timeout)"""
TIMEOUT_B_NOVO = """    timeout = max(180, int(cfg.get(timeout_key, cfg.get("m1_myhub_timeout_seconds", 900))))
    timeout = max(timeout, _piso_timeout_bridge(bridge_root))
    bridge = _BridgeClient(bridge_root, python, cfg, log, timeout)"""
timeout_edicoes = [("def _piso_timeout_bridge", TIMEOUT_A, TIMEOUT_A_NOVO), ("max(timeout, _piso_timeout_bridge", TIMEOUT_B, TIMEOUT_B_NOVO)]

ok = True
ok &= aplicar("explainer_code/core/runtime/stage.js", "texto sempre dentro do quadro", stage_edicoes)
ok &= aplicar("agente_explainer.py", "regras 20-22 do pedido", pedido_edicoes)
ok &= aplicar("myhub_llm.py", "timeout da Fabrica >= timeout do Bridge", timeout_edicoes)
print("\nConcluido." if ok else "\nConcluido com avisos: veja as linhas [AVISO]/[ERRO] acima.")
