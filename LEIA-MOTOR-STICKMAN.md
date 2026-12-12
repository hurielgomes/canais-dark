# Motor Stickman Ricks v2

Estilo do **Ricks Clips Style Kit**, sem mexer em nada do kit (pasta `motores/stickman_ricks/original/` é o kit sem alterações).
Nenhum token de Claude/ChatGPT: roteiro e direção vêm do **MyHub**, voz do **VoiceBox/Kokoro**, render **local no Blender**.

## Por que o vídeo anterior saiu genérico
O motor antigo reduzia o roteiro a 8 cenários fixos, ~12 ações por palavra-chave e 5 câmeras prontas, com 1 ou 2 atores iguais em todo vídeo. Em vez de "o que a narração diz", saía "o cenário mais parecido".
O kit foi feito para o Claude escrever, a cada vídeo, o elenco, os cenários e a linha do tempo à mão. Este motor faz esse papel de direção com o MyHub, entregando dados e não código.

## Como funciona
1. **Roteiro** (MyHub): fórmula Ricks (gancho triplo, "Veja bem,", virada, sem CTA).
2. **Voz** (VoiceBox/Kokoro) e **tempo de cada palavra** (faster-whisper, se instalado).
3. **Direção** (MyHub, só JSON): elenco novo, cenários, objetos 3D montados com formas, e planos de 3 a 7 palavras. Ações, expressões, objetos e efeitos ficam presos à **palavra exata**.
4. **Compilador local**: câmera (macro, chicote, orbita, revelar...), dissolves em movimento, nova composição a cada ≤ 2,2 s, personagens e objetos por frame. Resultado salvo em `direcao.json` (você pode editar).
5. **Kit original**: cartões `rick.js` + palco Blender/EEVEE + brilho + legendas Lilita One. Sem IA na renderização.

## Instalar (uma vez)
```
python instalar_stickman.py            (na raiz da Fábrica; faz backup do que substitui)
motores\stickman_ricks\INSTALAR.bat    (Playwright do Node)
```
Requisitos: Node 22+, Blender 4.2+ (ou `blender_path` no config.json), FFmpeg. Funciona pela interface (motor "Stickman Ricksclips", 9x16) ou:
```
python criar_stickman.py CANAL "tema"
python criar_stickman.py CANAL "tema" --previa     (1 imagem por plano: confira antes de gastar 40 min)
python criar_stickman.py CANAL --projeto projetos/CANAL/PASTA     (retoma o render de onde parou)
python criar_stickman.py CANAL "tema" --rascunho   (render rápido, baixa resolução)
```
## Opções no canal.json / config.json
- `stickman_myhub_model_texto`: modelo do MyHub só para este motor.
- `stickman_branding: true`: aplica logo/encerramento do canal (o kit não usa CTA, por isso vem desligado).
- Efeitos sonoros: coloque arquivos reais em `canais/<canal>/sfx/` (nomes começando com whoosh, pop, impacto, moeda, brilho). Sem arquivos, sai só voz e música. Música: pasta `musicas/` do canal, como nos outros motores.

## Limites honestos
- A qualidade depende da direção do MyHub: o motor valida e descarta pedidos fora do catálogo (listados em `direcao.json`), mas peças e objetos são montados de formas simples. Use `--previa` e edite `direcao.json` se um plano ficar ruim.
- O kit pede cenários muito detalhados; aqui a biblioteca tem 35 peças mais objetos sob medida e vida (nuvens, aves, jorros, ponteiros).
- O gate `tools/study/qa_motion.py` do kit não está incluído nesta pasta. Os testes aqui passaram com ele.
