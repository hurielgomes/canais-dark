# Stickman Ricksclips — Fase 3.1: registro em Vídeos Prontos

## Problema corrigido

A Fase 3 gerava o MP4 dentro de `projetos/stickman_ricks/teste-stickman/Rendered/`. A tela **Vídeos Prontos** não varre essa pasta: ela procura entregas em `projetos/<canal>/<projeto>/saida/*.mp4`, acompanhadas de `roteiro.json`.

## O que muda

- O renderer continua usando o projeto-demo original em `projetos/stickman_ricks/teste-stickman`.
- Ao concluir, o runner copia o MP4 para `projetos/<canal>/stickman_<tema>_<job>/saida/<tema>_9x16.mp4`.
- Cria `roteiro.json` e `publicacao.txt` no formato esperado pela biblioteca.
- Tenta gerar `miniatura.jpg` com FFmpeg; se a miniatura falhar, o vídeo continua registrado.
- Emite `Projeto: <caminho>` com o caminho final para o worker associar o job à pasta de entrega.
- O registro é idempotente para reexecuções do mesmo job.

## Instalação

1. Faça backup da pasta do projeto.
2. Extraia o ZIP na raiz `C:\canais-dark`, mantendo os caminhos e substituindo os dois arquivos indicados.
3. Reinicie a Fábrica.
4. Execute uma nova tarefa com Stickman Ricksclips em 9:16.
5. Ao concluir, confira a aba **Vídeos Prontos** do canal escolhido.

Não é necessário reinstalar Playwright nem preparar novamente o projeto-demo. Não há alterações em `app.py`, `criar_animado.py` ou nos motores existentes.

## Validação feita

- Compilação Python dos arquivos alterados.
- Testes do adaptador, assets e contrato de registro/listagem: 8 testes aprovados.
- O teste de listagem usa `app.lista_videos()` real com uma pasta temporária e confirma que o vídeo aparece como pronto em `9x16`.

A renderização real com Edge/Playwright/FFmpeg continua sendo feita no computador local do usuário.
