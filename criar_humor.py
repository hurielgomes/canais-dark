"""criar_humor.py - motor "Humor Cartoon" (humor_cartoon).
Mesmos argumentos principais do criar_cenas2d.py. Fluxo: roteiro -> voz -> direcao (IA ou local) -> props (biblioteca/MyHub) -> render (navegador headless) -> montagem.
Requer: pip install playwright (usa o Chromium/Chrome/Edge ja instalado) e FFmpeg."""
import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

import criar_video as cv
from editorial_rules import ensure_closing_question
from humor import compilar, diretor, props_ia, tempos, vocab
from humor.render import RUNTIME, renderizar_cena

VERSAO_HUMOR = "1"
VERSAO_DIRECAO = "2"


def _sha(obj):
    return hashlib.sha1(json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()[:16]


def _hash_runtime():
    h = hashlib.sha1()
    for f in sorted(RUNTIME.glob("*.*")):
        h.update(f.read_bytes())
    return h.hexdigest()[:12]


def _fonte_uri(canal):
    cand = [canal.get("humor_fonte")] if canal.get("humor_fonte") else []
    cand.append(str(RAIZ / "estudio" / "estudio" / "cenas2d" / "assets" / "fontes" / "Inter-Black.otf"))
    for c in cand:
        if c and Path(c).exists():
            return Path(c).resolve().as_uri()
    return ""


# ---------------------------------------------------------------- voz
def invalidar_voz(roteiro, pasta):
    arq = pasta / "audio" / "hashes.json"
    novos = [_sha(c["narracao"]) for c in roteiro["cenas"]]
    if arq.exists():
        antigos = cv.ler_json(arq)
        mudou = len(antigos) != len(novos)
        for i, h in enumerate(novos, 1):
            if i > len(antigos) or antigos[i - 1] != h:
                (pasta / "audio" / f"{i:02d}.wav").unlink(missing_ok=True)
                (pasta / "audio" / f"palavras_{i:02d}.json").unlink(missing_ok=True)
                mudou = True
        if mudou:
            (pasta / "narracao.wav").unlink(missing_ok=True)
    return novos


# ---------------------------------------------------------------- IA
def criar_llm(modo, cfg, chat_scope="humor"):
    """-> (llm, nome). modo: myhub | gemini | auto | local."""
    modo = str(modo or "auto").lower()
    if modo == "local":
        return None, "local"
    if modo in ("auto", "myhub"):
        try:
            from myhub_llm import bridge_disponivel, criar_llm_myhub
            if modo == "myhub" or bridge_disponivel(cfg, RAIZ):
                return criar_llm_myhub(cfg, RAIZ, cv.info, chat_scope=chat_scope), "MyHub Bridge"
        except Exception as e:  # noqa
            cv.info(f"   MyHub Bridge indisponivel ({str(e)[:140]}).")
            if modo == "myhub":
                return None, "local"
    if modo in ("auto", "gemini") and cfg.get("gemini_api_key"):
        try:
            import diretor_m1
            return diretor_m1.llm_gemini(cfg, cv), "Gemini"
        except Exception as e:  # noqa
            cv.info(f"   Gemini indisponivel ({str(e)[:100]}).")
    return None, "local"


def montar_direcao(roteiro, duracoes, palavras, canal, cfg, modo, pasta, chat_scope):
    arq = pasta / "humor" / "direcao.json"
    arq.parent.mkdir(exist_ok=True)
    chave = _sha([VERSAO_DIRECAO, [c["narracao"] for c in roteiro["cenas"]], [round(d, 1) for d in duracoes], modo, canal.get("humor_personagem"), canal.get("humor_elenco")])
    if arq.exists():
        antigo = cv.ler_json(arq)
        if antigo.get("manual") or antigo.get("chave") == chave:
            cv.info("   direcao.json reaproveitada" + (" (editada por voce)" if antigo.get("manual") else "") + ".")
            return antigo["cenas"], None, antigo.get("conceito")
    llm, nome_ia = criar_llm(modo, cfg, chat_scope)
    cenas, conceito = None, None
    if llm:
        try:
            cenas, conceito = diretor.dirigir_ia(llm, roteiro, duracoes, palavras, canal, cv.info, cv)
            cv.info(f"   direcao: {nome_ia}")
        except Exception as e:  # noqa
            cv.info(f"   direcao por {nome_ia} falhou ({str(e)[:160]}); usando o diretor local.")
            llm = None
    if cenas is None:
        cenas = diretor.dirigir_local(roteiro, canal, cv.info)
        cv.info("   direcao: local (palavras-chave + biblioteca)")
    cv.salvar_json(arq, {"chave": chave, "ia": nome_ia if llm else "local", "manual": False, "conceito": conceito, "cenas": cenas})
    if conceito:
        cv.info(f"   conceito visual: {str(conceito.get('ideia_central', ''))[:150]}")
    return cenas, llm, conceito


def preparar_props(direcoes, llm, pasta):
    pedidos = []
    for d in direcoes:
        for p in (d.get("props") or []):
            ref = vocab.slug(p.get("ref") or p.get("nome") or "")
            if ref:
                pedidos.append({"nome": ref, "descricao": p.get("novo"), "m": p.get("maior_dimensao_m")})
    mapa, rel = props_ia.preparar(pedidos, llm, cv.info, pasta / "humor" / "props_recebidos")
    cv.salvar_json(pasta / "humor" / "props.json", rel)
    novos = [r["nome"] for r in rel if r.get("origem") == "ia" and r.get("status") != "reprovado"]
    if novos:
        cv.info(f"   {len(novos)} prop(s) novo(s) salvo(s) na biblioteca: {', '.join(novos)}")
    return mapa


# ---------------------------------------------------------------- render
def _render_worker(args):
    idx, plano, destino, fps, gpu = args
    try:
        renderizar_cena(plano, destino, fps=fps, gpu=gpu)
        return idx, None
    except Exception as e:  # noqa
        return idx, str(e)[:400]


def renderizar_formato(nome, w, h, roteiro, direcoes, palavras, duracoes, props_svg, canal, pasta, lacunas, fonte):
    fps = cv.FPS
    segdir = pasta / "segmentos" / nome
    segdir.mkdir(parents=True, exist_ok=True)
    marcos, acum = [0], 0.0
    for d in duracoes:
        acum += d
        marcos.append(round(acum * fps))
    rt = _hash_runtime()
    lista, pendentes, planos = [], [], []
    for i, d in enumerate(direcoes):
        n = marcos[i + 1] - marcos[i]
        plano = compilar.compilar_cena(d, palavras[i], duracoes[i], w, h, props_svg, fonte, canal, lacunas.setdefault("itens", []), i + 1)
        plano["dur"] = round(n / fps, 3)
        planos.append(plano)
        seg = segdir / f"cena_{i + 1:02d}.mp4"
        hh = _sha([VERSAO_HUMOR, rt, plano, n, fps])
        marca = seg.with_suffix(".hash")
        if seg.exists() and marca.exists() and marca.read_text().strip() == hh:
            cv.info(f"   [{nome}] cena {i + 1}/{len(direcoes)} (cache)")
        else:
            pendentes.append((i, plano, str(seg), fps, n, marca, hh))
        lista.append(f"file '{seg.name}'")
    if pendentes:
        trab = max(1, min(len(pendentes), int(canal.get("humor_processos") or canal.get("render_processos") or max(1, min(4, (os.cpu_count() or 2) // 2)))))
        info = {p[0]: p for p in pendentes}
        tarefas = [(p[0], dict(p[1]), p[2], p[3], bool(canal.get("humor_gpu", False))) for p in pendentes]
        if trab == 1:
            resultados = (_render_worker(t) for t in tarefas)
            pool = None
        else:
            from concurrent.futures import ProcessPoolExecutor
            pool = ProcessPoolExecutor(max_workers=trab)
            resultados = pool.map(_render_worker, tarefas)
        try:
            for idx, err in resultados:
                if err:
                    cv.erro(f"falha ao renderizar a cena {idx + 1}: {err}")
                info[idx][5].write_text(info[idx][6])
                cv.info(f"   [{nome}] cena {idx + 1}/{len(direcoes)}")
        finally:
            if pool:
                pool.shutdown(cancel_futures=True)
    (segdir / "lista.txt").write_text("\n".join(lista), encoding="utf-8")
    return segdir, planos, bool(pendentes)


def montar_final(nome, segdir, narracao, musica, duracoes, canal, pasta, titulo_arq, refazer=False):
    saida = pasta / "saida"
    saida.mkdir(exist_ok=True)
    destino = saida / f"{titulo_arq}_{nome}.mp4"
    parcial = saida / f"{titulo_arq}_{nome}.parcial.mp4"
    if destino.exists() and not refazer:
        cv.info(f"   [{nome}] ja existe, pulando.")
        return destino
    destino.unlink(missing_ok=True)
    parcial.unlink(missing_ok=True)
    total = sum(duracoes)
    fim = f"{max(0, total - cv.FADE):.2f}"
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "lista.txt", "-i", str(narracao.resolve())]
    if musica:
        cmd += ["-stream_loop", "-1", "-i", str(Path(musica).resolve())]
        audio = (f"[1:a]afade=t=in:st=0:d={cv.FADE},afade=t=out:st={fim}:d={cv.FADE}[n];"
                 f"[2:a]volume={float(canal['volume_musica'])},afade=t=in:st=0:d=1.5,"
                 f"afade=t=out:st={fim}:d={cv.FADE}[m];"
                 "[n][m]amix=inputs=2:duration=first:dropout_transition=0,volume=2,"
                 "loudnorm=I=-14:TP=-1.5:LRA=9,alimiter=limit=0.95[a]")
    else:
        audio = f"[1:a]afade=t=in:st=0:d={cv.FADE},afade=t=out:st={fim}:d={cv.FADE},loudnorm=I=-14:TP=-1.5:LRA=9[a]"
    cmd += ["-filter_complex", audio, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(parcial.resolve())]
    cv.rodar(cmd, cwd=segdir)
    parcial.replace(destino)
    cv.info(f"   pronto: {destino}")
    return destino


def palavras_do_video(roteiro):
    """(conjunto de palavras da narracao+titulo, palavra sugerida para o 'comenta'): evita CTA sem relacao com o video."""
    import re as _re
    from collections import Counter
    texto = roteiro.get("titulo", "") + " " + " ".join(c["narracao"] for c in roteiro["cenas"])
    todas = [w for w in _re.findall(r"\w+", texto)]
    conj = {vocab.slug(w) for w in todas}
    cont = Counter(w.lower() for w in todas if len(w) >= 5 and vocab.slug(w) not in compilar.STOP)
    cand = sorted(cont.items(), key=lambda kv: (-kv[1], -len(kv[0])))
    return conj, (cand[0][0].upper() if cand else "EU")


def roteiro_falso(tema):
    return {"titulo": f"Teste: {tema}", "descricao": "Descricao de teste.", "tags": ["teste"],
            "gancho_texto": "E se isso acontecesse?", "texto_miniatura": "E se?", "prompt_miniatura": "",
            "cenas": [
                {"narracao": f"E se a gravidade sumisse por cinco segundos? O copo na sua mesa ia explodir de susto!", "imagem": "x", "busca_stock": "x"},
                {"narracao": "Os carros voam pela rua, a energia do corpo chega a 2000 calorias e todo mundo flutua sem entender nada.", "imagem": "x", "busca_stock": "x"},
                {"narracao": "Agora me conta: qual seria a sua reação?", "imagem": "x", "busca_stock": "x"}]}


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa
        pass
    ap = argparse.ArgumentParser(description="Cria um video de humor em animacao cartoon (motor humor_cartoon).")
    ap.add_argument("canal")
    ap.add_argument("tema", nargs="?", default="")
    ap.add_argument("--duracao", type=int)
    ap.add_argument("--categoria", default="humor")
    ap.add_argument("--entrega-format", choices=["16x9", "9x16"])
    ap.add_argument("--roteiro")
    ap.add_argument("--projeto")
    ap.add_argument("--revisar", action="store_true")
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--formatos", default="9x16")
    ap.add_argument("--perfil", default=None)
    ap.add_argument("--diretor", choices=["auto", "local", "gemini", "myhub"], default=None,
                    help="IA da direcao (padrao: config.json -> humor_diretor_padrao / m1_diretor_padrao; auto = MyHub se instalado, senao Gemini, senao local)")
    a = ap.parse_args()

    for prog in ("ffmpeg", "ffprobe"):
        if shutil.which(prog) is None:
            cv.erro(f"'{prog}' nao foi encontrado. Instale o FFmpeg e abra um novo terminal.")
    try:
        import playwright  # noqa: F401
    except ImportError as e:
        cv.erro(f"o Python que esta rodando o motor humor nao encontrou o Playwright ({e}).\n"
                f"   Python em uso: {sys.executable}\n"
                f"   Instale NESTE Python: \"{sys.executable}\" -m pip install playwright")

    cfg = cv.carregar_config()
    canal = cv.carregar_canal(a.canal)
    cv.PAUSA_CENA = float(canal["pausa_entre_cenas"])
    cv.PAUSA_GANCHO = float(canal["pausa_gancho"])
    canal["_usa_video"] = False
    duracao = a.duracao or int(canal["duracao_alvo_segundos"])
    formatos = [a.entrega_format] if a.entrega_format else [f.strip() for f in a.formatos.split(",") if f.strip() in cv.FORMATOS]
    if not formatos:
        cv.erro("--formatos deve ser 16x9, 9x16 ou os dois separados por virgula.")

    if a.roteiro:
        base_nome = cv.ler_json(a.roteiro).get("titulo", a.tema or "video")
    elif a.tema or a.projeto:
        base_nome = a.tema or "video"
    else:
        cv.erro('informe o tema entre aspas. Exemplo: python criar_humor.py exemplo "E se a gravidade sumisse?"')
    if a.projeto:
        pasta = Path(a.projeto).expanduser()
        if not pasta.is_absolute():
            pasta = RAIZ / pasta
        pasta = pasta.resolve()
        if pasta.parent != (RAIZ / "projetos" / a.canal).resolve() or not pasta.is_dir():
            cv.erro("--projeto deve apontar para uma pasta existente diretamente dentro de projetos/<canal>/.")
    else:
        sufixo = f"_{a.entrega_format}" if a.entrega_format else ""
        pasta = RAIZ / "projetos" / a.canal / f"{date.today().isoformat()}_{cv.slug(base_nome)}{sufixo}"
    pasta.mkdir(parents=True, exist_ok=True)
    cv.info(f"\nProjeto: {pasta}")

    # 1. roteiro
    cv.info("\n[1/5] Roteiro")
    arq_roteiro = pasta / "roteiro.json"
    if a.roteiro and not arq_roteiro.exists():
        shutil.copy(a.roteiro, arq_roteiro)
    if not arq_roteiro.exists():
        if a.simular:
            cv.salvar_json(arq_roteiro, roteiro_falso(a.tema or "gravidade"))
        else:
            cv.salvar_json(arq_roteiro, cv.gerar_roteiro(canal, a.tema, duracao, cv.titulos_anteriores(a.canal, pasta), cfg, a.categoria, a.perfil,
                                                         chat_scope=f"{a.canal}_{pasta.name}"))
    else:
        cv.info("   roteiro.json ja existe, usando.")
    roteiro = cv.validar_roteiro(cv.ler_json(arq_roteiro))
    roteiro = ensure_closing_question(roteiro, a.categoria, a.tema, canal.get("tom", ""))
    cv.salvar_json(arq_roteiro, roteiro)
    cv.info(f"   titulo: {roteiro['titulo']} ({len(roteiro['cenas'])} cenas)")
    canal["_palavras_video"], cta_auto = palavras_do_video(roteiro)
    canal.setdefault("_cta", canal.get("humor_cta_palavra") or cta_auto)
    if a.revisar:
        cv.info(f"\nRevise e edite {arq_roteiro}. Depois retome para continuar.")
        return

    # 2. voz
    cv.info("\n[2/5] Voz")
    hashes = invalidar_voz(roteiro, pasta)
    narracao, duracoes = cv.gerar_voz(roteiro, pasta, canal, a.simular)
    cv.salvar_json(pasta / "audio" / "hashes.json", hashes)
    palavras = []
    for i, c in enumerate(roteiro["cenas"], 1):
        pausa = cv.PAUSA_GANCHO if i == 1 else cv.PAUSA_CENA
        palavras.append(tempos.palavras_cena(c["narracao"], duracoes[i - 1], pausa, pasta / "audio" / f"{i:02d}.wav", pasta / "audio" / f"palavras_{i:02d}.json",
                                             usar_whisper=bool(canal.get("humor_alinhar", True)) and not a.simular, log=cv.info))

    # 3. direcao + props
    cv.info("\n[3/5] Direcao (cenarios, personagens, objetos, efeitos)")
    modo = str(a.diretor or ("local" if a.simular else (cfg.get("humor_diretor_padrao") or cfg.get("m1_diretor_padrao") or "auto"))).strip().lower()
    direcoes, llm, conceito = montar_direcao(roteiro, duracoes, palavras, canal, cfg, modo, pasta, f"{a.canal}_{pasta.name}")
    if llm is None and modo not in ("local",) and (pasta / "humor" / "direcao.json").exists() and cv.ler_json(pasta / "humor" / "direcao.json").get("ia") != "local":
        llm, _ = criar_llm(modo, cfg, f"{a.canal}_{pasta.name}")   # direcao veio do cache: ainda precisamos da IA para desenhar props novos
    lacunas = {"itens": []}
    direcoes = compilar.normalizar_props(direcoes, lacunas["itens"], conceito)   # aceita variacoes do formato da IA (ex.: ref "novo" + descricao)
    direcoes_cena = compilar.estabilizar_cenarios(direcoes, roteiro, lacunas["itens"], conceito)   # um cenario coerente com o assunto
    mapa_props = preparar_props(direcoes, llm, pasta)

    # 4. render + montagem
    cv.info("\n[4/5] Render e montagem")
    musica = cv.escolher_musica(canal, pasta)
    titulo_arq = cv.slug(roteiro["titulo"])
    fonte = _fonte_uri(canal)
    primeiros = None
    for nome in formatos:
        w, h = cv.FORMATOS[nome]
        segdir, planos, rerender = renderizar_formato(nome, w, h, roteiro, direcoes_cena, palavras, duracoes, mapa_props, canal, pasta, lacunas, fonte)
        primeiros = primeiros or (nome, planos)
        video = montar_final(nome, segdir, narracao, musica, duracoes, canal, pasta, titulo_arq, refazer=rerender)
        try:
            cv.aplicar_branding_video(video, canal, nome)
        except RuntimeError as e:
            cv.info(f"   aviso: branding nao aplicado ({e})")
    vistos, unicas = set(), []
    for it in lacunas["itens"]:
        k = (it["onde"].split(" ", 2)[-1], it["pedido"], it["usado"])
        if k not in vistos:
            vistos.add(k)
            unicas.append(it)
    cv.salvar_json(pasta / "humor" / "lacunas.json", unicas)
    if unicas:
        cv.info(f"   {len(unicas)} pedido(s) da direcao fora do catalogo foram trocados pelo mais proximo (veja humor/lacunas.json).")

    # miniatura: quadro da cena 1 (sem IA de imagem)
    if not (pasta / "miniatura.jpg").exists():
        nome0, planos0 = primeiros
        (pasta / "cache").mkdir(exist_ok=True)
        png = pasta / "cache" / "quadro_cena1.png"
        renderizar_cena(planos0[0], png, so_quadro=min(1.0, max(0.0, planos0[0]["dur"] - 0.1)), gpu=bool(canal.get("humor_gpu", False)))
        imagens = [str(png)]
    else:
        imagens = [str(pasta / "miniatura.jpg")]
    cv.gerar_miniatura(dict(roteiro, prompt_miniatura=""), pasta, cfg, canal, a.simular, imagens, formatos[0])

    # 5. publicacao
    cv.info("\n[5/5] Publicacao")
    cv.salvar_publicacao(roteiro, pasta)
    cv.info(f"\nPRONTO. Veja a pasta: {pasta}\\saida")


if __name__ == "__main__":
    main()
