#!/usr/bin/env python3
"""Motor Zack Style 3D: tema -> historia + direcao 3D em JSON (MyHub) -> voz local -> render Three.js (Chromium) -> MP4.

Formato "o que acontece se...": narrador calmo, cenas 3D em corte (o chao fatiado como um bolo), chicote de camera a cada corte,
legendas por palavra, vizinho que ri, "Mas...", "Veja,", "Por isso..." e virada. Sem token pago e sem HTML gerado por IA.

  python criar_zack.py CANAL "tema" [--duracao 60] [--entrega-format 9x16|16x9]
  python criar_zack.py CANAL "tema" --simular                      (sem MyHub e sem voz real: teste rapido, usa o exemplo)
  python criar_zack.py CANAL "tema" --auditar                      (para na folha de contato, antes do render completo)
  python criar_zack.py CANAL --projeto projetos/CANAL/PASTA        (retoma de onde parou)
  python criar_zack.py CANAL --roteiro meu_roteiro_zack.json       (JSON feito a mao / colado do MyHub)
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
from motores.zack_style import audio as AU, compilar as CP, prompt as PR, render as RD, spec as S  # noqa: E402

DIM = {"16x9": (1920, 1080), "9x16": (1080, 1920)}
EXEMPLO = RAIZ / "motores" / "zack_style" / "exemplo" / "roteiro_zack.json"


def _llm(cfg, canal_id, pasta):
    from myhub_llm import criar_llm_myhub
    llm = criar_llm_myhub(cfg, RAIZ, cv.info, purpose="roteiro", expected_outputs=["json"], chat_scope=f"zack_{canal_id}_{pasta.name}")
    if cfg.get("zack_anexar_skill"):
        skill = PR.skill_myhub_path()
        return lambda p, j=True: llm(p, j, attachments=[skill])
    return llm


def _palavras(roteiro, duracoes, pasta, cfg, simular):
    from humor import tempos
    usar = False
    if not simular and str(cfg.get("zack_whisper", cfg.get("fern_whisper", cfg.get("stickman_whisper", "auto")))).lower() != "off":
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


def _opt(canal, cfg, nome, padrao):
    return canal.get(nome, cfg.get(nome, padrao))


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("canal"); ap.add_argument("tema", nargs="?", default="")
    ap.add_argument("--duracao", type=int); ap.add_argument("--categoria", default="curiosidades")
    ap.add_argument("--formatos", default="9x16"); ap.add_argument("--entrega-format", choices=["16x9", "9x16"])
    ap.add_argument("--projeto"); ap.add_argument("--roteiro", help="JSON de direcao Zack pronto (pula o MyHub)")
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
        cv.erro(f"o Python do motor Zack nao encontrou o Playwright ({e}).\n   Instale NESTE Python: \"{sys.executable}\" -m pip install playwright pillow numpy")
    cfg = cv.carregar_config(); canal = cv.carregar_canal(a.canal)
    cv.PAUSA_CENA, cv.PAUSA_GANCHO = 0.12, 0.2          # cortes secos: o formato vive de ritmo
    duracao = a.duracao or int(canal.get("duracao_alvo_segundos") or 60)
    formatos = [a.entrega_format] if a.entrega_format else [f.strip() for f in a.formatos.split(",") if f.strip() in DIM]
    if not formatos:
        cv.erro("--formatos deve ser 16x9, 9x16 ou os dois separados por virgula.")

    if a.projeto:
        pasta = Path(a.projeto).expanduser(); pasta = (pasta if pasta.is_absolute() else RAIZ / pasta).resolve()
        if pasta.parent != (RAIZ / "projetos" / a.canal).resolve() or not pasta.is_dir():
            cv.erro("--projeto deve apontar para uma pasta existente dentro de projetos/<canal>/.")
    else:
        if not a.tema and not a.roteiro:
            cv.erro('informe o tema entre aspas. Exemplo: python criar_zack.py canal "E se voce enterrar um conteiner no quintal?"')
        base = f"{date.today().isoformat()}_{cv.slug(a.tema or 'zack')}_zack" + (f"_{a.entrega_format}" if a.entrega_format else "")
        pasta = RAIZ / "projetos" / a.canal / base
        n = 2
        while (pasta / "saida").exists():
            pasta = pasta.with_name(f"{base}_v{n}"); n += 1
    pasta.mkdir(parents=True, exist_ok=True)
    cv.info(f"\nProjeto: {pasta}")
    tema = a.tema or pasta.name

    # 1 ── historia + direcao 3D ───────────────────────────────────────
    cv.info("\n[1/5] Roteiro")
    arq_spec = pasta / "roteiro_zack.json"
    if arq_spec.exists():
        cv.info("   roteiro_zack.json ja existe, usando (edite-o para ajustar falas, cenas e elementos).")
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
    for av in (spec.get("avisos") or [])[:10]:
        cv.info("   ajuste automatico: " + av)
    roteiro = cv.validar_roteiro(S.para_roteiro_fabrica(spec))
    cv.salvar_json(pasta / "roteiro.json", roteiro)
    palavras_total = sum(len(c["narracao"].split()) for c in spec["cenas"])
    cv.info(f"   titulo: {spec['titulo']} ({len(spec['cenas'])} cenas)")
    cv.info(f"   {palavras_total} palavras (~{palavras_total / PR.PALAVRAS_POR_SEG:.0f} s de fala); {sum(1 for c in spec['cenas'] if c.get('corte'))} cenas em corte")
    if spec.get("fato_real"):
        cv.info("   fato do 'Por isso...': " + spec["fato_real"])
    if spec.get("fatos_a_conferir"):
        cv.info("   confira antes de publicar: " + " | ".join(spec["fatos_a_conferir"][:6]))
    if a.revisar:
        cv.info(f"\nRevise e edite {arq_spec}. Depois retome com --projeto."); return

    # 2 ── voz ─────────────────────────────────────────────────────────
    cv.info("\n[2/5] Voz")
    narracao, duracoes = cv.gerar_voz(roteiro, pasta, canal, a.simular)
    palavras = _palavras(roteiro, duracoes, pasta, cfg, a.simular)
    cv.info(f"   narracao: {sum(duracoes):.1f} s em {len(duracoes)} cortes")

    # 3 ── cenas 3D ────────────────────────────────────────────────────
    cv.info("\n[3/5] Imagens e videos (cenas 3D locais: nada para baixar)")
    cta_txt = str(_opt(canal, cfg, "zack_cta", "") or "").strip()
    cta = {"texto": cta_txt, "segundos": float(_opt(canal, cfg, "zack_cta_segundos", 3.5))} if cta_txt else None

    # 4 ── render ──────────────────────────────────────────────────────
    cv.info("\n[4/5] Montagem (Three.js + Chromium + FFmpeg)")
    saida = pasta / "saida"; saida.mkdir(exist_ok=True)
    titulo_arq = cv.slug(roteiro["titulo"])
    for fmt in formatos:
        W, H = DIM[fmt]
        js, cues = CP.compilar(spec, duracoes, palavras, W, H, a.fps, cta=cta, cauda_final=0.5)
        job = pasta / f"zack_{fmt}"
        if job.exists():
            shutil.rmtree(job)
        RD.preparar_pasta(job, js)
        cv.salvar_json(pasta / f"spec_runtime_{fmt}.json", js)
        cv.salvar_json(pasta / f"legendas_{fmt}.json", js["legendas"])
        cv.info(f"   {fmt}: auditoria visual (um quadro por cena)...")
        try:
            avisos = RD.auditar(job, js, pasta / f"auditoria_{fmt}.jpg", cv.info)
        except Exception as e:  # noqa: BLE001
            cv.erro(f"a auditoria falhou: {str(e)[:500]}")
        for av in avisos:
            cv.info(f"   AVISO: {av}")
        cv.info(f"   folha de contato: {pasta / ('auditoria_' + fmt + '.jpg')}")
        if a.auditar:
            continue
        mix = AU.mixar(narracao, js["duracao"], cues, pasta / f"mix_{fmt}.wav", bed_db=float(_opt(canal, cfg, "zack_bed_db", -24)))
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

    # 5 ── publicacao ──────────────────────────────────────────────────
    cv.info("\n[5/5] Publicacao")
    cv.salvar_publicacao(roteiro, pasta)
    if spec.get("fatos_a_conferir"):
        with open(pasta / "publicacao.txt", "a", encoding="utf-8") as f:
            f.write("\nFATOS A CONFERIR ANTES DE PUBLICAR (gerados pela IA):\n" + "\n".join(f"- {x}" for x in spec["fatos_a_conferir"]) + "\n")
    cv.info(f"\nPRONTO. Veja a pasta: {saida}")


if __name__ == "__main__":
    main()
