"""
criar_animado.py - videos animados por estilo (whiteboard, telejornal): tema -> roteiro -> voz -> animacao -> mp4.

Uso:
    python criar_animado.py exemplo "Tema do video" --estilo whiteboard
    python criar_animado.py exemplo "Tema" --estilo telejornal --duracao 120 --formatos 16x9,9x16 --categoria economia

Opcoes:
    --estilo ESTILO    whiteboard (educativo) ou telejornal (economia, jornalistico)
    --categoria ID     categoria editorial (motores/categorias.json). Padrao: curiosidades
    --duracao N        duracao alvo da narracao em segundos
    --roteiro ARQ      usa um roteiro JSON pronto (ex.: escrito no My Hub; veja --so-prompt)
    --so-prompt        so gera o pedido para colar no My Hub e sai
    --revisar          para depois do roteiro, para voce ler/editar
    --simular          teste sem internet (roteiro e voz falsos)
    --formatos 16x9    gera so um formato (padrao: 16x9,9x16)
    --fps 24           quadros por segundo     --rapido  menos suavizacao (mais veloz)
"""
import argparse
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path
from editorial_rules import ensure_closing_question


RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
import criar_video as cv  # noqa: E402

try:
    from editorial_rules import get_category, ensure_closing_question  # noqa: E402
except Exception:  # noqa
    get_category, ensure_closing_question = (lambda _c: {}), None

# o motor de estilos (pasta 'estudio'); aceita a pasta duplicada que o ZIP cria (estudio/estudio)
for cand in (RAIZ / "estudio", RAIZ):
    if (cand / "estudio" / "nucleo.py").exists():
        sys.path.insert(0, str(cand))
        break
try:
    from estudio.roteiro import FORMATOS, quadro_unico, renderizar_roteiro  # noqa: E402
except Exception as e:  # noqa
    cv.erro(f"nao encontrei o motor de estilos (pasta 'estudio'): {e}")

INFO_ESTILOS = {
    "whiteboard": {
        "nome": "Whiteboard Explainer (quadro branco, educativo)",
        "primeira": "titulo",
        "tipos": """- "titulo": {"titulo": "ate 10 palavras", "subtitulo": "opcional, ate 8 palavras"}
- "passos": {"titulo": "ate 6 palavras", "passos": ["2 a 4 passos curtos, ate 9 palavras cada"]}
- "lista": {"titulo": "ate 6 palavras", "itens": ["2 a 4 itens curtos, ate 9 palavras cada"]}
- "destaque": {"frase": "uma ideia central, ate 14 palavras"}""",
        "extra": "A cena 1 e sempre do tipo \"titulo\" e traz a pergunta de abertura. A ultima cena e do tipo \"destaque\" com a ideia final. TODA cena deve incluir o campo 'ilustracao' com desenho original e específico para aquela parte da narração.",
    },
    "telejornal": {
        "nome": "Telejornal Animado (economia, documentario)",
        "primeira": "manchete",
        "tipos": """- "manchete": {"secao": "EDITORIA EM MAIUSCULAS, ex.: ECONOMIA", "assunto": "ate 5 palavras em maiusculas", "titulo": "ate 16 palavras", "subtitulo": "opcional, ate 14 palavras", "faixa": "opcional, manchete curta de ate 10 palavras"}
- "lista": {"secao": "...", "assunto": "...", "titulo": "PONTOS-CHAVE", "itens": ["3 a 4 itens, ate 12 palavras cada"]}
- "destaque": {"secao": "...", "assunto": "...", "titulo": "rotulo curto", "numero": "numero com unidade, ex.: 12,4%", "rotulo": "o que o numero mede", "nota": "fonte ou observacao"}""",
        "extra": ("A cena 1 e sempre do tipo \"manchete\" e traz a pergunta de abertura. "
                  "Use \"destaque\" SOMENTE com um numero que voce tenha certeza que e verdadeiro e verificavel; se nao tiver certeza, use \"manchete\" ou \"lista\". NUNCA invente estatisticas, valores ou datas."),
    },
}

TIPOS_PERMITIDOS = {"whiteboard": {"titulo", "passos", "lista", "destaque"},
                    "telejornal": {"manchete", "lista", "destaque"}}
CAMPOS_OBRIGATORIOS = {("whiteboard", "titulo"): ["titulo"], ("whiteboard", "passos"): ["titulo", "passos"],
                       ("whiteboard", "lista"): ["titulo", "itens"], ("whiteboard", "destaque"): ["frase"],
                       ("telejornal", "manchete"): ["titulo"], ("telejornal", "lista"): ["itens"],
                       ("telejornal", "destaque"): ["numero"]}


# --------------------------------------------------------------------- categoria
def perfil_categoria(categoria):
    try:
        return (get_category(categoria) or {}).get("editorial_profile", {}) or {}
    except Exception:  # noqa
        return {}


def bloco_categoria(categoria):
    p = perfil_categoria(categoria)
    if not p:
        return ""
    return "\n".join([
        "PERFIL EDITORIAL DA CATEGORIA:",
        f"OBJETIVO: {p.get('objective', '')}",
        f"TOM: {p.get('tone', '')}",
        "ESTRUTURA: " + "; ".join(p.get("structure", [])),
        f"REGRAS FACTUAIS: {p.get('fact_policy', '')}",
        f"EVITAR: {p.get('avoid', '')}",
    ])


# --------------------------------------------------------------------- roteiro
def montar_prompt(canal, tema, duracao, estilo, anteriores, categoria="curiosidades"):
    canal = cv.aplicar_modo_tema(canal, categoria) if hasattr(cv, "aplicar_modo_tema") else canal
    info = INFO_ESTILOS[estilo]
    n_cenas = max(4, round(duracao / 9))
    ant = "\n".join(f"- {t}" for t in anteriores) or "(nenhum ainda)"
    regras = "\n".join(f"- {r}" for r in canal.get("regras", []))

    fechamento = perfil_categoria(categoria).get(
        "closing_instruction",
        "Termine com UMA pergunta específica sobre o ponto mais marcante deste vídeo, "
        "que só faça sentido para este tema. Não use perguntas genéricas como "
        "'já conhecia esse fato', 'o que mais te surpreendeu' ou 'conta nos comentários'."
    )
    assinatura = cv.assinatura_canal(canal) if hasattr(cv, "assinatura_canal") else f"Siga {canal.get('nome', 'o canal')} para mais conteúdos como este."
    religion_script_guidance = ("DIRETRIZ EDITORIAL — MINUTO DE FÉ / DEVOCIONAL MOTIVACIONAL: não conte a história bíblica como assunto principal e não faça aula/sermão. O foco é comparar uma situação ou ensinamento bíblico com uma experiência real do espectador. Comece com identificação humana ligada ao título; conecte brevemente a passagem/personagem (contexto apenas necessário); faça a comparação explícita com o dia a dia; entregue reflexão/devocional natural, empática e fortalecedora, sem moralismo nem promessas simplistas; conclua com uma pergunta contextual e a assinatura fixa. A reflexão deve ocupar a maior parte do roteiro; a história bíblica é a base, não uma recapitulação. Adapte a profundidade à duração: vídeos mais longos podem aprofundar contexto e reflexão, mas nunca virar resumo bíblico. Escreva como conversa direta, com linguagem simples e calor humano, sem frases genéricas de autoajuda, promessas de vitória garantida ou prosperidade. Não invente fatos, falas ou interpretações. Evite perguntas retóricas, mini-ganchos interrogativos e perguntas-ponte nas cenas intermediárias; prefira transições afirmativas.") if categoria == "religiao" else ""
    religion_scene1_guidance = (
        "Para RELIGIÃO, a cena 1 deve abrir com identificação humana ligada ao título; não comece narrando a Bíblia. A partir da cena 2, conecte brevemente à passagem e mantenha a reflexão sobre a vida como foco."
        if categoria == "religiao" else
        "A cena 1 é um gancho curto de até 16 palavras; não conte a história e comece a explicação na cena 2."
    )
    return f"""
CANAL: {canal.get('nome', '')}
NICHO: {canal.get('nicho', '')}
PÚBLICO: {canal.get('publico', '')}
TOM: {canal.get('tom', '')}
IDIOMA DA NARRAÇÃO: {canal['idioma']}

TEMA: {tema}
ESTILO VISUAL: {info['nome']}

{bloco_categoria(categoria)}
{religion_script_guidance}

TAMANHO: cerca de {int(duracao * 2.5)} palavras de narração no total, em {n_cenas} cenas de 15 a 35 palavras cada.

TIPOS DE CENA DISPONÍVEIS (o programa posiciona tudo sozinho; escreva só o conteúdo):
{info['tipos']}
{info['extra']}

{("DIREÇÃO DE ARTE EXCLUSIVA DO WHITEBOARD — ILUSTRAÇÕES ORIGINAIS EM SVG/JSON:\n"
"REGRA OBRIGATÓRIA: TODA cena, inclusive a abertura (titulo) e o encerramento (destaque), deve conter uma ilustração própria no campo 'ilustracao'. Não deixe cenas sem desenho. Cada desenho deve representar visualmente a ideia específica narrada naquela cena, não apenas decorar.\n"
"Formato: {\"viewBox\":[0,0,100,100],\"areas\":{\"16x9\":[640,170,320,660],\"9x16\":[120,650,760,250]},\"descricao\":\"descrição visual curta\",\"paths\":[{\"d\":\"comandos de caminho SVG\",\"cor\":\"preto\",\"w\":2.2}]}. 'areas' usa coordenadas normalizadas de 0 a 1000 relativas ao quadro inteiro. Use exatamente zonas seguras: em 9:16, desenho na faixa inferior (x 120–880, y 650–900); em 16:9, desenho na coluna direita (x 640–960, y 170–830). O programa reserva a parte superior para texto em 9:16 e a coluna esquerda para texto em 16:9. Não coloque desenhos fora dessas zonas nem sobre legendas.\n"
"Cada cena precisa de uma composição diferente e semanticamente específica. Varie deliberadamente o enquadramento e a estrutura: detalhe ampliado/corte interno, objeto em perspectiva, comparação lado a lado, sequência de transformação, ambiente com elementos de contexto, personagem em ação, diagrama de causa e efeito, escala/tamanho ou antes/depois. Escolha apenas a composição que explica melhor aquela cena. NÃO repita o mesmo objeto central com círculos, setas e raios em cenas consecutivas. Evite transformar toda explicação em um ícone central com setas.\n"
"Crie de 3 a 10 paths por ilustração, cada um representando um traço contínuo ou detalhe coerente. Cada path deve usar comandos SVG válidos M/L/C/Q/Z (maiúsculas ou minúsculas); prefira curvas suaves e pequenas assimetrias para parecer rabisco manual. Use somente preto, azul, laranja, verde e vermelho; largura 'w' entre 1 e 4 unidades do viewBox. Evite preenchimentos, gradientes, filtros, texto SVG, imagens incorporadas e efeitos digitais. O renderizador revela os paths como se uma mão estivesse desenhando com caneta.\n"
"Antes de finalizar o JSON, confira cena por cena: (1) existe 'ilustracao'; (2) a descrição e os paths correspondem ao trecho narrado; (3) a composição é diferente das cenas próximas; (4) a área respeita as zonas de cada formato; (5) todos os paths são válidos e cabem no viewBox. Não reutilize o mesmo desenho genérico.\n"
"Exemplo de ideia (não copie literalmente): para explicar o pôr do sol, desenhe o horizonte, o sol parcialmente oculto e uma faixa de atmosfera com raios atravessando-a; para outra cena do mesmo vídeo, escolha outro enquadramento e outro elemento visual, não repita o sol centralizado." if estilo == "whiteboard" else "")}

REGRAS DA NARRAÇÃO:
- {religion_scene1_guidance} Proibido: "Neste vídeo", "Você sabia", "Hoje vamos falar" e introduções genéricas.
- Frases curtas e linguagem falada. Uma ideia nova por cena. Para RELIGIÃO, narração contínua, com transições afirmativas: proibido terminar cenas intermediárias com perguntas, criar perguntas-ponte, mini-ganchos interrogativos ou sequências de pergunta-e-resposta. Reserve pergunta para o gancho inicial se fizer sentido e UMA pergunta curta contextualizada no final. Nos demais casos, mini-gancho a cada 2 ou 3 cenas pode ser usado com moderação.
- Use apenas fatos verdadeiros e verificáveis. Se não tiver certeza de um dado, não o inclua. Explique com suas palavras, sem copiar textos de terceiros.
- A última cena fecha com uma conclusão marcante, seguida por EXATAMENTE uma pergunta curta e contextualizada sobre o tema.
- Depois da pergunta, inclua a assinatura fixa do canal, literalmente: "{assinatura}". A narração da última cena deve terminar com ela; não omita nem reformule.
- No campo "pergunta_final", coloque somente a pergunta contextual, sem a assinatura.
- Evite CTAs genéricos e pedidos múltiplos de engajamento.
- O texto da tela resume a narração (não é cópia dela). Sem emojis.
- Varie em relação aos vídeos anteriores do canal:
{ant}
{regras}

Responda SOMENTE com JSON válido, sem comentários e sem blocos de código, neste formato:
{{
  "titulo": "até 65 caracteres, desperta curiosidade e o vídeo cumpre o que promete",
  "titulos_alternativos": ["2 outros títulos para teste A/B"],
  "descricao": "descrição para o YouTube, 2 a 4 frases",
  "tags": ["8 a 12 palavras-chave"],
  "pergunta_final": "pergunta contextual para estimular comentários, coerente com categoria e tom",
  "cenas": [
    {{"tipo": "um dos tipos acima", "narracao": "texto exato que será falado", ...campos do tipo...}}
  ]
}}
"""


def gerar_roteiro_gemini(canal, tema, duracao, estilo, anteriores, cfg, categoria="curiosidades"):
    prompt = montar_prompt(canal, tema, duracao, estilo, anteriores, categoria)
    provedor = cv._provedor_texto_etapa(cfg, "roteiro")
    if provedor == "myhub":
        cv.info("   pedindo o roteiro via MyHub Bridge...")
        try:
            from myhub_llm import criar_llm_myhub
            llm = criar_llm_myhub(cfg, RAIZ, cv.info, purpose="roteiro", expected_outputs=["json"],
                                chat_scope=f"whiteboard_{estilo}_{categoria}")
            texto = llm(prompt, True)
            return cv._parse_json(texto)
        except Exception as e:  # noqa
            cv.erro(f"falha ao gerar roteiro via MyHub Bridge: {str(e)[:600]}")

    if not cfg.get("gemini_api_key"):
        cv.erro("falta a chave do Gemini no config.json ou no .env.")
    from google import genai
    from google.genai import types
    cliente = genai.Client(api_key=cfg["gemini_api_key"], http_options=types.HttpOptions(timeout=120000))
    gen_cfg = types.GenerateContentConfig(response_mime_type="application/json", temperature=0.9)
    cv.info("   pedindo o roteiro ao Gemini (provedor configurado)...")
    try:
        if hasattr(cv, "gerar_conteudo_texto_com_fallback"):
            resp = cv.gerar_conteudo_texto_com_fallback(cliente, cfg, prompt, gen_cfg, operacao="roteiro animado")
        else:
            resp = cv.com_retry(lambda: cliente.models.generate_content(
                model=cfg["modelo_texto"], contents=prompt, config=gen_cfg))
    except Exception as e:  # noqa
        msg = str(e)
        print(f"\nFalha ao solicitar roteiro ao Gemini:\n{msg[:600]}\n")
        if "404" in msg or "NOT_FOUND" in msg or "no longer available" in msg:
            cv.erro(f"o modelo '{cfg.get('modelo_texto')}' nao esta disponivel para a sua chave. Ajuste 'modelo_texto' no config.json.")
        if "API key" in msg or "API_KEY" in msg or "401" in msg or "403" in msg or "PERMISSION" in msg:
            cv.erro("problema com a chave do Gemini. Confira o config.json/.env.")
        cv.erro("nao foi possivel gerar o roteiro (veja a mensagem acima).")
    texto = re.sub(r"^```(?:json)?|```$", "", (resp.text or "").strip(), flags=re.M).strip()
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        cv.erro("a IA nao devolveu um JSON valido. Rode o mesmo comando de novo.")


from editorial_rules import ensure_closing_question


def garantir_pergunta_final(r, categoria, tema=""):
    """Usa a regra central: não duplica e preserva a pergunta da IA."""
    return ensure_closing_question(r, categoria, tema or r.get("tema", ""), r.get("tom", ""))


def _validar_ilustracao_whiteboard(il, indice_cena):
    """Valida o SVG declarativo do Whiteboard sem aceitar recursos ou código executável."""
    def falha(msg):
        cv.erro(f"cena {indice_cena}: ilustracao invalida ({msg}).")
    if not isinstance(il, dict):
        falha("esperado objeto JSON")
    vb = il.get("viewBox", [0, 0, 100, 100])
    area = il.get("area")
    areas = il.get("areas")
    paths = il.get("paths")
    if not isinstance(vb, list) or len(vb) != 4 or not all(isinstance(x, (int, float)) for x in vb):
        falha("viewBox deve conter quatro numeros")
    if vb[2] <= 0 or vb[3] <= 0 or vb[2] > 10000 or vb[3] > 10000:
        falha("dimensoes viewBox fora do limite")
    caixas = []
    if isinstance(areas, dict):
        caixas.extend(areas.get(fmt) for fmt in ("16x9", "9x16") if areas.get(fmt) is not None)
    elif area is not None:
        caixas.append(area)
    if not caixas:
        falha("informe area ou areas para 16x9/9x16")
    for caixa in caixas:
        if not isinstance(caixa, list) or len(caixa) != 4 or not all(isinstance(x, (int, float)) for x in caixa):
            falha("cada area deve conter x, y, largura e altura")
        if caixa[2] <= 0 or caixa[3] <= 0 or any(x < 0 or x > 1000 for x in caixa) or caixa[0] + caixa[2] > 1000 or caixa[1] + caixa[3] > 1000:
            falha("area deve ficar dentro do quadro normalizado 0..1000")
    if not isinstance(paths, list) or not 1 <= len(paths) <= 18:
        falha("informe de 1 a 18 paths")
    cores = {"preto", "azul", "laranja", "verde", "vermelho"}
    for j, path in enumerate(paths, 1):
        if not isinstance(path, dict) or not isinstance(path.get("d"), str):
            falha(f"path {j} sem atributo d")
        d = path["d"].strip()
        if not d or len(d) > 12000 or any(c in d for c in '<>&'):
            falha(f"path {j} contem dados invalidos ou excede o limite")
        if path.get("cor", "preto") not in cores:
            falha(f"cor do path {j} nao permitida")
        largura = path.get("w", 2.2)
        if not isinstance(largura, (int, float)) or not 1 <= largura <= 4:
            falha(f"largura do path {j} deve ficar entre 1 e 4")
        # Apenas comandos de geometria SVG; bloqueia atributos, CSS, URLs e qualquer marcação.
        if re.search(r"[^MmLlHhVvCcSsQqTtAaZz0-9eE+.,\-\s]", d):
            falha(f"path {j} contem caracteres nao permitidos")
        try:
            from estudio.cenas2d.recursos import svgpath
            subpaths = svgpath.parse(d)
        except Exception as exc:
            falha(f"path {j} nao e um caminho SVG valido: {str(exc)[:100]}")
        for pontos, _fechado in subpaths:
            for px, py in pontos:
                if px < vb[0] - vb[2] * 0.15 or px > vb[0] + vb[2] * 1.15 or py < vb[1] - vb[3] * 0.15 or py > vb[1] + vb[3] * 1.15:
                    falha(f"path {j} ultrapassa os limites do viewBox")
    return il


def validar(r, estilo, categoria="curiosidades"):
    if not isinstance(r, dict) or not r.get("cenas"):
        cv.erro("roteiro sem a lista 'cenas'.")
    permitidos = TIPOS_PERMITIDOS[estilo]
    for i, c in enumerate(r["cenas"], 1):
        if not isinstance(c, dict):
            cv.erro(f"cena {i} invalida.")
        if c.get("tipo") not in permitidos:
            cv.erro(f"cena {i}: tipo '{c.get('tipo')}' nao existe no estilo {estilo}. Tipos: {sorted(permitidos)}")
        if not str(c.get("narracao", "")).strip():
            cv.erro(f"cena {i} sem 'narracao'.")
        for campo in CAMPOS_OBRIGATORIOS[(estilo, c["tipo"])]:
            if not c.get(campo):
                cv.erro(f"cena {i} ({c['tipo']}) sem o campo '{campo}'.")
        if estilo == "whiteboard" and c.get("ilustracao") is not None:
            c["ilustracao"] = _validar_ilustracao_whiteboard(c["ilustracao"], i)
    r.setdefault("titulo", "video")
    r.setdefault("descricao", "")
    r.setdefault("tags", [])
    r.setdefault("titulos_alternativos", [])
    r.setdefault("pergunta_final", "")
    r["estilo"] = estilo
    r.setdefault("categoria", categoria)
    return garantir_pergunta_final(r, r["categoria"])


def roteiro_falso(estilo, tema):
    if estilo == "whiteboard":
        cenas = [
            {"tipo": "titulo", "titulo": f"Teste: {tema}?", "subtitulo": "um exemplo rápido", "narracao": "Como funciona isso, afinal?"},
            {"tipo": "passos", "titulo": "Em três passos", "passos": ["Primeiro passo da explicação", "Segundo passo, um pouco maior", "Terceiro e último passo"],
             "narracao": "Primeiro vem o início, depois o meio, e por fim o resultado final de tudo."},
            {"tipo": "destaque", "frase": "No fim, é mais simples do que parece", "narracao": "No fim, a resposta é mais simples do que parece."},
        ]
    else:
        cenas = [
            {"tipo": "manchete", "secao": "ECONOMIA", "assunto": "EXEMPLO DE TESTE", "titulo": f"Teste: {tema}?", "subtitulo": "um exemplo rápido", "faixa": "Manchete de exemplo", "narracao": "Por que isso acontece, afinal?"},
            {"tipo": "lista", "secao": "ECONOMIA", "assunto": "TRÊS MOTIVOS", "titulo": "PONTOS-CHAVE", "itens": ["Primeiro motivo do exemplo", "Segundo motivo do exemplo", "Terceiro motivo do exemplo"],
             "narracao": "São três motivos principais, e cada um pesa de um jeito diferente."},
            {"tipo": "destaque", "secao": "ECONOMIA", "assunto": "DADO FICTÍCIO", "titulo": "EXEMPLO", "numero": "12,4%", "rotulo": "VALOR DE TESTE", "nota": "Dado fictício para teste", "narracao": "E o número final mostra o tamanho desse efeito."},
        ]
    return {"titulo": f"Teste: {tema}", "titulos_alternativos": [], "descricao": "Descrição de teste.", "tags": ["teste"],
            "pergunta_final": "E você, já tinha percebido isso?", "cenas": cenas}


# ---------------------------------------------------------------------- legenda
def legendas_da_cena(narracao, dur, pausa, palavras=4):
    trechos = cv.dividir_em_trechos(narracao, palavras)
    util = max(0.8, dur - pausa - 0.1)
    total = sum(len(x) for x in trechos) or 1
    t, saida = 0.05, []
    for x in trechos:
        d = util * len(x) / total
        saida.append({"ini": round(t, 3), "fim": round(t + d, 3), "texto": x})
        t += d
    return saida


def misturar_audio(narracao, musica, volume, total, saida):
    fim = f"{max(0, total - 0.6):.2f}"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(narracao)]
    if musica:
        cmd += ["-stream_loop", "-1", "-i", str(musica)]
        filtro = (f"[0:a]afade=t=in:st=0:d=0.4,afade=t=out:st={fim}:d=0.6[n];"
                  f"[1:a]volume={volume},afade=t=in:st=0:d=1.5,afade=t=out:st={fim}:d=0.6[m];"
                  f"[n][m]amix=inputs=2:duration=first:dropout_transition=0,volume=2,alimiter=limit=0.95[a]")
    else:
        filtro = f"[0:a]afade=t=in:st=0:d=0.4,afade=t=out:st={fim}:d=0.6[a]"
    cmd += ["-filter_complex", filtro, "-map", "[a]", "-t", f"{total:.2f}", "-c:a", "aac", "-b:a", "192k", str(saida)]
    cv.rodar(cmd)


# ------------------------------------------------------------------------- main
def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa
        pass
    ap = argparse.ArgumentParser(description="Cria um video animado a partir de um tema.")
    ap.add_argument("canal")
    ap.add_argument("tema", nargs="?", default="")
    ap.add_argument("--estilo", default="whiteboard", choices=sorted(INFO_ESTILOS))
    ap.add_argument("--categoria", default="curiosidades")
    ap.add_argument("--duracao", type=int)
    ap.add_argument("--roteiro")
    ap.add_argument("--so-prompt", action="store_true")
    ap.add_argument("--revisar", action="store_true")
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--formatos", default="16x9,9x16")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--rapido", action="store_true")
    a = ap.parse_args()

    for prog in ("ffmpeg", "ffprobe"):
        if shutil.which(prog) is None:
            cv.erro(f"'{prog}' nao foi encontrado. Instale o FFmpeg e abra um novo terminal.")
    cfg = cv.carregar_config()
    canal = cv.carregar_canal(a.canal)
    cv.PAUSA_CENA = float(canal["pausa_entre_cenas"])
    cv.PAUSA_GANCHO = float(canal["pausa_gancho"])
    duracao = a.duracao or int(canal["duracao_alvo_segundos"])
    formatos = [f.strip() for f in a.formatos.split(",") if f.strip() in FORMATOS]
    if not formatos:
        cv.erro("--formatos deve ser 16x9, 9x16 ou os dois separados por virgula.")

    if a.roteiro:
        base_nome = cv.ler_json(a.roteiro).get("titulo", a.tema or "video")
    else:
        if not a.tema:
            cv.erro('informe o tema entre aspas.')
        base_nome = a.tema
    sufixo = f"_{formatos[0]}" if len(formatos) == 1 else ""
    pasta = RAIZ / "projetos" / a.canal / f"{date.today().isoformat()}_{cv.slug(base_nome)}{sufixo}"
    pasta.mkdir(parents=True, exist_ok=True)

    if a.so_prompt:
        prompt = montar_prompt(canal, a.tema or base_nome, duracao, a.estilo,
                               cv.titulos_anteriores(a.canal, pasta), a.categoria)
        (pasta / "prompt_roteiro.txt").write_text(prompt, encoding="utf-8")
        print(prompt)
        cv.info(f"\n(Salvo em {pasta / 'prompt_roteiro.txt'}.)\nCole no Claude do My Hub, salve a resposta como roteiro.json e rode:\n"
                f"  python criar_animado.py {a.canal} --estilo {a.estilo} --categoria {a.categoria} --roteiro roteiro.json")
        return

    cv.info(f"\nProjeto: {pasta}")
    # 1. roteiro
    cv.info("\n[1/5] Roteiro")
    arq = pasta / "roteiro.json"
    if a.roteiro and not arq.exists():
        shutil.copy(a.roteiro, arq)
    if not arq.exists():
        if a.simular:
            r = roteiro_falso(a.estilo, a.tema)
        else:
            r = gerar_roteiro_gemini(canal, a.tema, duracao, a.estilo,
                                     cv.titulos_anteriores(a.canal, pasta), cfg, a.categoria)
        r = validar(r, a.estilo, a.categoria)
        r = cv.garantir_assinatura_final(r, canal)
        cv.salvar_json(arq, r)
    else:
        cv.info("   roteiro.json ja existe, usando.")
    roteiro = validar(cv.ler_json(arq), a.estilo, a.categoria)
    roteiro = cv.garantir_assinatura_final(roteiro, canal)
    cv.salvar_json(arq, roteiro)
    cv.info(f"   titulo: {roteiro['titulo']} ({len(roteiro['cenas'])} cenas)")
    if a.revisar:
        cv.info(f"\nRevise e edite {arq}. Depois rode o mesmo comando (sem --revisar) para continuar.")
        return

    # 2. voz
    cv.info("\n[2/5] Voz")
    narracao, duracoes = cv.gerar_voz(roteiro, pasta, canal, a.simular)
    total = sum(duracoes)

    # 3. cenas (duracao pela voz + legenda)
    cv.info("\n[3/5] Cenas")
    cenas = []
    for i, (c, d) in enumerate(zip(roteiro["cenas"], duracoes)):
        cc = {k: v for k, v in c.items() if v is not None}
        cc["duracao"] = round(d, 3)
        cc["legenda"] = legendas_da_cena(c["narracao"], d, cv.PAUSA_GANCHO if i == 0 else cv.PAUSA_CENA,
                                         int(canal["legenda_palavras"]))
        cenas.append(cc)
    identidade = canal.get("identidade") if isinstance(canal.get("identidade"), dict) else {}
    nome_canal = (identidade.get("nome_exibicao") or canal.get("nome") or "SEU CANAL").upper()[:16]
    render_roteiro = {"estilo": a.estilo, "canal": nome_canal, "cenas": cenas}

    # miniatura: um quadro da primeira cena
    miniatura = pasta / "miniatura.jpg"
    if not miniatura.exists():
        q = quadro_unico(render_roteiro, 0, min(2.4, cenas[0]["duracao"] * 0.8), "16x9", S=1).resize((1280, 720))
        q.convert("RGB").save(miniatura, quality=92)

    # 4. animacao e montagem
    cv.info("\n[4/5] Animacao e montagem")
    musica = cv.escolher_musica(canal, pasta)
    audio_final = pasta / "audio_final.m4a"
    if not audio_final.exists():
        misturar_audio(narracao, musica, float(canal["volume_musica"]), total, audio_final)
    saida = pasta / "saida"
    saida.mkdir(exist_ok=True)
    titulo_arq = cv.slug(roteiro["titulo"])
    for fmt in formatos:
        destino = saida / f"{titulo_arq}_{fmt}.mp4"
        if destino.exists():
            cv.info(f"   [{fmt}] ja existe, pulando.")
            continue
        parcial = saida / f"{titulo_arq}_{fmt}.parcial.mp4"
        if parcial.exists():
            parcial.unlink()
        ultimo = [-1]

        def cb(i, n, fmt=fmt, ultimo=ultimo):
            marco = int(i * 20 / max(1, n))
            if marco != ultimo[0]:
                ultimo[0] = marco
                cv.info(f"   [{fmt}] plano {marco + 1}/20")

        renderizar_roteiro(render_roteiro, str(parcial), fmt, a.fps, None, 1 if a.rapido else 2, str(audio_final), cb)
        parcial.replace(destino)
        cv.info(f"   pronto: {destino}")

    cv.info("\n[5/5] Publicacao")
    cv.salvar_publicacao(roteiro, pasta)
    cv.info(f"\nPRONTO. Veja a pasta: {pasta}\\saida\n(Revise o video e o arquivo publicacao.txt antes de publicar.)")


if __name__ == "__main__":
    main()
