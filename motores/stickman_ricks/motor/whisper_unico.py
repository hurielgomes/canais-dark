"""Carrega o Whisper UMA vez por execução (cache local primeiro, rede só se preciso) e o injeta em humor.tempos.
O tempos.py da Fábrica recria o modelo e consulta o HuggingFace a cada cena; com limite de requisições (HTTP 429)
isso trava cada cena por ~25 s e cai nos tempos estimados. Aqui o custo é pago no máximo uma vez."""
from __future__ import annotations


def preparar(cfg, log):
    from humor import tempos
    if str(cfg.get("stickman_whisper", "auto")).lower() == "off":
        log("   Whisper desligado no config: tempos das palavras estimados pelo texto."); return False
    try:
        from faster_whisper import WhisperModel
    except Exception:
        log("   faster-whisper não instalado: tempos das palavras estimados pelo texto."); return False
    nome, modelo, erro = cfg.get("stickman_whisper_modelo", "small"), None, None
    for local in (True, False):                       # 1) só cache local (sem rede)  2) baixa, uma única tentativa
        try:
            try:
                modelo = WhisperModel(nome, device="cpu", compute_type="int8", local_files_only=local)
            except TypeError:                         # faster-whisper antigo, sem local_files_only
                modelo = WhisperModel(nome, device="cpu", compute_type="int8")
            break
        except Exception as e:  # noqa
            erro = e
            if local: log("   modelo Whisper ainda não está no cache; tentando baixar uma vez...")
    if modelo is None:
        log("   Whisper indisponível (provável limite do HuggingFace, HTTP 429): tempos estimados pelo texto nesta execução.")
        log("   Para sincronia exata: espere alguns minutos e rode  python -c \"from faster_whisper import WhisperModel; WhisperModel('small')\"  uma vez;")
        log("   ou crie uma conta grátis no HuggingFace e defina a variável HF_TOKEN. Depois retome o projeto.")
        return False

    def _whisper(wav, n_script):
        segs, _ = modelo.transcribe(str(wav), language="pt", word_timestamps=True)
        return [(w.start, w.end) for s in segs for w in s.words]
    tempos._whisper = _whisper
    log("   Whisper carregado (uma vez): tempos exatos de cada palavra.")
    return True
