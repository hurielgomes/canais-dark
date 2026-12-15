# Explainer Code — Fase 1

## O que foi ativado

- Biblioteca com 132 estilos importados de `doorlessai/explainer-video`.
- Seletor de estilo na interface, visível quando o motor Explainer Code está selecionado.
- Geração híbrida: o MyHub escreve um HTML novo para cada vídeo; o runtime local e o renderizador da Fábrica permanecem responsáveis pelo QA e MP4.
- O MyHub recebe como anexos `skill.md`, `STYLE.md`, `demo.html`, `style.json`, `contrato.md` e `api_cheatsheet.md`. O prompt padrão contém o roteiro, os tempos da narração e as regras de entrega, sem despejar o conteúdo dos arquivos de referência no texto.
- O Bridge faz upload dos anexos antes de enviar o prompt. Se não localizar um controle de upload no MyHub, interrompe o job e não envia o prompt sem as referências.

## Instalação / atualização

1. Substitua a pasta da Fábrica pela versão deste pacote, preservando seus arquivos locais de configuração e canais.
2. Atualize a pasta do MyHub-Bridge com a versão incluída, preservando `config.json`, `profiles/`, `data/chat_registry.json` e demais dados privados.
3. Reinicie a Fábrica e o MyHub-Bridge.
4. Selecione o motor **Explainer Code (HTML + Three.js)**.
5. Escolha um estilo no seletor que aparece abaixo do catálogo de motores.
6. Faça um teste com apenas um tema e um formato (recomendado: 9:16 inicialmente).

## Upload de referências pelo MyHub

O Bridge procura `input[type=file]` na interface. Se o MyHub não expuser esse controle diretamente, configure os seletores reais em `myhub-bridge/config.json`:

- `selectors.file_input`: seletores CSS do input de arquivo.
- `selectors.attach_button`: seletores CSS do botão que abre o menu de anexos.

O Bridge aceita até 10 arquivos e 30 MB por job; cada arquivo pode ter até 12 MB. Extensões: `.md`, `.txt`, `.html`, `.htm`, `.json`, `.css`, `.js`, `.svg`, `.png`, `.jpg`, `.jpeg` e `.webp`.

## Observações

- Todos os 132 estilos aparecem na lista, mas isso não significa que cada um tenha sido validado visualmente no runtime local. O HTML gerado pelo MyHub passa pela checagem estática e pelo QA do navegador antes da renderização.
- Os demos originais são referências de estilo, não vídeos finais para produção. O agente deve adaptar o conteúdo ao roteiro e respeitar o contrato local.
- O runtime `explainer_code/core/runtime` já existente na Fábrica foi mantido, pois seus arquivos coincidem com o runtime do repositório de origem. Os componentes específicos de renderização e áudio da Fábrica também foram preservados.
- A integração de upload precisa ser confirmada na interface real da conta MyHub. O código está preparado para input de arquivo padrão e seletores configuráveis; não foi possível testar uma sessão autenticada do MyHub neste ambiente.
