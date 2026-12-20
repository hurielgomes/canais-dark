#!/usr/bin/env python3
"""Motor Fern 3D: tema -> roteiro + direcao em JSON (MyHub) -> voz -> satelite/fotos -> render Three.js (Chromium) -> MP4.

  python criar_fern.py CANAL "tema" [--duracao 60] [--entrega-format 9x16|16x9] [--ambiente auto|cofre|servidores|...]
  python criar_fern.py CANAL "tema" --simular                      (sem MyHub e sem voz real: teste rapido, usa o exemplo)
  python criar_fern.py CANAL "tema" --auditar                      (para na folha de contato, antes do render completo)
  python criar_fern.py CANAL --projeto projetos/CANAL/PASTA        (retoma de onde parou)
  python criar_fern.py CANAL --roteiro meu_roteiro_fern.json       (JSON de direcao feito a mao / colado do MyHub)
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

import criar_video as cv  # noqa: E402
from motores.fern_3d import assets as A, audio as AU, compilar as CP, prompt as PR, render as RD, spec as S  # noqa: E402

DIM = {"16x9": (1920, 1080), "9x16": (1080, 1920)}
EXEMPLO = RAIZ / "motores" / "fern_3d" / "exemplo" / "roteiro_fern.json"


def _llm(cfg, canal_id, pasta):
    from myhub_llm import criar_llm_myhub
    llm = criar_llm_myhub(cfg, RAIZ, cv.info, purpose="roteiro", expected_outputs=["json"], chat_scope=f"fern_{canal_id}_{pasta.name}")
    if cfg.get("fern_anexar_skill"):
        skill = PR.skill_myhub_path()
        return lambda p, j=True: llm(p, j, attachments=[skill])
    return llm


def _palavras(roteiro, duracoes, pasta, cfg, simular):
    from humor import tempos
    usar = False
    if not simular and str(cfg.get("fern_whisper", cfg.get("stickman_whisper", "auto"))).lower() != "off":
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


def _foto(consulta, dest, usadas, diag, pessoa=False):
    """usa o cache do projeto (foto + .json de creditos) ou busca; devolve meta ou None."""
    cred = dest.with_suffix(".json")
    if dest.exists() and cred.exists():
        return json.loads(cred.read_text(encoding="utf-8"))
    meta = A.buscar_foto(consulta, dest, cv.info, usadas, pessoa=pessoa, diag=diag)
    if meta:
        cred.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return meta


def _assets(spec, pasta, cfg, simular):
    """satelite por corte + fotos (cartoes, cortes 'foto', sujeito historico). Tudo opcional: sem rede/foto o video sai igual
    (recorte do mapa no lugar da foto). Diagnostico de cada busca em assets/fotos_diagnostico.txt."""
    ass = pasta / "assets"
    ass.mkdir(exist_ok=True)
    usadas, creditos, diag = set(), [], []
    modo_fotos = str(cfg.get("fern_fotos", "auto")).lower()
    fotos_on = modo_fotos not in ("off", "nao", "false", "0") and (not simular or modo_fotos == "forcar")
    n = len(spec["cenas"])
    sujeitos = {}   # rotulo -> arquivo (para reaproveitar a foto no grafo de passos)
    for i, c in enumerate(spec["cenas"]):
        cv.info(f"   imagem da cena {i + 1}/{n}")
        if c["tipo"] == "satelite" and not simular:
            loc = c.get("local") or spec.get("local")
            if loc:
                dest = ass / f"sat_{i}.jpg"
                if dest.exists() or A.baixar_satelite(loc["lat"], loc["lon"], loc["zoom"], dest, cv.info):
                    c["sat"] = f"assets/{dest.name}"
        elif c["tipo"] == "colagem":
            for k, card in enumerate(c["cartoes"]):
                card["seed"] = 3 + i * 5 + k
                if fotos_on and card.get("busca"):
                    meta = _foto(card["busca"], ass / f"foto_{i}_{k}.jpg", usadas, diag)
                    if meta:
                        card["img"] = f"assets/{meta['arquivo']}"; creditos.append(meta)
            sj = c.get("sujeito")
            if sj and fotos_on and sj.get("historico") and sj.get("busca"):
                meta = _foto(sj["busca"], ass / f"sujeito_{i}.jpg", usadas, diag, pessoa=True)
                if meta:
                    sj["img"] = f"assets/{meta['arquivo']}"; creditos.append(meta); sujeitos[sj["rotulo"]] = sj["img"]
        elif c["tipo"] == "foto" and fotos_on and c.get("busca"):
            meta = _foto(c["busca"], ass / f"foto_{i}.jpg", usadas, diag)
            if meta:
                c["img"] = f"assets/{meta['arquivo']}"; creditos.append(meta)
    for c in spec["cenas"]:   # grafo de passos reaproveita a foto do sujeito se o nome bater
        if c["tipo"] == "nos":
            nome = S.sem_acento(c.get("sujeito_no", "")).upper().split()
            for rot, img in sujeitos.items():
                if nome and any(w in S.sem_acento(rot).upper().split() for w in nome if len(w) > 3):
                    c["sujeito_img"] = img
    if diag:
        (ass / "fotos_diagnostico.txt").write_text("\n".join(diag) + "\n", encoding="utf-8")
        falhas = [d for d in diag if "OK ->" not in d]
        if falhas:
            cv.info(f"   {len(falhas)} tentativa(s) de foto sem sucesso; detalhes em assets/fotos_diagnostico.txt")
    if creditos:
        txt = "\n".join(f"- {m['titulo']} — {m['autor']} ({m['licenca']}) {m['url']}" for m in creditos)
        (pasta / "creditos_fotos.txt").write_text("Fotos de arquivo (Wikimedia Commons). CONFIRA cada licenca e cole os creditos na descricao:\n" + txt + "\n", encoding="utf-8")
        cv.info(f"   {len(creditos)} foto(s) de arquivo; creditos em creditos_fotos.txt")
    return creditos


def _opt(canal, cfg, nome, padrao):
    return canal.get(nome, cfg.get(nome, padrao))


def _assinatura(spec, canal, cfg):
    """Fecho falado + visual: 'Para descobrir um novo segredo, siga o <canal>.' (desligue com fern_assinatura: false)."""
    if not _opt(canal, cfg, "fern_assinatura", True) or (spec["cenas"] and spec["cenas"][-1]["tipo"] == "assinatura"):
        return
    ident = canal.get("identidade") if isinstance(canal.get("identidade"), dict) else {}
    nome = str(ident.get("nome_exibicao") or canal.get("nome") or "canal")
    segredo = any(k in S.sem_acento(nome).lower() for k in ("segred", "secret"))
    texto = str(_opt(canal, cfg, "fern_assinatura_texto", "") or ("Para descobrir um novo segredo, siga o {canal}." if segredo else "Para descobrir a próxima história, siga o {canal}."))
    pil = str(_opt(canal, cfg, "fern_assinatura_pilula", "") or ("descubra o próximo segredo" if segredo else "a próxima história te espera"))
    spec["cenas"].append({"tipo": "assinatura", "narracao": texto.replace("{canal}", nome), "texto": S.curto(pil, 44), "ambiente": spec.get("ambiente", "cofre")})


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("canal"); ap.add_argument("tema", nargs="?", default="")
    ap.add_argument("--duracao", type=int); ap.add_argument("--categoria", default="curiosidades")
    ap.add_argument("--formatos", default="16x9"); ap.add_argument("--entrega-format", choices=["16x9", "9x16"])
    ap.add_argument("--ambiente", default="auto", choices=["auto"] + S.AMBIENTES)
    ap.add_argument("--legendas", default="auto", choices=["auto", "sim", "nao"])
    ap.add_argument("--projeto"); ap.add_argument("--roteiro", help="JSON de direcao Fern pronto (pula o MyHub)")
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
        cv.erro(f"o Python do motor Fern nao encontrou o Playwright ({e}).\n   Instale NESTE Python: \"{sys.executable}\" -m pip install playwright pillow numpy")
    cfg = cv.carregar_config(); canal = cv.carregar_canal(a.canal)
    cv.PAUSA_CENA, cv.PAUSA_GANCHO = 0.14, 0.18        # estilo Fern: cortes secos, quase sem respiro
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
            cv.erro('informe o tema entre aspas. Exemplo: python criar_fern.py canal "O roubo do cofre de Antuérpia"')
        base = f"{date.today().isoformat()}_{cv.slug(a.tema or 'fern')}_fern" + (f"_{a.entrega_format}" if a.entrega_format else "")
        pasta = RAIZ / "projetos" / a.canal / base
        n = 2
        while (pasta / "saida").exists():
            pasta = pasta.with_name(f"{base}_v{n}"); n += 1
    pasta.mkdir(parents=True, exist_ok=True)
    cv.info(f"\nProjeto: {pasta}")
    tema = a.tema or pasta.name

    # 1 ── roteiro + direcao ───────────────────────────────────────────
    cv.info("\n[1/5] Roteiro")
    arq_spec = pasta / "roteiro_fern.json"
    if arq_spec.exists():
        cv.info("   roteiro_fern.json ja existe, usando (edite-o para ajustar textos e cortes).")
        spec = S.normalizar(cv.ler_json(arq_spec), tema, canal)
    else:
        if a.roteiro:
            spec = S.normalizar(cv.ler_json(a.roteiro), tema, canal)
        elif a.simular:
            spec = S.normalizar(cv.ler_json(EXEMPLO), tema, canal)
        else:
            try:
                spec = PR.gerar_roteiro(_llm(cfg, a.canal, pasta), canal, tema, duracao, cv.titulos_anteriores(a.canal, pasta),
                                        a.ambiente, formatos[0], cv._parse_json, cv.info)
            except Exception as e:  # noqa: BLE001
                cv.erro(f"falha ao obter o roteiro do MyHub: {str(e)[:400]}")
        if a.ambiente != "auto":
            spec["ambiente"] = a.ambiente
            for c in spec["cenas"]:
                c["ambiente"] = a.ambiente
        _assinatura(spec, canal, cfg)
        cv.salvar_json(arq_spec, spec)
    roteiro = cv.validar_roteiro(S.para_roteiro_fabrica(spec))
    cv.salvar_json(pasta / "roteiro.json", roteiro)
    cv.info(f"   titulo: {spec['titulo']} ({len(spec['cenas'])} cenas)")
    cv.info("   cortes: " + " > ".join(c["tipo"] for c in spec["cenas"]))
    if spec.get("fatos_a_conferir"):
        cv.info("   confira antes de publicar: " + " | ".join(spec["fatos_a_conferir"][:6]))
    if a.revisar:
        cv.info(f"\nRevise e edite {arq_spec}. Depois retome com --projeto."); return

    # 2 ── voz ─────────────────────────────────────────────────────────
    cv.info("\n[2/5] Voz")
    narracao, duracoes = cv.gerar_voz(roteiro, pasta, canal, a.simular)
    palavras = _palavras(roteiro, duracoes, pasta, cfg, a.simular)
    cv.info(f"   narracao: {sum(duracoes):.1f} s em {len(duracoes)} cortes")

    # 3 ── satelite e fotos ───────────────────────────────────────────
    cv.info("\n[3/5] Imagens e videos (satelite e fotos de arquivo)")
    creditos = _assets(spec, pasta, cfg, a.simular)

    # 4 ── render ─────────────────────────────────────────────────────
    cv.info("\n[4/5] Montagem (Three.js + Chromium + FFmpeg)")
    saida = pasta / "saida"; saida.mkdir(exist_ok=True)
    titulo_arq = cv.slug(roteiro["titulo"])
    for fmt in formatos:
        W, H = DIM[fmt]
        leg = a.legendas == "sim" or (a.legendas == "auto" and bool(canal.get("fern_legendas", cfg.get("fern_legendas", fmt == "9x16"))))
        js, cues = CP.compilar(spec, duracoes, palavras, W, H, a.fps, leg, cauda_final=1.6)
        job = pasta / f"fern_{fmt}"
        if job.exists():
            shutil.rmtree(job)
        shutil.copytree(pasta / "assets", job / "assets") if (pasta / "assets").is_dir() else None
        RD.preparar_pasta(job, js)
        cv.salvar_json(pasta / f"spec_runtime_{fmt}.json", js)
        cv.info(f"   {fmt}: auditoria visual (um quadro por corte)...")
        try:
            avisos = RD.auditar(job, js, pasta / f"auditoria_{fmt}.jpg", cv.info)
        except Exception as e:  # noqa: BLE001
            cv.erro(f"a auditoria falhou: {str(e)[:500]}")
        for av in avisos:
            cv.info(f"   AVISO: {av}")
        cv.info(f"   folha de contato: {pasta / ('auditoria_' + fmt + '.jpg')}")
        if a.auditar:
            continue
        mix = AU.mixar(narracao, js["duracao"], cues, pasta / f"mix_{fmt}.wav")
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
    desc = roteiro.get("descricao", "")
    if creditos:
        desc += "\n\nImagens de arquivo (Wikimedia Commons):\n" + "\n".join(f"{m['titulo']} — {m['autor']} ({m['licenca']})" for m in creditos)
    roteiro["descricao"] = desc
    cv.salvar_publicacao(roteiro, pasta)
    if spec.get("fatos_a_conferir"):
        with open(pasta / "publicacao.txt", "a", encoding="utf-8") as f:
            f.write("\nFATOS A CONFERIR ANTES DE PUBLICAR (gerados pela IA):\n" + "\n".join(f"- {x}" for x in spec["fatos_a_conferir"]) + "\n")
    cv.info(f"\nPRONTO. Veja a pasta: {saida}")


if __name__ == "__main__":
    main()
