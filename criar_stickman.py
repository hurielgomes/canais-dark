"""Motor Stickman Ricks: tema -> roteiro (MyHub) -> voz (VoiceBox/Kokoro) -> direção (MyHub) -> Blender -> MP4.

  python criar_stickman.py CANAL "tema"
  python criar_stickman.py CANAL --projeto projetos/CANAL/PASTA          (retoma de onde parou)
  python criar_stickman.py CANAL "tema" --previa                          (1 imagem por plano, para conferir antes)
  python criar_stickman.py CANAL --simular --direcao motores/stickman_ricks/exemplo/direcao.json --roteiro motores/stickman_ricks/exemplo/roteiro.json
"""
import argparse, shutil, sys, wave
from datetime import date
from pathlib import Path

import criar_video as cv
from humor import tempos
from motores.stickman_ricks.motor import direcao as D, montar as M, plano as P


def main():
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("canal"); ap.add_argument("tema", nargs="?", default="")
    ap.add_argument("--duracao", type=int); ap.add_argument("--projeto"); ap.add_argument("--roteiro"); ap.add_argument("--direcao")
    ap.add_argument("--revisar", action="store_true", help="para depois do roteiro")
    ap.add_argument("--previa", action="store_true"); ap.add_argument("--rascunho", action="store_true", help="render rápido em baixa resolução")
    ap.add_argument("--simular", action="store_true", help="sem VoiceBox (bipe no lugar da voz)")
    a = ap.parse_args()
    for prog in ("ffmpeg", "ffprobe"):
        if not shutil.which(prog): cv.erro(f"'{prog}' não encontrado no PATH.")
    cfg = cv.carregar_config(); canal = cv.carregar_canal(a.canal)
    cv.PAUSA_CENA, cv.PAUSA_GANCHO = 0.08, 0.15          # kit: quase sem pausas
    blender = M.achar_blender(cfg)
    if a.projeto:
        pasta = Path(a.projeto); pasta = (pasta if pasta.is_absolute() else cv.RAIZ / pasta).resolve()
        if pasta.parent != (cv.RAIZ / "projetos" / a.canal).resolve() or not pasta.is_dir():
            cv.erro("--projeto deve ser uma pasta existente dentro de projetos/<canal>/.")
    else:
        if not a.tema and not a.roteiro: cv.erro("informe o tema entre aspas.")
        base = f"{date.today().isoformat()}_stickman_{cv.slug(a.tema or 'exemplo')}"
        pasta = cv.RAIZ / "projetos" / a.canal / base
        n = 2
        while (pasta / "saida").exists():                # nunca sobrescreve um vídeo pronto
            pasta = pasta.with_name(f"{base}_v{n}"); n += 1
    pasta.mkdir(parents=True, exist_ok=True)
    cv.info(f"\nProjeto: {pasta}")
    chat = f"stickman_{a.canal}_{pasta.name}"
    if cfg.get("stickman_myhub_model_texto"):
        cfg = dict(cfg, myhub_model_texto=cfg["stickman_myhub_model_texto"], myhub_model_artes=cfg["stickman_myhub_model_texto"])

    def llm(purpose):
        from myhub_llm import criar_llm_myhub
        return criar_llm_myhub(cfg, cv.RAIZ, cv.info, purpose=purpose, expected_outputs=["json"], chat_scope=chat)

    cv.info("\n[1/5] Roteiro")
    arq = pasta / "roteiro.json"
    if a.roteiro and not arq.exists(): shutil.copy(a.roteiro, arq)
    if not arq.exists():
        prompt = D.prompt_roteiro(canal, a.tema, a.duracao or int(canal["duracao_alvo_segundos"]), cv.titulos_anteriores(a.canal, pasta))
        def valida(r):
            if not r.get("cenas") or not all(str(c.get("narracao", "")).strip() for c in r["cenas"]): raise ValueError("faltam cenas com narracao")
            return r
        cv.salvar_json(arq, D._json(llm("roteiro"), prompt, valida, cv._parse_json, cv.info, "roteiro"))
    roteiro = cv.validar_roteiro(cv.ler_json(arq))
    cv.info(f"   titulo: {roteiro['titulo']} ({len(roteiro['cenas'])} cenas)")
    if a.revisar:
        cv.info(f"Revise {arq} e retome o projeto."); return

    cv.info("\n[2/5] Voz")
    narracao, duracoes = cv.gerar_voz(roteiro, pasta, canal, a.simular)
    palavras, base_t = [], 0.0
    for i, (c, d) in enumerate(zip(roteiro["cenas"], duracoes), 1):
        for w in tempos.palavras_cena(c["narracao"], d, .15 if i == 1 else .08, pasta / "audio" / f"{i:02d}.wav",
                                      pasta / "audio" / f"palavras_{i:02d}.json", usar_whisper=not a.simular, log=cv.info):
            palavras.append({"p": w["p"], "t0": round(base_t + w["t0"], 3), "t1": round(base_t + w["t1"], 3)})
        base_t += d

    cv.info("\n[3/5] Direção (elenco, cenários, objetos, ações por palavra)")
    arq_dir = pasta / "direcao.json"
    if a.direcao and not arq_dir.exists(): shutil.copy(a.direcao, arq_dir)
    if not arq_dir.exists():
        cv.salvar_json(arq_dir, D.dirigir(llm(None), roteiro["titulo"], palavras, cv._parse_json, cv.info))
    bruto = cv.ler_json(arq_dir)                          # revalida: você pode editar o arquivo à mão
    lac = list(bruto.get("lacunas", []))
    biblia = D.validar_biblia(bruto["biblia"])
    pl = [p for p in bruto["planos"] if p["palavra"] < len(palavras)]
    pl = D.validar_planos({"planos": pl}, biblia, 0, len(palavras), lac)
    plano = P.compilar({"biblia": biblia, "planos": pl}, palavras, sum(duracoes))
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
    M.legendas(palavras, work, cv.info)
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
        print(f"ERRO: {exc}", flush=True); sys.exit(2)
