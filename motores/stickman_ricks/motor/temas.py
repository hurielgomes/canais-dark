"""Ideias de tema virais (botão "Buscar ideias" da interface e --temas). Guarda gancho/virada para o roteiro usar depois."""
from __future__ import annotations
import json, re
from datetime import date
from pathlib import Path

from . import direcao as D, viral as VI


def validar(r, n, tipo, anteriores=()):
    ts = [t for t in (r.get("temas") or []) if str(t.get("titulo", "")).strip() and str(t.get("gancho", "")).strip()]
    if len(ts) < max(3, n // 2):
        raise ValueError("poucos temas válidos (cada um precisa de titulo e gancho)")
    for t in ts:
        t["titulo"] = re.sub(r"\s+", " ", str(t["titulo"])).strip()[:90]
        t["tipo"] = t.get("tipo") if t.get("tipo") in VI.TIPOS else "situacao"
        try: t["nota"] = max(1, min(10, int(t.get("nota", 5))))
        except (TypeError, ValueError): t["nota"] = 5
    ant = {re.sub(r"\W+", " ", x.lower()).strip() for x in anteriores}
    ts = [t for t in ts if re.sub(r"\W+", " ", t["titulo"].lower()).strip() not in ant]
    primeiras = {}
    for t in ts:
        p = t["titulo"].split()[0].lower().strip(",.:;!?")
        primeiras[p] = primeiras.get(p, 0) + 1
    rep = [p for p, c in primeiras.items() if c > 2]
    if rep:
        raise ValueError(f"mais de 2 títulos começam com '{rep[0]}'; varie o formato dos títulos")
    if tipo not in VI.TIPOS:
        distintos = len({t["tipo"] for t in ts}); minimo = min(4, max(2, n // 3))
        if distintos < minimo:
            raise ValueError(f"só {distintos} tipo(s) de história; use pelo menos {minimo} entre {', '.join(VI.TIPOS)}")
        if max(sum(1 for t in ts if t["tipo"] == k) for k in VI.TIPOS) > max(2, -(-n // 3)):
            raise ValueError("tipos repetidos demais; no máximo 2 temas do mesmo tipo")
    return sorted(ts, key=lambda t: -t["nota"])


def gerar(llm, canal, n, tipo, longo, anteriores, parse, log, foco=""):
    return D._json(llm, VI.prompt_temas(canal, n, tipo, longo, anteriores, foco), lambda r: validar(r, n, tipo, anteriores), parse, log, "temas")


def _arq(raiz, nome_canal):
    return Path(raiz) / "projetos" / nome_canal / "temas_stickman.json"


def salvar(raiz, nome_canal, temas):
    a = _arq(raiz, nome_canal); a.parent.mkdir(parents=True, exist_ok=True)
    antigos = []
    if a.is_file():
        try: antigos = json.loads(a.read_text(encoding="utf-8"))
        except ValueError: antigos = []
    novos = {t["titulo"] for t in temas}
    a.write_text(json.dumps(([t for t in antigos if t.get("titulo") not in novos] + temas)[-200:], ensure_ascii=False, indent=1), encoding="utf-8")


def achar(raiz, nome_canal, titulo):
    a = _arq(raiz, nome_canal)
    if not a.is_file(): return None
    try: lista = json.loads(a.read_text(encoding="utf-8"))
    except ValueError: return None
    alvo = re.sub(r"\W+", " ", str(titulo).lower()).strip()
    return next((t for t in reversed(lista) if re.sub(r"\W+", " ", str(t.get("titulo", "")).lower()).strip() == alvo), None)


def notas_do_tema(t):
    if not t: return ""
    return ("IDEIA APROVADA PARA ESTE TEMA (siga a essência, melhore à vontade):\n"
            f"- gancho: {t.get('gancho', '')}\n- motor de ritmo: {t.get('motor', '')}\n- virada: {t.get('virada', '')}\n- final: {t.get('final', '')}")


def sugerir(canal, nome_canal, n, cfg, categoria, anteriores, raiz, info, erro):
    """Chamado por criar_video.sugerir_ideias quando o motor é 'stickman'. Devolve lista de títulos, ou None para usar o gerador padrão."""
    import criar_video as cv
    if cv._provedor_texto_etapa(cfg, "roteiro") != "myhub":
        return None
    from myhub_llm import criar_llm_myhub
    llm = criar_llm_myhub(cfg, raiz, info, purpose="temas virais stickman", expected_outputs=["json"], chat_scope=f"stickman_temas_{nome_canal}_{date.today().isoformat()}")
    cat = categoria or {}
    foco = " ".join(x for x in (cat.get("name", ""), (cat.get("editorial_profile") or {}).get("objective", "")) if x)
    info("   pedindo temas virais do Stickman via MyHub Bridge...")
    temas = gerar(llm, canal, n, None, False, anteriores, cv._parse_json, info, foco)
    salvar(raiz, nome_canal, temas)
    info("   temas recebidos (tipos: " + ", ".join(sorted({t['tipo'] for t in temas})) + ")")
    return [t["titulo"] for t in temas][:n]
