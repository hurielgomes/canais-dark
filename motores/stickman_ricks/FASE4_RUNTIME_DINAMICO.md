# Stickman Ricksclips — runtime dinâmico integrado

Esta atualização substitui o smoke-test de história fixa por um pipeline dinâmico que adapta o kit fornecido em `original/`:

- `characters/rick.js` + `rick_ext.js`: cartões de personagens no visual Ricksclips;
- `blender/export.mjs` + `blender/web/export_page.js`: exportação de cartões, câmeras e timeline;
- `blender/parts/*.py`: palco 3D toon, materiais, outlines, cartões e driver por frame;
- `blender/build.py`: composição da cena Blender;
- VoiceBox/Kokoro e geração de roteiro: funções já existentes em `criar_video.py`.

## Execução

O usuário continua criando a tarefa pela Fábrica. O adaptador chama `runtime/run_dynamic_story.py`, que:

1. gera o roteiro com o provedor de texto já configurado na Fábrica;
2. gera as faixas de voz usando VoiceBox/Kokoro configurado no canal;
3. interpreta cada cena e seleciona ambiente, ação, elenco, objetos e enquadramento;
4. gera `story.js` com o renderer `T.rick` (não usa o soldado romano fixo);
5. constrói sets Blender por arquétipo e props 3D;
6. exporta frames/câmera/cartões com Playwright e renderiza os frames no Blender EEVEE;
7. monta MP4 com narração, trilha opcional do canal, glow e legendas;
8. registra a entrega na pasta padrão `projetos/<canal>/.../saida/`.

## Dependências locais

- Node.js 22+;
- Playwright instalado em `projetos/stickman_ricks/teste-stickman` (`npm install playwright`);
- Microsoft Edge ou Brave disponível;
- Blender 4.x instalado. Se não estiver em `C:\Program Files\Blender Foundation\...`, definir `BLENDER_PATH` apontando para `blender.exe`;
- FFmpeg no PATH;
- VoiceBox/Kokoro e provedor de roteiro configurados como já são usados pela Fábrica.

## Limites honestos desta entrega

O runtime cria ambientes por arquétipo (escritório, escola, rua, casa, antigo, floresta, espaço e laboratório) e compõe objetos reconhecidos a partir do storyboard. A identidade visual do personagem vem do renderer oficial `rick.js`. A interpretação semântica é baseada nas cenas/descrições retornadas pelo roteiro e no interpretador local; temas muito específicos podem precisar de vocabulário/props adicionais. Não é geração ilimitada de malhas 3D arbitrárias.

A validação automática desta entrega cobre compilação Python, geração do módulo JavaScript, sintaxe do módulo e construção do script Blender. O ambiente de desenvolvimento desta execução não contém Blender, portanto a renderização EEVEE final precisa ser confirmada na máquina Windows do projeto.
