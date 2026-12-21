#!/usr/bin/env python3
"""Motor Town 3D ("Nesta cidade..."): tema -> regra + cenas em JSON (MyHub) -> voz -> render Three.js (Chromium) -> MP4.

  python criar_town.py CANAL "tema" [--duracao 55] [--entrega-format 9x16|16x9]
  python criar_town.py CANAL "tema" --simular                      (sem MyHub e sem voz real: teste rapido, usa o exemplo)
  python criar_town.py CANAL "tema" --auditar                      (para na folha de contato, antes do render completo)
  python criar_town.py CANAL "tema" --revisar                      (para depois do roteiro, para voce editar roteiro_town.json)
  python criar_town.py CANAL --projeto projetos/CANAL/PASTA        (retoma de onde parou)
  python criar_town.py CANAL --roteiro meu_roteiro_town.json       (JSON pronto, feito a mao / colado do MyHub)

O tema pode ser qualquer assunto: o MyHub o transforma numa regra de cidade ("Nesta cidade, ninguem pode ...") e escreve a escada de consequencias.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

import criar_video as cv  # noqa: E402
from motores.town_3d import audio as AU, compilar as CP, prompt as PR, render as RD, spec as S  # noqa: E402

DIM = {"16x9": (1920, 1080), "9x16": (1080, 1920)}
EXEMPLO = RAIZ / "motores" / "town_3d" / "exemplo" / "roteiro_town.json"
DUR_MIN, DUR_MAX, DUR_PADRAO = 35, 90, 55


def _llm(cfg, canal_id, pasta):
    """MyHub com a SKILL anexada (town_anexar_skill, padrao: ligado). Se o anexo falhar, repete sem ele (o prompt ja e autossuficiente)."""
    from myhub_llm import criar_llm_myhub
    llm = criar_llm_myhub(cfg, RAIZ, cv.info, purpose="roteiro", expected_outputs=["json"], chat_scope=f"town_{canal_id}_{pasta.name}")
    estado = {"anexar": str(cfg.get("town_anexar_skill", True)).lower() not in ("false", "0", "nao", "off")}
    skill = PR.skill_myhub_path()

    def chamar(p, j=True):
        if estado["anexar"] and skill.is_file():
            try:
                return llm(p, j, attachments=[skill])
            except TypeError:
                estado["anexar"] = False
            except Exception as e:  # noqa: BLE001
                cv.info(f"   anexo da skill falhou ({str(e)[:80]}); tentando sem anexo.")
                estado["anexar"] = False
        return llm(p, j)
    return chamar


def _palavras(roteiro, duracoes, pasta, cfg, simular):
    from humor import tempos
    usar = False
    if not simular and str(cfg.get("town_whisper", cfg.get("fern_whisper", cfg.get("stickman_whisper", "auto")))).lower() != "off":
        try:
            from motores.stickman_ricks.motor import whisper_unico as W
            usar = W.preparar(cfg, cv.info)
        except Exception as e:  # noqa: BLE001
            cv.info(f"   Whisper indisponivel ({str(e)[:80]}): tempos por palavra estimados pelo texto.")
    (pasta / "audio").mkdir(exist_ok=True)
    out = []
    for i, (c, d) in enumerate(zip(roteiro["cenas"], duracoes), 1):
        wav = pasta / "audio" / f"{i:02d}.wav"
        out.append(tempos.palavras_cena(c["narracao"], d, cv.PAUSA_CENA, wav=wav, cache=pasta / "audio" / f"{i:02d}.palavras.json", usar_whisper=usar, log=cv.info))
    return out


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("canal"); ap.add_argument("tema", nargs="?", default="")
    ap.add_argument("--duracao", type=int); ap.add_argument("--categoria", default="curiosidades")
    ap.add_argument("--formatos", default="9x16"); ap.add_argument("--entrega-format", choices=["16x9", "9x16"])
    ap.add_argument("--legendas", default="auto", choices=["auto", "sim", "nao"])
    ap.add_argument("--projeto"); ap.add_argument("--roteiro", help="JSON Town pronto (pula o MyHub)")
    ap.add_argument("--revisar", action="store_true"); ap.add_argument("--simular", action="store_true")
    ap.add_argument("--auditar", action="store_true", help="para na folha de contato")
    ap.add_argument("--rascunho", action="store_true", help="render rapido em baixa resolucao")
    ap.add_argument("--perfil", default=None); ap.add_argument("--fps", type=int, default=30)
    a = ap.parse_args()
    for prog in ("ffmpeg", "ffprobe"):
        if not shutil.which(prog):
            cv.erro(f"'{prog}' nao foi encontrado no PATH.")
    try:
        import playwright  # noqa: F401
    except Exception as e:  # noqa: BLE001
        cv.erro(f"o Python do motor Town nao encontrou o Playwright ({e}).\n   Instale NESTE Python: \"{sys.executable}\" -m pip install playwright pillow numpy")
    cfg = cv.carregar_config(); canal = cv.carregar_canal(a.canal)
    cv.PAUSA_CENA, cv.PAUSA_GANCHO = 0.16, 0.2          # estilo Town: uma frase = um corte, quase sem respiro
    duracao = a.duracao or int(canal.get("duracao_alvo_segundos") or DUR_PADRAO)
    if not DUR_MIN <= duracao <= DUR_MAX:
        novo = max(DUR_MIN, min(DUR_MAX, duracao))
        cv.info(f"   o formato Town e um Short de {DUR_MIN}-{DUR_MAX} s: duracao ajustada de {duracao} para {novo} s.")
        duracao = novo
    formatos = [a.entrega_format] if a.entrega_format else [f.strip() for f in a.formatos.split(",") if f.strip() in DIM]
    if not formatos:
        cv.erro("--formatos deve ser 16x9, 9x16 ou os dois separados por virgula.")

    if a.projeto:
        pasta = Path(a.projeto).expanduser(); pasta = (pasta if pasta.is_absolute() else RAIZ / pasta).resolve()
        if pasta.parent != (RAIZ / "projetos" / a.canal).resolve() or not pasta.is_dir():
            cv.erro("--projeto deve apontar para uma pasta existente dentro de projetos/<canal>/.")
    else:
        if not a.tema and not a.roteiro:
            cv.erro('informe o tema entre aspas. Exemplo: python criar_town.py canal "O que aconteceria se ninguem pudesse mentir"')
        base = f"{date.today().isoformat()}_{cv.slug(a.tema or 'town')}_town" + (f"_{a.entrega_format}" if a.entrega_format else "")
        pasta = RAIZ / "projetos" / a.canal / base
        n = 2
        while (pasta / "saida").exists():
            pasta = pasta.with_name(f"{base}_v{n}"); n += 1
    pasta.mkdir(parents=True, exist_ok=True)
    cv.info(f"\nProjeto: {pasta}")
    tema = a.tema or pasta.name

    # 1 ── regra + cenas ───────────────────────────────────────────────
    cv.info("\n[1/5] Roteiro")
    arq_spec = pasta / "roteiro_town.json"
    if arq_spec.exists():
        cv.info("   roteiro_town.json ja existe, usando (edite-o para ajustar textos, objetos e gatilhos).")
        spec = S.normalizar(cv.ler_json(arq_spec), tema, canal)
    else:
        if a.roteiro:
            spec = S.normalizar(cv.ler_json(a.roteiro), tema, canal)
        elif a.simular:
            spec = S.normalizar(cv.ler_json(EXEMPLO), tema, canal)
        else:
            try:
                spec = PR.gerar_roteiro(_llm(cfg, a.canal, pasta), canal, tema, duracao, cv.titulos_anteriores(a.canal, pasta), formatos[0], cv._parse_json, cv.info)
            except Exception as e:  # noqa: BLE001
                cv.erro(f"falha ao obter o roteiro do MyHub: {str(e)[:400]}")
        cv.salvar_json(arq_spec, spec)
    roteiro = cv.validar_roteiro(S.para_roteiro_fabrica(spec))
    cv.salvar_json(pasta / "roteiro.json", roteiro)
    cv.info(f"   titulo: {spec['titulo']} ({len(spec['cenas'])} cenas)")
    cv.info(f"   regra: {spec['regra']['texto']}")
    cv.info("   cenas: " + " > ".join(c["tipo"] for c in spec["cenas"]))
    if spec.get("fatos_a_conferir"):
        cv.info("   confira antes de publicar: " + " | ".join(spec["fatos_a_conferir"][:6]))
    if a.revisar:
        cv.info(f"\nRevise e edite {arq_spec}. Depois retome com --projeto."); return

    # 2 ── voz ─────────────────────────────────────────────────────────
    cv.info("\n[2/5] Voz")
    narracao, duracoes = cv.gerar_voz(roteiro, pasta, canal, a.simular)
    palavras = _palavras(roteiro, duracoes, pasta, cfg, a.simular)
    cv.info(f"   narracao: {sum(duracoes):.1f} s em {len(duracoes)} cenas")

    # 3 ── cenario (tudo e desenhado por codigo: nao ha download de imagens) ──
    cv.info("\n[3/5] Cenario 3D (cidade desenhada por codigo, sem imagens externas)")
    cv.info(f"   cidade inventada: {len(spec['cenas'])} cenas, objetos: " + ", ".join(o['tipo'] for c in spec['cenas'] for o in c.get('objetos') or []))

    # 4 ── render ─────────────────────────────────────────────────────
    cv.info("\n[4/5] Montagem (Three.js + Chromium + FFmpeg)")
    saida = pasta / "saida"; saida.mkdir(exist_ok=True)
    titulo_arq = cv.slug(roteiro["titulo"])
    for fmt in formatos:
        W, H = DIM[fmt]
        leg = a.legendas == "sim" or (a.legendas == "auto" and bool(canal.get("town_legendas", cfg.get("town_legendas", True))))
        js, cues = CP.compilar(spec, duracoes, palavras, W, H, a.fps, leg, cauda_final=1.4)
        job = pasta / f"town_{fmt}"
        if job.exists():
            shutil.rmtree(job)
        RD.preparar_pasta(job, js)
        cv.salvar_json(pasta / f"spec_runtime_{fmt}.json", js)
        cv.info(f"   {fmt}: auditoria visual (um quadro por cena e por objeto)...")
        try:
            avisos = RD.auditar(job, js, pasta / f"auditoria_{fmt}.jpg", cv.info)
            passos = RD.passos(job, js, cv.info)
        except Exception as e:  # noqa: BLE001
            cv.erro(f"a auditoria falhou: {str(e)[:500]}")
        for av in avisos:
            cv.info(f"   AVISO: {av}")
        cv.info(f"   folha de contato: {pasta / ('auditoria_' + fmt + '.jpg')}")
        if a.auditar:
            continue
        mix = AU.mixar(narracao, js["duracao"], cues, passos, pasta / f"mix_{fmt}.wav")
        destino = saida / f"{titulo_arq}_{fmt}.mp4"
        try:
            RD.renderizar(job, js, mix, destino, fps=a.fps, rascunho=a.rascunho, log=cv.info, rotulo=fmt)
        except Exception as e:  # noqa: BLE001
            cv.erro(f"render {fmt} falhou: {str(e)[:500]}")
        try:
            cv.aplicar_branding_video(destino, canal, fmt)
        except RuntimeError as e:
            cv.info(f"   aviso: branding nao aplicado ({e})")
    if a.auditar:
        cv.info("\nAuditoria pronta. Rode de novo com --projeto (sem --auditar) para renderizar."); return

    # 5 ── publicacao ─────────────────────────────────────────────────
    cv.info("\n[5/5] Publicacao")
    roteiro["descricao"] = (roteiro.get("descricao") or "").rstrip() + "\n\nHistoria de ficcao: a cidade e inventada."
    cv.salvar_publicacao(roteiro, pasta)
    if spec.get("fatos_a_conferir"):
        with open(pasta / "publicacao.txt", "a", encoding="utf-8") as f:
            f.write("\nFATOS A CONFERIR ANTES DE PUBLICAR (gerados pela IA):\n" + "\n".join(f"- {x}" for x in spec["fatos_a_conferir"]) + "\n")
    cv.info(f"\nPRONTO. Veja a pasta: {saida}")


if __name__ == "__main__":
    main()
