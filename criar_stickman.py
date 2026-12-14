"""Motor Stickman Ricks: tema -> roteiro viral (MyHub) -> vozes por personagem (VoiceBox) -> direção (MyHub) -> Blender -> MP4.

  python criar_stickman.py CANAL --temas 10 [--tipo e_se|situacao|explicativo|mito|lista|terror] [--duracao 600]   (ideias virais, não renderiza)
  python criar_stickman.py CANAL "tema" [--tipo e_se] [--duracao 60]
  python criar_stickman.py CANAL --projeto projetos/CANAL/PASTA          (retoma de onde parou)
  python criar_stickman.py CANAL "tema" --previa                          (1 imagem por plano, para conferir antes)
  python criar_stickman.py CANAL --simular --direcao motores/stickman_ricks/exemplo/direcao.json --roteiro motores/stickman_ricks/exemplo/roteiro.json
"""
import argparse, shutil, sys, wave
from datetime import date
from pathlib import Path

import criar_video as cv
from humor import tempos
from motores.stickman_ricks.motor import direcao as D, montar as M, plano as P, viral as VI, voz as VZ, whisper_unico as W


def main():
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("canal"); ap.add_argument("tema", nargs="?", default="")
    ap.add_argument("--duracao", type=int); ap.add_argument("--projeto"); ap.add_argument("--roteiro"); ap.add_argument("--direcao")
    ap.add_argument("--temas", type=int, metavar="N", help="só gera N ideias de tema virais e salva em projetos/<canal>/temas_stickman.json")
    ap.add_argument("--tipo", choices=list(VI.TIPOS), help="tipo de história (padrão: o MyHub escolhe / mistura nos temas)")
    ap.add_argument("--revisar", action="store_true", help="para depois do roteiro")
    ap.add_argument("--previa", action="store_true"); ap.add_argument("--rascunho", action="store_true", help="render rápido em baixa resolução")
    ap.add_argument("--camera", choices=["dinamica", "suave", "calma"], help="intensidade da câmera (padrão: suave; ou \"stickman_camera\" no config)")
    ap.add_argument("--simular", action="store_true", help="sem VoiceBox (bipe no lugar da voz)")
    a = ap.parse_args()
    for prog in ("ffmpeg", "ffprobe"):
        if not shutil.which(prog): cv.erro(f"'{prog}' não encontrado no PATH.")
    cfg = cv.carregar_config(); canal = cv.carregar_canal(a.canal)
    cv.PAUSA_CENA, cv.PAUSA_GANCHO = 0.08, 0.15          # kit: quase sem pausas
    opt = lambda k, d=None: canal.get(k, cfg.get(k, d))
    duracao = a.duracao or int(canal.get("duracao_alvo_segundos") or 60)
    longo = duracao >= 150

    def llm_para(chat, purpose):
        if opt("stickman_myhub_model_texto"):
            c2 = dict(cfg, myhub_model_texto=opt("stickman_myhub_model_texto"), myhub_model_artes=opt("stickman_myhub_model_texto"))
        else:
            c2 = cfg
        from myhub_llm import criar_llm_myhub
        return criar_llm_myhub(c2, cv.RAIZ, cv.info, purpose=purpose, expected_outputs=["json"], chat_scope=chat)

    if a.temas:                                           # ---- só ideias
        anteriores = cv.titulos_anteriores(a.canal, cv.RAIZ / "projetos" / a.canal / "_")
        def valida_t(r):
            ts = [t for t in (r.get("temas") or []) if str(t.get("titulo", "")).strip() and str(t.get("gancho", "")).strip()]
            if len(ts) < max(3, a.temas // 2): raise ValueError("poucos temas válidos (cada um precisa de titulo e gancho)")
            for t in ts: t["nota"] = max(1, min(10, int(t.get("nota", 5))))
            return sorted(ts, key=lambda t: -t["nota"])
        ts = D._json(llm_para(f"stickman_temas_{a.canal}_{date.today().isoformat()}", "temas"), VI.prompt_temas(canal, a.temas, a.tipo, longo, anteriores),
                     valida_t, cv._parse_json, cv.info, "temas")
        destino = cv.RAIZ / "projetos" / a.canal; destino.mkdir(parents=True, exist_ok=True)
        cv.salvar_json(destino / "temas_stickman.json", ts)
        for i, t in enumerate(ts, 1):
            cv.info(f"\n{i:2d}. [{t['nota']}/10] {t['titulo']}  ({t.get('tipo', '')})\n    gancho: {t['gancho']}\n    virada: {t.get('virada', '')}")
        cv.info(f"\nSalvo em {destino / 'temas_stickman.json'}. Use: python criar_stickman.py {a.canal} \"titulo escolhido\"")
        return

    blender = M.achar_blender(cfg)
    if a.projeto:
        pasta = Path(a.projeto); pasta = (pasta if pasta.is_absolute() else cv.RAIZ / pasta).resolve()
        if pasta.parent != (cv.RAIZ / "projetos" / a.canal).resolve() or not pasta.is_dir():
            cv.erro("--projeto deve ser uma pasta existente dentro de projetos/<canal>/.")
    else:
        if not a.tema and not a.roteiro: cv.erro("informe o tema entre aspas (ou use --temas 10 para gerar ideias).")
        base = f"{date.today().isoformat()}_stickman_{cv.slug(a.tema or 'exemplo')}"
        pasta = cv.RAIZ / "projetos" / a.canal / base
        n = 2
        while (pasta / "saida").exists():                # nunca sobrescreve um vídeo pronto
            pasta = pasta.with_name(f"{base}_v{n}"); n += 1
    pasta.mkdir(parents=True, exist_ok=True)
    cv.info(f"\nProjeto: {pasta}")
    chat = f"stickman_{a.canal}_{pasta.name}"
    llm = lambda purpose: llm_para(chat, purpose)

    cv.info("\n[1/5] Roteiro" + (" (longo)" if longo else ""))
    arq = pasta / "roteiro.json"
    if a.roteiro and not arq.exists(): shutil.copy(a.roteiro, arq)
    if not arq.exists():
        modo = str(opt("stickman_pergunta_final", "auto")).lower()
        pergunta = modo == "sim" or (modo == "auto" and (a.tipo in (None, "e_se", "situacao", "terror")))
        prompt = VI.prompt_roteiro(canal, a.tema, duracao, longo, a.tipo, cv.titulos_anteriores(a.canal, pasta), pergunta)
        r = D._json(llm("roteiro"), prompt, lambda x: VI.normalizar(x, longo), cv._parse_json, cv.info, "roteiro")
        if opt("stickman_refinar", True):
            cv.info("   editor-chefe: checklist viral e reescrita do que for fraco...")
            try:
                import json as _j
                bruto = {k: v for k, v in r.items() if k not in ("palavras", "avisos")}
                for c in bruto["cenas"]: c.pop("narracao", None)
                r2 = D._json(llm("roteiro_refino"), VI.prompt_refinar(_j.dumps(bruto, ensure_ascii=False), longo),
                             lambda x: VI.normalizar(x["roteiro"], longo), cv._parse_json, cv.info, "refino")
                r = r2
            except RuntimeError as e:
                cv.info(f"   refino ignorado ({str(e)[:120]}); mantendo o rascunho.")
        cv.salvar_json(arq, r)
    roteiro = cv.ler_json(arq)
    if not roteiro["cenas"][0].get("trechos"): roteiro = VI.converter_antigo(roteiro)
    roteiro = cv.validar_roteiro(roteiro) if "titulo" in roteiro else roteiro
    n_falas = sum(t["t"] != "narracao" for c in roteiro["cenas"] for t in c["trechos"])
    cv.info(f"   titulo: {roteiro['titulo']} ({len(roteiro['cenas'])} cenas, {n_falas} falas)")
    if a.revisar:
        cv.info(f"Revise {arq} e retome o projeto."); return

    cv.info("\n[2/5] Vozes (uma por personagem)")
    usar_whisper = False if a.simular else W.preparar(cfg, cv.info)
    v = VZ.gerar(roteiro, pasta, canal, cfg, a.simular, cv.info, usar_whisper, cv, tempos)
    narracao, duracoes, palavras, trechos = v["narracao"], v["duracoes"], v["palavras"], v["trechos"]

    cv.info("\n[3/5] Direção (elenco, cenários, objetos, ações por palavra)")
    arq_dir = pasta / "direcao.json"
    if a.direcao and not arq_dir.exists(): shutil.copy(a.direcao, arq_dir)
    rotulos_on = bool(opt("stickman_rotulos", True))
    if not arq_dir.exists():
        cv.salvar_json(arq_dir, D.dirigir(llm(None), roteiro["titulo"], palavras, cv._parse_json, cv.info, pasta / "direcao_parcial.json",
                                           roteiro["personagens"], trechos, rotulos_on))
        (pasta / "direcao_parcial.json").unlink(missing_ok=True)
    bruto = cv.ler_json(arq_dir)                          # revalida: você pode editar o arquivo à mão
    lac = list(bruto.get("lacunas", []))
    biblia = D.validar_biblia(bruto["biblia"], roteiro["personagens"])
    pl = [p for p in bruto["planos"] if p["palavra"] < len(palavras)]
    pl = D.validar_planos({"planos": pl}, biblia, 0, len(palavras), lac)
    perfil = a.camera or opt("stickman_camera") or "suave"
    plano = P.compilar({"biblia": biblia, "planos": pl}, palavras, sum(duracoes), perfil, trechos)
    if lac: cv.info(f"   {len(lac)} pedido(s) da IA fora do catálogo foram ignorados (veja direcao.json).")
    cv.info(f"   {len(biblia['elenco'])} personagens, {len(biblia['cenarios'])} cenários, {len(biblia['objetos'])} objetos, {len(plano['shots'])} planos")

    cv.info("\n[4/5] Personagens e render no Blender")
    work = pasta / "stickman"; work.mkdir(exist_ok=True)
    M.preparar(plano, work); M.exportar(plano, work, cv.info)
    meios = [(s["a"] + s["b"]) // 2 for s in plano["shots"]]
    if a.previa:
        M.render(blender, work, meios, work / "previa", "EEVEE", "0.35", "8", cv.info)
        M.folha(work, work / "previa", pasta / "previa.jpg", cv.info)
        cv.info(f"\nPrévia: {pasta / 'previa.jpg'}  (retome com --projeto sem --previa para o vídeo)"); return
    M.render(blender, work, list(range(plano["total"])), work / "frames", "EEVEE",
             "0.4" if a.rascunho else "1.0", "4" if a.rascunho else "16", cv.info)

    cv.info("\n[5/5] Montagem: brilho, legendas e som")
    M.legendas(palavras, work, cv.info, plano["rotulos"] if rotulos_on else ())
    musica = cv.escolher_musica(canal, pasta)
    saida = pasta / "saida"; saida.mkdir(exist_ok=True)
    video = saida / f"{cv.slug(roteiro['titulo'])}_9x16{'_rascunho' if a.rascunho else ''}.mp4"
    parcial = video.with_suffix(".parcial.mp4")
    M.finalizar(plano, work, narracao, musica, [canal["_pasta"] / "sfx", cv.RAIZ / "sfx"], parcial, cv.info)
    parcial.replace(video)
    if canal.get("stickman_branding"):                    # opcional: o kit não usa CTA/encerramento
        cv.aplicar_branding_video(video, canal, "9x16")
    mini = pasta / "miniatura.jpg"
    M.rodar(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.0", "-i", video, "-frames:v", "1", "-q:v", "2", mini], pasta, cv.info)
    cv.salvar_publicacao(roteiro, pasta)
    cv.info(f"\nPRONTO: {video}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa
        msg = str(exc)
        if "login" in msg.lower() or "autentica" in msg.lower():
            msg += ("\n\nO progresso foi salvo. Para continuar: 1) execute parar_bridge.bat (pasta do MyHub-Bridge); "
                    "2) execute login.bat, entre no MyHub e aperte ENTER; 3) rode de novo o mesmo projeto (botão retomar, ou "
                    "criar_stickman.py CANAL --projeto <pasta>). O Bridge reinicia sozinho e a direção continua do ponto em que parou.")
        print(f"ERRO: {msg}", flush=True); sys.exit(2)
