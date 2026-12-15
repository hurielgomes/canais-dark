"""Diretor do motor explainer_code (pack corkboard).

Converte o roteiro da Fabrica (cenas com narracao) em `scene.json`: para cada cena, qual
prova aparece no mural (foto, documento, livro-caixa, jornal, bilhete), titulo, legenda e um
contador opcional.

Tres caminhos, todos validados pelo mesmo `validar_cena`:
  - MyHub Bridge (sem gastar tokens)  -> `direcao_myhub`
  - local, sem IA (regras simples)    -> `direcao_local`   (usado em --simular e como reserva)
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable

KINDS = ("photo", "document", "ledger", "newspaper", "note")
MAX_ROWS = {"document": 8, "ledger": 12}

PROMPT = """Voce e o diretor de arte de um canal de misterio/investigacao. O video usa um MURAL DE CORTICA:
a cada cena a camera mostra UMA prova presa no mural, ligada por fio vermelho a proxima.

Para CADA cena do roteiro abaixo, devolva uma entrada em "acts" (mesma ordem e mesma quantidade).
Responda SOMENTE com JSON valido, sem texto antes ou depois, neste formato:

{{"acts": [
  {{"title": "ate 26 caracteres",
    "caption": "frase curta de tela, ate 80 caracteres (nao copie a narracao inteira)",
    "exhibit": {{ ... uma das provas abaixo ... }},
    "metric": {{"label": "ate 24 caracteres", "prefix": "R$ ", "suffix": "", "from": 0, "to": 12345, "alert": false}}   <- OPCIONAL, so se a cena tiver um numero importante
  }}
]}}

Provas possiveis (campo "kind"):
- {{"kind":"photo","caption":"LEGENDA CURTA (ate 18 caracteres)"}}
- {{"kind":"document","heading":"TITULO","subtitle":"opcional","rows":[["campo","valor"], ... ate 8 linhas],"redact":[indice de linha a tarjar],"circle":{{"row":1,"at":2.4}},"stamp":{{"text":"APROVADO","at":4.5}},"seal":true}}
- {{"kind":"ledger","heading":"LIVRO-CAIXA","rows":[["descricao","valor"], ... ate 12 linhas],"highlight":{{"row":2,"at":2.3}},"total":["SALDO","R$ 0"]}}
- {{"kind":"newspaper","masthead":"Nome do Jornal","headline":"Manchete curta","caption":"legenda da foto"}}
- {{"kind":"note","text":"bilhete curto, ate 90 caracteres"}}

Regras:
- A PRIMEIRA cena usa "photo". A ULTIMA cena usa "newspaper" ou "note".
- Alterne os tipos; nao repita o mesmo tipo em cenas seguidas.
- "circle", "highlight" e "stamp" sao opcionais; "at" e em segundos desde o inicio da cena (use valores entre 1.5 e 4).
- Use apenas fatos que ja estejam na narracao. Nao invente nomes reais de pessoas ou empresas.
- Textos em {idioma}.

CANAL: {canal}
TEMA: {tema}

CENAS DO ROTEIRO:
{cenas}
"""


def _txt(v: Any, n: int) -> str:
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def _num(v: Any, padrao: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return padrao


def validar_cena(bruto: dict[str, Any], duracoes: list[float], meta: dict[str, Any]) -> dict[str, Any]:
    """Valida e normaliza o JSON do diretor. Levanta ValueError se for irrecuperavel."""
    acts_in = bruto.get("acts") if isinstance(bruto, dict) else None
    if not isinstance(acts_in, list) or len(acts_in) != len(duracoes):
        raise ValueError(f"esperava {len(duracoes)} atos, veio {len(acts_in) if isinstance(acts_in, list) else 'nenhum'}")
    inicio = 0.0
    acts = []
    for i, (a, d) in enumerate(zip(acts_in, duracoes)):
        if not isinstance(a, dict):
            raise ValueError(f"ato {i + 1} nao e objeto")
        ex_in = a.get("exhibit") if isinstance(a.get("exhibit"), dict) else {}
        kind = ex_in.get("kind") if ex_in.get("kind") in KINDS else "note"
        ex: dict[str, Any] = {"kind": kind}
        if kind == "photo":
            ex["caption"] = _txt(ex_in.get("caption") or a.get("title"), 18)
        elif kind in ("document", "ledger"):
            rows = [[_txt(r[0], 26), _txt(r[1], 18)] for r in (ex_in.get("rows") or [])
                    if isinstance(r, (list, tuple)) and len(r) >= 2][: MAX_ROWS[kind]]
            if not rows:
                rows = [["—", "—"]]
            ex["heading"] = _txt(ex_in.get("heading"), 28)
            ex["rows"] = rows
            if kind == "document":
                ex["subtitle"] = _txt(ex_in.get("subtitle"), 44)
                ex["redact"] = [int(k) for k in (ex_in.get("redact") or []) if str(k).isdigit() and int(k) < len(rows)]
                ex["seal"] = bool(ex_in.get("seal"))
                c = ex_in.get("circle")
                if isinstance(c, dict):
                    ex["circle"] = {"row": min(max(int(_num(c.get("row"))), 0), len(rows) - 1),
                                    "at": min(max(_num(c.get("at"), 2.2), 1.0), max(d - 1.5, 1.0))}
                s = ex_in.get("stamp")
                if isinstance(s, dict) and s.get("text"):
                    ex["stamp"] = {"text": _txt(s["text"], 14), "at": min(max(_num(s.get("at"), 3.5), 1.5), max(d - 1.0, 1.5))}
            else:
                h = ex_in.get("highlight")
                if isinstance(h, dict):
                    ex["highlight"] = {"row": min(max(int(_num(h.get("row"))), 0), len(rows) - 1),
                                       "at": min(max(_num(h.get("at"), 2.2), 1.0), max(d - 1.5, 1.0))}
                t = ex_in.get("total")
                if isinstance(t, (list, tuple)) and len(t) >= 2:
                    ex["total"] = [_txt(t[0], 16), _txt(t[1], 14)]
        elif kind == "newspaper":
            ex["masthead"] = _txt(ex_in.get("masthead"), 24)
            ex["headline"] = _txt(ex_in.get("headline") or a.get("title"), 44)
            ex["caption"] = _txt(ex_in.get("caption"), 60)
            ex["photo"] = {}
        else:
            ex["text"] = _txt(ex_in.get("text") or a.get("caption") or a.get("title"), 90)
        ato: dict[str, Any] = {
            "start": round(inicio, 3), "end": round(inicio + d, 3),
            "title": _txt(a.get("title"), 26) or f"Cena {i + 1}",
            "caption": _txt(a.get("caption"), 80),
            "text": _txt(a.get("text"), 600),
            "exhibit": ex,
        }
        m = a.get("metric")
        if isinstance(m, dict) and m.get("to") is not None:
            ato["metric"] = {"label": _txt(m.get("label"), 24), "prefix": _txt(m.get("prefix"), 4),
                             "suffix": _txt(m.get("suffix"), 6), "from": _num(m.get("from")), "to": _num(m.get("to")),
                             "alert": bool(m.get("alert"))}
        acts.append(ato)
        inicio += d
    # regras de variedade do prompt: primeira = foto; sem tipos iguais seguidos
    acts[0]["exhibit"] = acts[0]["exhibit"] if acts[0]["exhibit"]["kind"] == "photo" else {
        "kind": "photo", "caption": _txt(acts[0]["title"], 18)}
    return {"meta": meta, "acts": acts}


# ───────────────────────── Caminho local (sem IA) ─────────────────────────
_NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d{3})+|\d+(?:,\d+)?)(?:\s*(milh(?:ões|ão|oes|ao)|bilh(?:ões|ão|oes|ao)|mil))?", re.I)


def _numero(narracao: str):
    """Procura um numero relevante na narracao: devolve (valor, prefixo, sufixo) ou None."""
    melhor = None
    for m in _NUM.finditer(narracao):
        bruto = m.group(1).replace(".", "").replace(",", ".")
        try:
            v = float(bruto)
        except ValueError:
            continue
        mult = (m.group(2) or "").lower()
        if mult.startswith("bilh"):
            v *= 1e9
        elif mult.startswith("milh"):
            v *= 1e6
        elif mult == "mil":
            v *= 1e3
        if v >= 100 and (melhor is None or v > melhor):
            melhor = v
    return melhor


def direcao_local(roteiro: dict[str, Any], duracoes: list[float], meta: dict[str, Any]) -> dict[str, Any]:
    """Heuristica deterministica: alterna provas, titulo/legenda a partir da narracao."""
    cenas = roteiro["cenas"]
    n = len(cenas)
    ciclo = ["photo", "document", "ledger", "note", "document", "photo", "ledger"]
    acts = []
    for i, c in enumerate(cenas):
        fala = re.sub(r"\s+", " ", c["narracao"]).strip()
        frases = [f.strip() for f in re.split(r"(?<=[.!?])\s+", fala) if f.strip()]
        palavras = fala.split()
        titulo = " ".join(palavras[:4]).strip(",.;:!?")
        kind = "newspaper" if i == n - 1 and n > 2 else ciclo[i % len(ciclo)]
        if i == 0:
            kind = "photo"
        legenda = frases[0] if frases else fala
        ex: dict[str, Any] = {"kind": kind}
        if kind == "photo":
            ex["caption"] = f"CENA {i + 1:02d}"
        elif kind == "document":
            ex.update(heading=f"Registro {i + 1:02d}", rows=[[" ".join(f.split()[:3]), " ".join(f.split()[3:6]) or "—"]
                                                                for f in (frases[:5] or [fala])],
                      circle={"row": 0, "at": 2.4}, seal=True)
        elif kind == "ledger":
            ex.update(heading="Livro-caixa", rows=[[" ".join(f.split()[:3]), f"{(k + 1) * 100}"] for k, f in enumerate(frases[:6] or [fala])],
                      highlight={"row": 0, "at": 2.3})
        elif kind == "newspaper":
            ex.update(masthead="O Jornal", headline=titulo or "Ultimas noticias", caption=legenda[:60])
        else:
            ex["text"] = legenda
        ato: dict[str, Any] = {"title": titulo or f"Cena {i + 1}", "caption": legenda, "text": fala, "exhibit": ex}
        v = _numero(fala)
        if v:
            ato["metric"] = {"label": "Valor citado", "prefix": "", "from": 0, "to": v}
        acts.append(ato)
    return validar_cena({"acts": acts}, duracoes, meta)


# ───────────────────────── Caminho MyHub ─────────────────────────
def _extrair_json(resposta: str) -> dict[str, Any]:
    texto = (resposta or "").strip()
    texto = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto, flags=re.I)
    try:
        return json.loads(texto)
    except ValueError:
        ini, fim = texto.find("{"), texto.rfind("}")
        if ini < 0 or fim <= ini:
            raise ValueError("resposta sem JSON")
        return json.loads(texto[ini: fim + 1])


def direcao_myhub(llm: Callable[..., str], roteiro: dict[str, Any], duracoes: list[float], meta: dict[str, Any],
                  canal: dict[str, Any], tema: str, log: Callable[[str], None] = print, tentativas: int = 2) -> dict[str, Any]:
    cenas = "\n".join(f"{i}. {c['narracao']}" for i, c in enumerate(roteiro["cenas"], 1))
    prompt = PROMPT.format(idioma=meta.get("lang", "pt-BR"), canal=canal.get("nome") or canal.get("id") or "canal",
                           tema=tema, cenas=cenas)
    ultimo: Exception | None = None
    for t in range(1, tentativas + 1):
        try:
            bruto = _extrair_json(llm(prompt, json_mode=True))
            # o texto de narracao nao precisa ser devolvido pela IA: a Fabrica ja o tem
            for a, c in zip(bruto.get("acts", []), roteiro["cenas"]):
                if isinstance(a, dict):
                    a["text"] = c["narracao"]
            return validar_cena(bruto, duracoes, meta)
        except Exception as e:  # noqa: BLE001
            ultimo = e
            log(f"   direcao MyHub, tentativa {t}/{tentativas} invalida: {str(e)[:160]}")
            prompt += "\n\nATENCAO: a resposta anterior foi invalida (" + str(e)[:120] + "). Devolva apenas o JSON no formato pedido."
    raise RuntimeError(f"MyHub nao devolveu uma direcao valida: {ultimo}")
