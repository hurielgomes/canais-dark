# Fase 3 — Stickman Ricksclips na Fábrica (beta técnico)

## O que esta fase habilita

- Registra `stickman` como motor executável no catálogo da Fábrica.
- Expõe o motor na interface usando o catálogo existente.
- Executa pela fila da Fábrica o renderer original do Ricksclips.
- Renderiza todos os frames da história de demonstração do subkit `cartoon-short-kit` e empacota um MP4 H.264 vertical 1080x1920, sem áudio.
- Salva a saída em `projetos/stickman_ricks/teste-stickman/Rendered/`.

## Limites explícitos desta fase

Este é um teste de integração técnica, não o pipeline editorial final. O tema informado na Fábrica aparece no registro do job, mas a cena renderizada ainda é a história fixa de demonstração do kit. Não há geração de cenas a partir do roteiro, narração, mixagem, efeitos sonoros ou legendas. Apenas 9:16 está habilitado.

## Pré-requisitos

- Node.js 22.6 ou superior (o usuário já validou Node 24.22.1).
- Playwright instalado dentro de `projetos/stickman_ricks/teste-stickman`:
  `npm install playwright`
- Microsoft Edge (ou Brave/Chromium compatível com o renderer original).
- FFmpeg disponível no PATH.

## Instalação

1. Extraia o patch na raiz do repositório, mantendo a estrutura de pastas.
2. Se ainda não existir, prepare o projeto-demo:
   `py motores\stickman_ricks\prepare_project.py --slug teste-stickman --overwrite`
3. Instale Playwright no projeto-demo, se necessário:
   `cd projetos\stickman_ricks\teste-stickman`
   `npm install playwright`
4. Volte à raiz do repositório e reinicie a Fábrica (`python app.py` ou o inicializador habitual).
5. Na criação de vídeo, selecione **Stickman Ricksclips — Beta de teste** e somente **9:16**.

## Resultado esperado

O job termina pela fila normal da Fábrica e registra o caminho do MP4 no log. O arquivo é salvo em `Rendered/stickman_ricks_demo_<id-do-job>.mp4` dentro do projeto-demo.

## Segurança da integração

- `app.py` e `criar_animado.py` não são alterados.
- Os arquivos de `motores/stickman_ricks/original/` permanecem intocados.
- O adaptador e o runner ficam isolados em `motores/adapters/stickman_ricks.py` e `motores/stickman_ricks/run_factory_test.py`.
- A próxima fase deverá substituir a história fixa por um compilador de roteiro/cenas e conectar o áudio existente (VoiceBox/Kokoro), temporização e legendas antes de considerar o motor pronto para produção.
