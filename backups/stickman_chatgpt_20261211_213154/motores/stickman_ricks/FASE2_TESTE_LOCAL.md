# Stickman Ricksclips — Fase 2: smoke test local

## Objetivo

Validar o renderer Three.js original em uma pasta de projeto isolada antes de conectar roteiro e áudio da Fábrica. O teste usa o `story.js` de exemplo incluído no kit; ele não representa um vídeo novo do canal.

## Preparar o projeto

Na raiz do repositório:

```bat
python motores\stickman_ricks\prepare_project.py --slug teste-stickman
```

Isso cria `projetos/stickman_ricks/teste-stickman/` e copia somente os arquivos necessários ao teste, mantendo a fonte original intacta em `motores/stickman_ricks/original/`.

## Executar no Windows

Abra o terminal dentro de `projetos\stickman_ricks\teste-stickman`:

```bat
npm install playwright@1.49.1
node render_pc.mjs frames 0-90
```

O teste gera 91 quadros em `frames/`, em 1080x1920. Confira se os arquivos `f0000.jpg` a `f0090.jpg` foram criados e se personagens/cenário aparecem corretamente.

## Dependências e limites

- Node.js LTS e Microsoft Edge ou Brave.
- WebGL/GPU funcional.
- FFmpeg será necessário para a etapa de MP4.
- Não executar `RENDER.bat` nesta fase: o arquivo original pressupõe `mix.wav` e `captions.ass`, que ainda não são preparados pela Fábrica.
- O smoke test não ativa o motor no catálogo e não altera `app.py`, `criar_animado.py` nem o renderer original.

## Próxima integração

Depois de confirmar o smoke test, integrar os artefatos reais da Fábrica: texto aprovado, áudio VoiceBox/Kokoro, alinhamento local de palavras, legendas ASS, efeitos/mix e duração total. Só então construir o `story.js` narrativo e automatizar o render completo. O motor permanece `planned` até esse fluxo passar por um teste MP4 ponta a ponta.
