# CONTRATO DO HTML (vale para todos os estilos)

Voce escreve UM arquivo HTML completo que o motor renderiza quadro a quadro num Chromium headless.
Devolva o arquivo inteiro dentro de UM unico bloco ```html, sem explicacoes longas fora dele.

## Regras obrigatorias
1. Mantenha a estrutura do demo: `<script type="importmap">` para "three" e um unico `<script type="module">` com os imports
   de "/core/runtime/..." exatamente como no demo. Nao importe mais nada. Nao use CDN, fontes web, imagens externas nem fetch.
2. A cena e uma FUNCAO PURA DO TEMPO: tudo o que aparece deve ser calculado a partir de `t` (segundos) dentro de
   `stage.start((t, st) => { ... })`. Proibido: Date.now, performance.now, Math.random (use `createRng(semente)`),
   setTimeout/setInterval, requestAnimationFrame proprio, estado acumulado entre quadros. O motor pode chamar o mesmo `t`
   varias vezes, em qualquer ordem, e o resultado tem que ser identico.
3. Redesenhe o quadro inteiro a cada chamada (comece limpando/pintando o fundo).
4. DUAS proporcoes: 16:9 (1920x1080) e 9:16 (1080x1920). Use `st.W`, `st.H`, `st.isPortrait` e `st.safe`
   ({left,right,top,bottom,w,h}) e recomponha o layout no vertical. Nada de texto fora de `st.safe`.
5. TEMPO DAS CENAS: use exatamente os intervalos [inicio, fim] fornecidos no pedido (eles seguem a narracao).
   `duration` = fim da ultima cena. Cada cena deve ter movimento visivel o tempo todo (nada parado por mais de ~1,5 s).
6. TEXTO: sempre via `st.drawText` / `st.drawParagraph` (eles alimentam o QA de sobreposicao). Idioma: portugues do Brasil,
   com acentos. Use apenas fontes do sistema (Georgia, "Helvetica Neue", Arial, "Courier New", "Comic Sans MS", cursive...).
   Textos longos: quebre em linhas ou use `maxWidth`; nunca deixe um texto cobrir outro.
7. NAO defina `stage.meta.narration` (a voz vem de fora). Defina `stage.meta.bgm` e `stage.meta.lang = "pt"`.
8. `events`: lista de `{ t, sfx, gain }` (efeitos sonoros) com 6 a 14 itens bem posicionados nas acoes visiveis.
   sfx validos: whoosh, pop, click, keystroke, marker, riser, sub_drop, impact, chime, radar_ping, paper_flip, data_tick,
   glitch, shutter, stamp. bgm validos: editorial_pulse, minimal_pad, cyber_grid, docu_drone, bento_warm, finance_drive.
9. Termine o arquivo de verdade (`</script></body></html>`). Se estiver ficando longo demais, SIMPLIFIQUE os desenhos
   em vez de cortar: um arquivo incompleto vale zero. Meta: ate ~800 linhas.
10. Reaproveite as funcoes de desenho do demo (copie-as sem mudar) e escreva so o que for novo: as cenas, os textos, os conceitos.
