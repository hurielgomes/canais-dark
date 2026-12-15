# Motor explainer_code v0.2 — pack `corkboard` + MODO AGENTE (MyHub escreve a cena)

## Instalar
1. Requisitos: Node.js 18+, FFmpeg, Chrome ou Edge, e no Python da Fábrica: `pip install numpy scipy pillow`.
2. Extraia o zip. Há duas formas, as duas funcionam:
   - **A (recomendada):** abra o terminal **na pasta da Fábrica** (onde está `criar_video.py`) e rode
     `python C:\caminho\explainer_code_pacote\instalar_explainer_code.py`
   - **B:** copie o conteúdo de `explainer_code_pacote\` para dentro da Fábrica (substituindo se perguntar) e rode, na raiz da Fábrica,
     `python instalar_explainer_code.py`
   O instalador registra o motor em `motores/catalogo.json` (com backup) e roda `npm install`. Pode rodar de novo sem problema.
3. Teste sem gastar nada: `python criar_explainer.py arquivo-secreto "Teste" --simular --formatos 16x9 --so-direcao`
4. Se o Chrome não for achado: `"explainer_chrome_path": "C:/.../chrome.exe"` no `config.json`.

## Dois jeitos de dirigir um vídeo
**A) Pack JSON (corkboard)** — `--estilo corkboard` (padrão). Roteiro → voz → `scene.json` (MyHub ou regras locais) → render.
Previsível; as provas do mural vêm de um JSON validado.

**B) Modo agente** — `--diretor agente --estilo <pasta em explainer_code/estilos/>`.
O MyHub escreve o HTML inteiro da cena. Para cada vídeo a Fábrica monta UM pedido com: skill do estilo + contrato do HTML +
cola da API + STYLE.md original + demo de referência + roteiro com o intervalo de tempo de cada cena (a voz é gravada antes).
Depois: extrai o HTML (pede continuação se vier cortado) → checagem estática → **QA no Chromium** (erro de JS com a linha do código,
cena não determinística, rede externa, duração errada, texto fora do quadro/sobreposto, imagem parada, sfx inválido) →
se reprovar, devolve o relatório ao MyHub e pede a correção (`--rodadas`, padrão 3). Tudo fica em `projetos/<canal>/<pasta>/agente/`
(pedido, respostas, HTML de cada rodada, relatórios de QA).

### Como VALIDAR um estilo (recomendado antes de produzir em lote)
Sem depender do Bridge, usando o chat do MyHub à mão:
1. `python criar_explainer.py arquivo-secreto "Seu tema" --estilo mindset-minimal-ink --diretor agente --so-pedido`
   → cria `agente/pedido_1.md` (cole no MyHub).
2. Salve o bloco ```html da resposta como `cena.html` e rode o mesmo comando com
   `--html-pronto cena.html --projeto projetos/<canal>/<pasta>`. Se o QA reprovar, ele grava `agente/reparo.md`: cole no MyHub, salve o novo HTML, repita.
3. Anote quantas rodadas foram necessárias e se o visual segurou. Com o Bridge: `--diretor agente` faz esse laço sozinho.

## Estilos incluídos (`explainer_code/estilos/`)
| Estilo | Situação |
|---|---|
| `mindset-minimal-ink` | **curado**: skill escrito à mão; o demo foi adaptado (o lettering do original só desenhava as letras do próprio demo e quebrava com texto novo; agora aceita acentos) |
| `infographics-flat-motion`, `rise-fall-map-essay`, `desktop-stickman-studio`, `magnates-corkboard` | skill **gerado automaticamente** (genérico). Funciona como ponto de partida; precisa de curadoria depois dos primeiros testes |

**Escala:** `python explainer_code/tools/importar_estilos.py <repo explainer-video> --lista` mostra todos os 132 estilos (tamanho, 3D, glifos fixos).
`--todos` importa os elegíveis e **pula** os pesados (>80 KB ou com assets embutidos) e os de tabela de glifos fixa. Skills curados e demos
adaptados nunca são sobrescritos. Cada estilo importado tem `estilo.json` com `"validado": false` até você testar.
No levantamento: 121 de 132 demos têm até 60 KB; 8 têm tabela de glifos fixa (o mesmo defeito do `mindset-minimal-ink`).

## O que foi testado e o que não foi
- **Testado aqui:** montagem do pedido (~40 KB, ~10 mil tokens no mindset-minimal-ink); QA contra 6 defeitos injetados (erro de JS, Math.random,
  sfx inválido, rede externa, texto fora do quadro, cena parada) — todos detectados, e a referência boa aprovada; laço de correção ponta a ponta
  (1ª rodada reprovada, 2ª aprovada); render 16:9 e 9:16 com narração externa e a marca do canal; 22 testes unitários.
- **NÃO testado:** o MyHub de verdade. O "agente simulado" devolve o próprio demo com os tempos ajustados, então a simulação prova o
  encanamento e o QA, **não a qualidade do que o MyHub vai escrever**. Essa é a principal incógnita e o motivo do fluxo de validação acima.
- O QA não enxerga beleza: garante que roda, é determinístico, cabe na tela e se move. Se o desenho ficou feio ou confuso, só o seu olho vê.
- Desempenho: cenas 2D renderizaram ~0,1 s/quadro; o mural 3D ~7 s/quadro **sem GPU** (medido aqui). Meça no seu PC.

## Mudanças no código do repositório original (vendorizado em explainer_code/core)
- `build-film.mjs`: opção `--voice-wav` (usa a sua narração em vez do edge-tts).
- `build-film.mjs`, `render-video.mjs`, `readcheck.mjs`: `python3` fixo → `EXPLAINER_PYTHON` (a Fábrica passa o Python dela; no Windows cai em `python`).
- `build-film.mjs`, `render-video.mjs`, `readcheck.mjs`, `server.mjs`: a detecção de "rodado pela linha de comando" nunca era verdadeira no Windows (saía em silêncio sem gerar vídeo); agora usa `render/entry.mjs`.

## Outros limites
Fotos do pack corkboard são procedurais (não ligadas ao seu motor de imagens); sem legenda palavra a palavra; o look do lettering depende das
fontes do sistema (no Windows usa "Segoe Print"/"Comic Sans MS").
