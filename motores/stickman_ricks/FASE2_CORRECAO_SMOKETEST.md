# Correcao do smoke test Ricksclips - Fase 2

## Causa
O preparador anterior combinou `kit/example/soldier/story.js` (que chama `T.romanFront`) com `engine/web/main_template.js` e o bundle de personagens do motor principal. Essa combinacao nao inclui a implementacao `romanFront` esperada pelo exemplo.

## Correcao
O preparador agora usa o conjunto coerente do subkit `cartoon-short-kit`:
- `kit/engine/index.html`, `main.js`, `paint.js`, `motion.js`, `roman.js`;
- `kit/vendor/toon.ts`, convertido localmente para JS com `node:module.stripTypeScriptTypes`;
- `kit/example/soldier/story.js`;
- `engine/web/lib/three.module.js` e o renderer PC original.

Os arquivos dentro de `original/` nao sao alterados. O projeto de teste e recriado isoladamente.

## Aplicacao
Extraia o patch na raiz do repositorio, substituindo somente `motores/stickman_ricks/prepare_project.py` e adicionando este documento. Depois execute:

```bat
py motores\stickman_ricks\prepare_project.py --slug teste-stickman --overwrite
cd projetos\stickman_ricks\teste-stickman
node render_pc.mjs frames 0-90
```

Se o Playwright nao estiver instalado nesse projeto:

```bat
npm install --save-dev playwright
```

O comando anterior `npm install playwright@1.49.1` instalou uma versao antiga que reportou vulnerabilidade alta. O patch nao fixa essa versao antiga; use a versao atual resolvida pelo npm.

Sucesso esperado: `done 91 frames` e arquivos `frames/f0000.jpg` ate `frames/f0090.jpg`.
