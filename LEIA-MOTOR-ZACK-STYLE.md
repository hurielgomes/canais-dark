# Motor Zack Style 3D Explicativo

Vídeos "o que acontece se..." e "como funciona" no estilo **Zack D Films**: narrador calmo, cenas 3D de desenho animado quase sempre
**em corte** (o chão fatiado como um bolo, casa aberta, bunker por dentro), vizinho que ri, "Mas...", "Veja,", "Por isso..." e uma virada
no final. Chicote de câmera a cada corte, legendas brancas por palavra, trilha leve e efeitos (baque, tremor, água, chicote).

## Por que é assim (e não como o material original)
O material original do Zack (`explainer3d-reel`) gera as imagens e os clipes com IA paga (gpt-image-2 + Seedance, ~US$ 2,60 por minuto) e a
voz no ElevenLabs. Aqui o visual é **3D procedural em Three.js**, renderizado no Chromium, sem custo por vídeo. O que veio do material e foi
mantido: a **estrutura de história** (as 8 batidas), as regras de legenda, o chicote de câmera, o *punch-in* em planos longos, a trilha e a
regra de que todo "Por isso..." precisa ser um fato verdadeiro.

Mesmo princípio do Fern 3D: o **MyHub escreve só JSON** (história + direção 3D com elementos de um catálogo fechado). Não existe HTML gerado
por IA, então **não existe QA que recusa**. Campo torto no JSON é consertado localmente (`spec.py`), sem nova viagem ao MyHub.

## Como usar
1. Na interface, escolha o motor **Zack Style 3D Explicativo** e digite o tema (qualquer um: "E se você colocar uma piscina no telhado?",
   "Por que navios ficam apoiados em blocos na doca seca?", "Como funciona uma represa?").
2. Fluxo: MyHub (roteiro + direção) > voz local > auditoria visual (folha de contato) > render Three.js > MP4 9x16 (ou 16x9).
3. Antes de publicar, abra `projetos/<canal>/<pasta>/auditoria_9x16.jpg` (um quadro por cena) e confira `fatos_a_conferir` em `publicacao.txt`.

Linha de comando:
```
python criar_zack.py CANAL "tema" --duracao 60
python criar_zack.py CANAL "tema" --revisar          # para depois do roteiro; edite roteiro_zack.json e retome com --projeto
python criar_zack.py CANAL "tema" --simular --rascunho   # teste sem MyHub e sem voz real
python criar_zack.py CANAL "tema" --auditar          # so a folha de contato
```

## Catálogo de elementos (42)
pessoa, casa, predio, carro, caminhao, container, piscina, agua, buraco, monte_terra, bloco, laje, tubo, tanque, guindaste, escavadeira, arvore, rocha,
cerca, poste, escotilha, escada, bola, barco, navio, aviao, seta, nuvem, sol, raio, caixa, lampada, balao, gelo, coluna, chuva, movel e, para
temas de subsolo/água: **poco** (revestimento vertical com tela, selo e coluna d'água), **camada** (areia, argila, rocha, cascalho, aquífero),
**sonda** (perfuratriz), **bomba** e **fonte** (água jorrando). Exemplo completo: `exemplo/roteiro_poco_artesiano.json`.

## Quando o resultado sai estranho
O MyHub só pode usar peças do catálogo. Se o tema pedir algo que não existe, ele improvisa com a peça errada (foi o que aconteceu no
primeiro "poço artesiano": usou `tubo`, que é um cano deitado). O motor conserta o que consegue (cano em pé vira `poco`, `agua` com
"sobe" vira "enche", camada liga o corte) e **lista no log "ajuste automatico: ..."**; o prompt também lista os erros comuns.
Para um tema novo: rode `--auditar`, veja `auditoria_9x16.jpg`, e se faltar uma peça, crie o construtor (ver abaixo).

## Ajustes opcionais (config.json ou canal.json)
| chave | efeito |
|---|---|
| `zack_cta` | texto de uma pílula branca no topo nos últimos segundos (ex.: `"Meu app: link na bio"`). Vazio = sem CTA |
| `zack_cta_segundos` | quanto tempo a pílula fica (padrão 3.5) |
| `zack_bed_db` | volume da trilha em relação à voz (padrão -24) |
| `zack_anexar_skill` | `true` anexa `motores/zack_style/SKILL_MYHUB.md` ao MyHub (o catálogo já vai no prompt) |
| `zack_whisper` | `off` desliga o Whisper (tempos de palavra estimados) |

## Ideias prontas
`motores/zack_style/ideias_zack.md` tem 24 ideias no formato (gancho + problema visível + comparação + "Por isso..." verdadeiro).

## Onde mexer para melhorar o visual
Tudo que aparece na tela está em `motores/zack_style/runtime/zack.js`: um construtor por elemento (`B.casa`, `B.pessoa`, `B.container`...).
Para um objeto novo: crie o construtor, acrescente o nome em `TIPOS` (`spec.py`) e no catálogo do `prompt.py`. Rode
`python criar_zack.py exemplo x --simular --auditar` e veja `auditoria_9x16.jpg`.
Testes: `python -m unittest tests.test_zack_style -v`.
