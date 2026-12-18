#!/usr/bin/env python3
"""Motor explainer_code: video em codigo (Three.js + Chromium + FFmpeg) a partir do roteiro da Fabrica.

Fluxo (mesmo esqueleto dos outros motores):
  1. roteiro  (cv.gerar_roteiro, MyHub/Gemini como ja configurado)
  2. voz      (cv.gerar_voz: Kokoro/Voicebox; uma cena = um ato do mural)
  3. direcao  (MyHub Bridge ou local) -> scene.json validado
  4. render   (node explainer_code/core/build-film.mjs, com a SUA narracao)

Exemplo:
  python criar_explainer.py arquivo-secreto "O caso da caixa postal 409" --formatos 16x9,9x16
  python criar_explainer.py arquivo-secreto "Teste" --simular --formatos 16x9
"""
from __future__ import annotations

import argparse
import importlib.util  # noqa: F401
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

import criar_video as cv  # noqa: E402
import agente_explainer as ag  # noqa: E402
import diretor_explainer as dx  # noqa: E402
from editorial_rules import ensure_closing_question  # noqa: E402

PACK_PADRAO = "corkboard"
PACKS = {"corkboard": "packs/corkboard/index.html"}
NODE_DIR = RAIZ / "explainer_code"


def roteiro_falso(tema: str) -> dict:
    return {"titulo": f"Teste: {tema}", "descricao": "Descricao de teste.", "tags": ["teste"],
            "gancho_texto": "Ninguem explica isso", "texto_miniatura": "O segredo", "prompt_miniatura": "",
            "cenas": [
                {"narracao": f"Tres empresas dividiam o mesmo endereco, e ninguem sabia por que. O tema de hoje e {tema}.",
                 "imagem": "x", "busca_stock": "x"},
                {"narracao": "O registro de acionistas leva sempre a mesma caixa postal, e o dinheiro de 3 milhoes some em uma noite.",
                 "imagem": "x", "busca_stock": "x"},
                {"narracao": "Na manha seguinte, a empresa pediu falencia. Fim do teste.", "imagem": "x", "busca_stock": "x"}]}


def _llm_myhub(cfg: dict, canal_id: str, pasta: Path, modo: str):
    """Devolve (llm, rotulo) ou (None, None) se nao for para usar o MyHub."""
    if modo == "local":
        return None, None
    try:
        from myhub_llm import bridge_disponivel, criar_llm_myhub
        if modo == "myhub" or bridge_disponivel(cfg, RAIZ):
            return criar_llm_myhub(cfg, RAIZ, cv.info, purpose="direcao_explainer", expected_outputs=["html"],
                                   conversation_mode="new",
                                   chat_scope=f"{canal_id}_{pasta.name}"), "MyHub Bridge"
    except Exception as e:  # noqa: BLE001
        if modo == "myhub":
            raise
        cv.info(f"   MyHub indisponivel ({str(e)[:120]}); direcao local.")
    return None, None


def _checar_node() -> str:
    node = shutil.which("node")
    if not node:
        cv.erro("Node.js 18+ nao encontrado. Instale em nodejs.org e abra um novo terminal.")
    faltando = [m for m in ("numpy", "scipy", "PIL") if __import__("importlib").util.find_spec(m) is None]
    if faltando:
        nomes = {"PIL": "pillow"}
        cv.erro("faltam pacotes Python para o motor explainer_code: " + ", ".join(nomes.get(m, m) for m in faltando) +
                f"\nInstale com: {sys.executable} -m pip install " + " ".join(nomes.get(m, m) for m in faltando))
    if not (NODE_DIR / "node_modules" / "three").is_dir():
        cv.info("   instalando dependencias do explainer_code (npm install, so na primeira vez)...")
        subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=NODE_DIR, check=True, shell=(os.name == "nt"))
    return node


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description="Cria um video com o motor explainer_code (mural de investigacao).")
    ap.add_argument("canal")
    ap.add_argument("tema", nargs="?", default="")
    ap.add_argument("--duracao", type=int)
    ap.add_argument("--categoria", default="curiosidades")
    ap.add_argument("--entrega-format", choices=["16x9", "9x16"])
    ap.add_argument("--roteiro")
    ap.add_argument("--projeto")
    ap.add_argument("--revisar", action="store_true")
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--formatos", default="9x16")
    ap.add_argument("--perfil", default=None)
    ap.add_argument("--estilo", default=PACK_PADRAO,
                    help="pack JSON (corkboard) ou qualquer pasta de explainer_code/estilos/ (modo agente)")
    ap.add_argument("--diretor", choices=["auto", "local", "myhub", "agente"], default="auto",
                    help="agente = o MyHub escreve o HTML inteiro da cena (estilos em explainer_code/estilos/)")
    ap.add_argument("--so-pedido", action="store_true",
                    help="modo agente: gera o pedido (pedido_1.md) para colar no MyHub manualmente e para")
    ap.add_argument("--html-pronto", help="modo agente: HTML obtido a mao no MyHub; so valida (QA) e renderiza")
    ap.add_argument("--rodadas", type=int, default=3, help="modo agente: maximo de tentativas de correcao")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--so-direcao", action="store_true", help="para depois de gerar o scene.json (sem render)")
    a = ap.parse_args()

    estilos_agente = ag.listar_estilos()
    usa_agente = a.diretor == "agente" or a.estilo not in PACKS
    if usa_agente and a.estilo not in estilos_agente:
        cv.erro(f"estilo '{a.estilo}' desconhecido. Packs JSON: {', '.join(sorted(PACKS))}. "
                f"Modo agente: {', '.join(sorted(estilos_agente)) or 'nenhum (rode tools/importar_estilos.py)'}.")

    for prog in ("ffmpeg", "ffprobe"):
        if shutil.which(prog) is None:
            cv.erro(f"'{prog}' nao foi encontrado. Instale o FFmpeg e abra um novo terminal.")

    cfg = cv.carregar_config()
    canal = cv.carregar_canal(a.canal)
    cv.PAUSA_CENA = float(canal["pausa_entre_cenas"])
    cv.PAUSA_GANCHO = float(canal["pausa_gancho"])
    canal["_usa_video"] = False
    duracao = a.duracao or int(canal["duracao_alvo_segundos"])
    formatos = [a.entrega_format] if a.entrega_format else \
        [f.strip() for f in a.formatos.split(",") if f.strip() in cv.FORMATOS]
    if not formatos:
        cv.erro("--formatos deve ser 16x9, 9x16 ou os dois separados por virgula.")

    if a.roteiro:
        base_nome = cv.ler_json(a.roteiro).get("titulo", a.tema or "video")
    elif a.tema or a.projeto:
        base_nome = a.tema or "video"
    else:
        cv.erro('informe o tema entre aspas. Exemplo: python criar_explainer.py canal "Tema do video"')
    if a.projeto:
        pasta = Path(a.projeto).expanduser()
        if not pasta.is_absolute():
            pasta = RAIZ / pasta
        pasta = pasta.resolve()
        if pasta.parent != (RAIZ / "projetos" / a.canal).resolve() or not pasta.is_dir():
            cv.erro("--projeto deve apontar para uma pasta existente diretamente dentro de projetos/<canal>/.")
    else:
        sufixo = f"_{a.entrega_format}" if a.entrega_format else ""
        pasta = RAIZ / "projetos" / a.canal / f"{date.today().isoformat()}_{cv.slug(base_nome)}_explainer{sufixo}"
    pasta.mkdir(parents=True, exist_ok=True)
    cv.info(f"\nProjeto: {pasta}")

    # 1. roteiro ───────────────────────────────────────────────
    cv.info("\n[1/4] Roteiro")
    arq_roteiro = pasta / "roteiro.json"
    if a.roteiro and not arq_roteiro.exists():
        shutil.copy(a.roteiro, arq_roteiro)
    if not arq_roteiro.exists():
        if a.simular:
            cv.salvar_json(arq_roteiro, roteiro_falso(a.tema))
        else:
            cv.salvar_json(arq_roteiro, cv.gerar_roteiro(
                canal, a.tema, duracao, cv.titulos_anteriores(a.canal, pasta), cfg, a.categoria, a.perfil,
                chat_scope=f"explainer_code_{a.canal}_{pasta.name}"))
    else:
        cv.info("   roteiro.json ja existe, usando.")
    roteiro = cv.validar_roteiro(cv.ler_json(arq_roteiro))
    roteiro = ensure_closing_question(roteiro, a.categoria, a.tema, canal.get("tom", ""))
    cv.salvar_json(arq_roteiro, roteiro)
    cv.info(f"   titulo: {roteiro['titulo']} ({len(roteiro['cenas'])} cenas)")
    if a.revisar:
        cv.info(f"\nRevise e edite {arq_roteiro}. Depois retome para continuar.")
        return

    # 2. voz ───────────────────────────────────────────────────
    cv.info("\n[2/4] Voz")
    narracao, duracoes = cv.gerar_voz(roteiro, pasta, canal, a.simular)

    # 3. direcao ───────────────────────────────────────────────
    cv.info("\n[3/4] Direcao do mural")
    meta = {"id": pasta.name, "title": roteiro["titulo"], "brand": canal.get("nome") or a.canal,
            "lang": canal.get("idioma_tts", "pt-BR"),
            "bgm": canal.get("explainer_bgm") or (estilos_agente[a.estilo]["bgm"] if usa_agente else "docu_drone")}
    arq_cena = pasta / "scene.json"
    job_id = cv.slug(pasta.name)[:60]
    env = dict(os.environ)
    env["EXPLAINER_PYTHON"] = sys.executable
    if cfg.get("explainer_chrome_path"):
        env["CHROME_PATH"] = str(cfg["explainer_chrome_path"])
    if usa_agente:
        estilo = ag.carregar_estilo(a.estilo)
        tema_txt = a.tema or roteiro["titulo"]
        if a.so_pedido:
            (pasta / "agente").mkdir(exist_ok=True)
            arq = pasta / "agente" / "pedido_1.md"
            arq.write_text(ag.montar_pedido(estilo, roteiro, duracoes, canal, tema_txt, meta["lang"]), encoding="utf-8")
            cv.info(f"\nPedido pronto: {arq}\nCole no chat do MyHub, salve o bloco ```html como cena.html e rode:\n"
                    f"  python criar_explainer.py {a.canal} \"{tema_txt}\" --estilo {a.estilo} --diretor agente --html-pronto cena.html --projeto <esta pasta>")
            return
        html_pronto = pasta / "agente" / "cena_aprovada.html"
        job_dir = NODE_DIR / "jobs" / job_id
        if a.html_pronto:
            node = _checar_node()
            cv.info(f"   validando o HTML manual: {a.html_pronto}")
            probs = ag.validar_html_manual(Path(a.html_pronto).read_text(encoding="utf-8"), job_id, sum(duracoes),
                                           pasta / "agente", node, env)
            if probs:
                cv.info("\nO QA reprovou o HTML:")
                for p_ in probs[:10]:
                    cv.info("  - " + p_.replace("\n", "\n    ")[:500])
                cv.erro(f"Cole o conteudo de {pasta / 'agente' / 'reparo.md'} no MyHub, salve o novo HTML e rode de novo.")
            cv.info("   HTML manual APROVADO.")
        elif html_pronto.exists():
            cv.info("   cena aprovada ja existe (agente/cena_aprovada.html), reutilizando.")
            job_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(html_pronto, job_dir / "cena.html")
        else:
            node = _checar_node()
            if a.simular:
                llm, rotulo = ag.criar_llm_simulado(estilo, sum(duracoes)), "simulado"
            else:
                llm, rotulo = _llm_myhub(cfg, a.canal, pasta, "myhub")
            cv.info(f"   agente: {rotulo}, estilo {a.estilo}")
            try:
                ag.gerar_cena_agente(llm, estilo, roteiro, duracoes, canal, tema_txt, job_id, pasta / "agente", node, env,
                                     cv.info, max_rodadas=a.rodadas, idioma=meta["lang"],
                                     reenviar_codigo=bool(cfg.get("explainer_agente_reenviar_codigo")))
            except ag.AgenteReprovado as e:
                cv.info("\nProblemas do ultimo QA:")
                for p_ in e.problemas[:8]:
                    cv.info("  - " + p_.replace("\n", "\n    ")[:400])
                cv.erro(str(e))
        if a.so_direcao:
            cv.info(f"\ncena aprovada: {pasta / 'agente' / 'cena_aprovada.html'}")
            return
    elif arq_cena.exists():
        cv.info("   scene.json ja existe, usando (edite-o para ajustar provas e textos).")
        cena = cv.ler_json(arq_cena)
    else:
        modo = "local" if a.simular else a.diretor
        llm, rotulo = _llm_myhub(cfg, a.canal, pasta, modo)
        cena = None
        if llm:
            try:
                cena = dx.direcao_myhub(llm, roteiro, duracoes, meta, canal, a.tema or roteiro["titulo"], cv.info)
                cv.info(f"   direcao: {rotulo}")
            except Exception as e:  # noqa: BLE001
                if a.diretor == "myhub":
                    raise
                cv.info(f"   {str(e)[:200]}\n   usando a direcao local.")
        if cena is None:
            cena = dx.direcao_local(roteiro, duracoes, meta)
            cv.info("   direcao: local (sem IA)")
        cv.salvar_json(arq_cena, cena)
    if a.so_direcao:
        cv.info(f"\nscene.json pronto: {arq_cena}")
        return

    # 4. render ────────────────────────────────────────────────
    cv.info("\n[4/4] Render (Chromium + FFmpeg)")
    node = _checar_node()
    job_dir = NODE_DIR / "jobs" / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    if not usa_agente:
        shutil.copy(arq_cena, job_dir / "scene.json")
    saida = pasta / "saida"
    saida.mkdir(exist_ok=True)
    titulo_arq = cv.slug(roteiro["titulo"])
    for nome in formatos:
        proporcao = nome.replace("x", ":")
        destino = saida / f"{titulo_arq}_{nome}.mp4"
        alvo = f"jobs/{job_id}/cena.html" if usa_agente else f"{PACKS[a.estilo]}?scene=/jobs/{job_id}/scene.json"
        cmd = [node, "core/build-film.mjs", alvo, "--aspect", proporcao, "--fps", str(a.fps),
               "--out", str(destino), "--voice-wav", str(narracao.resolve()), "--bgm", meta["bgm"]]
        cv.info(f"   {nome}: renderizando...")
        r = subprocess.run(cmd, cwd=NODE_DIR, env=env)
        if r.returncode != 0 or not destino.exists():
            cv.erro(f"render {nome} falhou (codigo {r.returncode}). Veja as mensagens acima.")
        try:
            cv.aplicar_branding_video(destino, canal, nome)
        except RuntimeError as e:
            cv.info(f"   aviso: branding nao aplicado ({e})")
    cv.salvar_publicacao(roteiro, pasta)
    cv.info(f"\nPRONTO. Veja a pasta: {saida}")


if __name__ == "__main__":
    main()
