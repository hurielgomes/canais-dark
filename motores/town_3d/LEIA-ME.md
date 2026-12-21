# Town 3D · Cidade Roblox

Motor novo da Fábrica de Vídeos, baseado no formato **"In This Town"** de @zeshflow (livre e open source).
Uma cidadezinha de blocos, um personagem que anda e **uma regra** ("Nesta cidade, ninguém pode…") que entorta tudo.
Você escolhe o motor, digita **qualquer tema** e o fluxo roda: **MyHub → Canais Dark → MP4**.

## Como usar
1. Rode `python instalar_town_3d.py` na raiz da Fábrica (onde está `criar_video.py`). Reinicie e dê Ctrl+F5.
2. Na interface, escolha o motor **🏘️ Town 3D · Cidade Roblox**, o canal e o tema.
   - Tema livre: "inflação", "o que aconteceria se ninguém pudesse mentir"... o MyHub transforma em regra de cidade.
   - Tema já como regra: "Nesta cidade, ninguém pode assobiar" → usada como está.
3. Saída: `projetos/<canal>/<data>_<tema>_town/saida/*.mp4` + `auditoria_*.jpg` (um quadro por cena e por objeto).

Linha de comando: `python criar_town.py CANAL "tema" [--duracao 55] [--entrega-format 9x16|16x9] [--revisar] [--auditar] [--simular] [--rascunho]`
`--revisar` para depois do roteiro (edite `roteiro_town.json`); `--projeto pasta` retoma; `--roteiro arquivo.json` usa um JSON pronto.

## Por que não gera HTML (e por que não sofre recusa do QA)
O material do Zeshan é um roteiro de instruções para uma IA **escrever** o renderizador a cada vídeo. Aqui o renderizador já está pronto
(`runtime/town.js`, Three.js r128 fixo, função pura `renderAtTime(t)`) e o MyHub entrega **só JSON**, como no Stickman e no Fern 3D.
`spec.py` valida e conserta o JSON localmente (tipo fora do catálogo, objeto faltando, reação inválida…), sem nova viagem ao MyHub.

## Fluxo
```
tema ─► MyHub (SKILL_MYHUB.md anexada + prompt) ─► roteiro_town.json ─► spec.py (valida/conserta)
     ─► voz (Kokoro/VoiceBox do canal) + tempo por palavra ─► compilar.py (gatilho → palavra → segundo)
     ─► runtime Three.js no Chromium (Playwright) ─► auditoria (folha de contato) ─► efeitos por código ─► FFmpeg ─► MP4
```

## Gramática (o que o MyHub escreve)
`premissa` → `missao` → 4 a 7 `degrau` (nível 1 pessoa se vira → 2 negócio → 3 prefeitura legisla → 4 cidade se reconstrói) → `chegada` → `punchline`.
Cada degrau cria objetos permanentes na cidade (placa, loja, barreira, fila, arco, estátua, cones, outdoor, fonte, multidão, semáforo) que pipocam
na palavra do `gatilho`. A cidade fica sendo o placar. Detalhes e catálogo fechado: `SKILL_MYHUB.md`.

## Configurações opcionais (config.json da Fábrica ou do canal)
| chave | padrão | efeito |
|---|---|---|
| `town_anexar_skill` | `true` | anexa `SKILL_MYHUB.md` no chat do MyHub (se o anexo falhar, repete sem ele) |
| `town_legendas` | `true` | legendas palavra a palavra (a palavra proibida sai na cor da regra) |
| `town_whisper` | `auto` | tempo por palavra via faster-whisper; `off` estima pelo texto |

Fonte arredondada (opcional): coloque `Fredoka.ttf` (ou `Nunito.ttf`, `Baloo2.ttf`) em `motores/town_3d/runtime/fonts/`. Sem o arquivo, usa a fonte do sistema.

## Limites conhecidos
- Formato Short de 35 a 90 s (uma regra, uma escada, uma virada). Fora disso a duração é ajustada.
- Render WebGL: com GPU é rápido; sem GPU (software) um Short de 55 s leva dezenas de minutos. Use `--rascunho` para testar.
- A câmera tem um "olhar" que vai até o objeto recém-aparecido; em esquinas apertadas ela às vezes enquadra a parede de um prédio.
  A folha de auditoria mostra isso antes do render; ajuste com `"lado":"esq|dir"` no objeto ou `"camera":"seguir"` no degrau e rode com `--projeto`.
- A cidade é fictícia e o vídeo diz "uma cidade inventada". Lei real só com fonte (campo `fatos_a_conferir` vai para `publicacao.txt`).
