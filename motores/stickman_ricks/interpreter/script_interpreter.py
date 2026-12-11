"""Interpreta roteiros em planos visuais estruturados para o motor Stickman Ricksclips.

O módulo é determinístico e não chama serviços externos. Ele preserva a narração e
produz um storyboard semântico que a próxima camada de renderização consome.
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0"
STYLE = "ricksclips"
FPS = 30

ENVIRONMENTS = {
    "escritorio": ("escritório", "escritorio", "reunião", "reuniao", "computador", "empresa", "trabalho", "salário", "salario"),
    "escola": ("escola", "professor", "aluno", "prova", "sala de aula", "colega", "diretor", "lição", "licao", "caderno"),
    "rua": ("rua", "cidade", "carro", "ônibus", "onibus", "trânsito", "transito", "calçada", "calcada", "loja", "mercado", "vizinho", "street", "sidewalk", "bakery", "shop", "awning", "road", "rain", "car"),
    "casa": ("casa", "cozinha", "quarto", "sala", "família", "familia", "mãe", "mae", "pai", "filho", "geladeira", "sofá", "sofa", "home", "house", "kitchen", "bedroom", "living room"),
    "antigo": ("rei", "rainha", "castelo", "império", "imperio", "roma", "romano", "medieval", "cavaleiro", "soldado", "exército", "exercito", "templo", "pirata", "navio", "século", "seculo"),
    "floresta": ("floresta", "árvore", "arvore", "mata", "selva", "animal", "lobo", "urso", "rio", "montanha", "acampamento"),
    "espaco": ("espaço", "espaco", "planeta", "astronauta", "lua", "marte", "nave", "galáxia", "galaxia", "estrela", "universo"),
    "laboratorio": ("laboratório", "laboratorio", "cientista", "experimento", "pesquisa", "robô", "robo", "máquina", "maquina", "invenção", "invencao"),
}

PROPS = {
    "documento": ("documento", "papel", "carta", "contrato", "bilhete", "lista", "mapa"),
    "telefone": ("telefone", "celular", "ligação", "ligacao", "mensagem", "chamada"),
    "dinheiro": ("dinheiro", "moeda", "nota", "prêmio", "premio", "salário", "salario", "preço", "preco", "dinheiro"),
    "relogio": ("relógio", "relogio", "hora", "minuto", "prazo", "tempo", "atrasado"),
    "veiculo": ("carro", "ônibus", "onibus", "trem", "bicicleta", "moto", "caminhão", "caminhao"),
    "comida": ("comida", "panela", "prato", "bolo", "pizza", "sanduíche", "sanduiche", "café", "cafe", "sopa", "bread", "loaf", "bag", "paper bag", "coffee", "food"),
    "ferramenta": ("martelo", "chave", "ferramenta", "serra", "parafuso", "alavanca"),
    "arma": ("espada", "escudo", "lança", "lanca", "arco", "flecha", "arma"),
    "computador": ("computador", "notebook", "teclado", "monitor", "tela", "servidor"),
    "caixa": ("caixa", "pacote", "presente", "baú", "bau", "encomenda", "bag", "paper bag", "package", "box"),
    "livro": ("livro", "caderno", "manual", "página", "pagina", "biblioteca"),
}

ACTIONS = {
    "correr": ("correu", "corre", "correndo", "fugiu", "foge", "perseguiu", "persegue", "running", "run", "ran", "hurrying", "rushing", "sprinted"),
    "cair": ("caiu", "cai", "caindo", "tropeçou", "tropecou", "desabou", "despencou", "falling", "falls", "fell", "trips", "tripped"),
    "apontar": ("apontou", "aponta", "mostrou", "mostra", "indicou", "indica", "pointing", "points", "pointed", "showing", "shows"),
    "entregar": ("entregou", "entrega", "deu", "passou", "ofereceu"),
    "pegar": ("pegou", "pega", "agarrou", "agarra", "roubou", "rouba", "segurou", "grab", "grabbed", "holding", "held", "picked up", "takes", "took"),
    "olhar": ("olhou", "olha", "observou", "observa", "percebeu", "notou", "encarou", "looking", "notices", "noticed", "sees", "saw"),
    "falar": ("disse", "falou", "gritou", "respondeu", "perguntou", "sussurrou", "avisou", "saying", "says", "shouts", "shouting", "speaks", "speaking"),
    "comemorar": ("venceu", "ganhou", "comemorou", "festejou", "aplaudiu", "vibrou"),
    "discutir": ("brigou", "discutiu", "reclamou", "protestou", "acusou", "ameaçou", "ameacou"),
    "trabalhar": ("trabalhou", "construiu", "consertou", "montou", "escreveu", "digitou", "calculou"),
    "pensar": ("pensou", "imaginou", "planejou", "descobriu", "entendeu", "calculava"),
    "surpresa": ("descobriu", "revelou", "surpreendeu", "percebeu", "ninguém esperava", "ninguem esperava", "de repente", "até que"),
}

MOODS = {
    "tensao": ("perigo", "ameaça", "ameaca", "medo", "perseguição", "perseguicao", "fugiu", "segredo", "risco", "perdeu"),
    "comedia": ("engraçado", "engracado", "ridículo", "ridiculo", "mico", "vergonha", "absurdo", "piada", "zoou", "rindo"),
    "drama": ("chorou", "triste", "sozinho", "perdeu", "morreu", "desistiu", "saudade", "culpa"),
    "triunfo": ("venceu", "ganhou", "vitória", "vitoria", "conseguiu", "sucesso", "libertou"),
}


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def contains_term(text: str, term: str) -> bool:
    n, t = norm(text), norm(term)
    if not t:
        return False
    # Termos curtos como "rio" não podem casar dentro de "funcionário".
    return bool(re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", n))

def hit(text: str, terms: tuple[str, ...]) -> bool:
    return any(contains_term(text, term) for term in terms)


def split_narration(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+|\s+(?=Então|Depois|Enquanto|Mas|Até que|De repente| semanas depois| dias depois)", text, flags=re.I)
    return [p.strip() for p in parts if p.strip()]


def choose_environment(text: str, previous: str | None = None) -> str:
    scores = {key: sum(1 for term in terms if contains_term(text, term)) for key, terms in ENVIRONMENTS.items()}
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return previous or "rua"
    return best


def choose_props(text: str) -> list[str]:
    found = [key for key, terms in PROPS.items() if hit(text, terms)]
    return found[:3] or ["documento"]


def choose_action(text: str) -> str:
    # Regras de surpresa têm prioridade narrativa, sem apagar a ação física principal.
    for action in ("correr", "cair", "apontar", "entregar", "pegar", "comemorar", "discutir", "trabalhar", "olhar", "falar", "pensar"):
        if hit(text, ACTIONS[action]):
            return action
    return "reagir"


def choose_mood(text: str) -> str:
    for mood in ("tensao", "comedia", "drama", "triunfo"):
        if hit(text, MOODS[mood]):
            return mood
    return "curiosidade"


def _source_beats(roteiro: Any) -> tuple[str, list[dict[str, Any]]]:
    if isinstance(roteiro, dict):
        title = str(roteiro.get("titulo") or roteiro.get("title") or "História Stickman").strip()
        raw_scenes = roteiro.get("cenas") or roteiro.get("scenes")
        if isinstance(raw_scenes, list) and raw_scenes:
            beats = []
            for item in raw_scenes:
                if isinstance(item, str):
                    narration, visual = item.strip(), ""
                elif isinstance(item, dict):
                    narration = str(item.get("narracao") or item.get("narration") or item.get("texto") or "").strip()
                    visual = str(item.get("visual") or item.get("descricao_visual") or item.get("acao") or item.get("imagem") or item.get("busca_stock") or "").strip()
                else:
                    continue
                if narration:
                    beats.append({"narration": narration, "visual_hint": visual, "visual_direction": {k: item.get(k) for k in ("ambiente_ricks", "personagem", "acao_principal", "acao_detalhada", "objeto_principal", "interacao_objeto", "expressao", "continuidade", "camera_ricks", "movimento_camera", "efeito_fisico", "props_necessarios") if item.get(k) is not None}})
            if beats:
                return title, beats
        text = str(roteiro.get("texto") or roteiro.get("roteiro") or "").strip()
        if text:
            return title, [{"narration": s, "visual_hint": ""} for s in split_narration(text)]
    elif isinstance(roteiro, str):
        return "História Stickman", [{"narration": s, "visual_hint": ""} for s in split_narration(roteiro)]
    raise ValueError("O roteiro precisa conter texto ou uma lista de cenas com narração.")


def interpret(roteiro: Any, fps: int = FPS, max_scene_seconds: float = 4.8) -> dict[str, Any]:
    title, beats = _source_beats(roteiro)
    if not beats:
        raise ValueError("Nenhuma fala/narração foi encontrada no roteiro.")
    scenes: list[dict[str, Any]] = []
    last_env = None
    frame_cursor = 0
    shot_cycle = ["macro_detalhe", "plano_aberto", "close_rosto", "plano_conjunto", "follow_action"]
    for index, beat in enumerate(beats):
        narration = beat["narration"]
        visual_text = f"{narration} {beat.get('visual_hint', '')} {json.dumps(beat.get('visual_direction', {}), ensure_ascii=False)}".strip()
        words = len(re.findall(r"\b[\wÀ-ÿ'-]+\b", narration))
        seconds = min(max_scene_seconds, max(1.4, words / 3.7))
        frames = max(42, round(seconds * fps))
        direction = beat.get("visual_direction") or {}
        env_hint = str(direction.get("ambiente_ricks") or "").lower()
        env = "rua" if env_hint == "street" else ("escritorio" if env_hint == "study" else choose_environment(visual_text, last_env))
        last_env = env
        action_hint = norm(str(direction.get("acao_principal") or ""))
        action_map = {"correr":"correr", "correr/andar":"correr", "pegar":"pegar", "agarrar":"pegar", "olhar":"olhar", "observar":"olhar", "apontar":"apontar", "cair":"cair", "tropecar":"cair", "falar":"falar", "entregar":"entregar", "comemorar":"comemorar", "discutir":"discutir", "trabalhar":"trabalhar", "pensar":"pensar"}
        action = action_map.get(action_hint, choose_action(visual_text))
        mood = choose_mood(visual_text)
        props = choose_props(visual_text)
        object_hint = norm(str(direction.get("objeto_principal") or ""))
        if object_hint and object_hint not in ("nenhum", "none"):
            if any(x in object_hint for x in ("bread", "pao", "comida", "sacola", "bag")):
                props = ["sacola_pao"] + [p for p in props if p not in ("documento", "caixa", "comida")]
            elif any(x in object_hint for x in ("paper", "papel", "carta", "mapa")) and "documento" not in props: props.insert(0, "documento")
            elif any(x in object_hint for x in ("phone", "telefone", "celular")) and "telefone" not in props: props.insert(0, "telefone")
            elif any(x in object_hint for x in ("clock", "relogio", "watch")) and "relogio" not in props: props.insert(0, "relogio")
        props = props[:3]
        surprise = hit(visual_text, ACTIONS["surpresa"])
        scenes.append({
            "id": f"scene_{index + 1:02d}",
            "narration": narration,
            "visual_hint": beat.get("visual_hint", ""),
            "visual_direction": direction,
            "environment": env,
            "action": action,
            "mood": mood,
            "props": props,
            "cast": ["protagonista", "coadjuvante"] if hit(visual_text, ("chefe", "amigo", "rival", "colega", "rei", "soldado", "professor", "mãe", "mae", "pai", "policial", "cliente")) else ["protagonista"],
            "camera": {"macro":"macro_detalhe", "close":"close_rosto", "aberto":"plano_aberto", "conjunto":"plano_conjunto", "follow":"follow_action"}.get(str(direction.get("camera_ricks") or "").lower(), shot_cycle[index % len(shot_cycle)]),
            "lighting": {"tensao": "moon_blue", "comedia": "warm_stage", "drama": "golden_violet", "triunfo": "golden_key", "curiosidade": "neutral_cinematic"}[mood],
            "visual_event": "reveal" if surprise else ("impact" if action in ("cair", "comemorar", "discutir") else "continuous_action"),
            "start_frame": frame_cursor,
            "end_frame": frame_cursor + frames - 1,
            "duration_frames": frames,
        })
        frame_cursor += frames
    return {
        "schema_version": SCHEMA_VERSION,
        "title": title,
        "visual_style": STYLE,
        "fps": fps,
        "total_frames": frame_cursor,
        "duration_seconds": round(frame_cursor / fps, 2),
        "characters": [
            {"id": "protagonista", "role": "hero", "visual_style": STYLE, "continuity": "same_character_all_scenes"},
            {"id": "coadjuvante", "role": "support", "visual_style": STYLE, "continuity": "reuse_when_present"},
        ],
        "scenes": scenes,
        "quality_rules": [
            "preserve_ricksclips_visual_style", "white_bean_heads_with_visible_brows",
            "inked_toon_characters", "painted_toon_3d_environment", "continuous_camera_motion",
            "character_or_story_prop_visible_in_every_shot", "at_least_four_motion_layers_per_shot",
        ],
        "limitations": [
            "Storyboard semântico beta: palavras-chave orientam ambiente, ação e objetos.",
            "A renderização dinâmica de cenários/personagens por este storyboard será conectada na próxima etapa do motor.",
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Interpreta um roteiro e gera storyboard Ricksclips.")
    ap.add_argument("input", help="Arquivo .txt ou .json do roteiro")
    ap.add_argument("--out", default="storyboard.json")
    args = ap.parse_args()
    source = Path(args.input)
    if not source.is_file():
        raise SystemExit(f"Arquivo de roteiro não encontrado: {source}")
    if source.suffix.lower() == ".json":
        data = json.loads(source.read_text(encoding="utf-8-sig"))
    else:
        data = source.read_text(encoding="utf-8-sig")
    board = interpret(data)
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(board, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Storyboard gerado: {target.resolve()}")
    print(f"Título: {board['title']} | Cenas: {len(board['scenes'])} | Duração estimada: {board['duration_seconds']}s")
    for scene in board["scenes"]:
        print(f"  {scene['id']}: {scene['environment']} / {scene['action']} / {scene['camera']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
