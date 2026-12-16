# CONTRATO DO HTML (vale para todos os estilos)

Voce escreve UM arquivo HTML completo que o motor renderiza quadro a quadro num Chromium headless.
Devolva o arquivo inteiro dentro de UM unico bloco ```html, sem explicacoes longas fora dele.

## Regras obrigatorias

1. Mantenha a estrutura do demo e um `<script type="module">` com os imports de "/core/runtime/..." exatamente como no demo.
   Preserve o `<script type="importmap">` quando o demo o utilizar (especialmente para Three.js); nao invente nem remova
   importmap. Nao importe mais nada. Nao use CDN, fontes web, imagens externas nem fetch.
2. A cena e uma FUNCAO PURA DO TEMPO: tudo o que aparece deve ser calculado a partir de `t` (segundos) dentro da chamada `.start((t, st) => { ... })` da instancia de `ExplainerStage` (por exemplo `stage.start` ou `st.start`). Proibido: Date.now, performance.now, Math.random (use `createRng(semente)`),
   setTimeout/setInterval, requestAnimationFrame proprio, estado acumulado entre quadros. O motor pode chamar o mesmo `t`
   varias vezes, em qualquer ordem, e o resultado tem que ser identico.
3. Redesenhe o quadro inteiro a cada chamada (comece limpando/pintando o fundo).
4. DUAS proporcoes: 16:9 (1920x1080) e 9:16 (1080x1920). Use `st.W`, `st.H`, `st.isPortrait` e `st.safe`
   ({left,right,top,bottom,w,h}) e recomponha o layout no vertical. Nada de texto fora de `st.safe`.
5. SISTEMA DE COORDENADAS: o canvas do runtime usa origem (0,0) no canto superior esquerdo; x cresce para a direita e y para baixo.
   `st.W` e `st.H` sao as dimensoes logicas do formato ativo. Se o demo usa um quadro local (por exemplo 1000x840) com
   origem tambem no canto superior esquerdo, desenhe nesse mesmo sistema e aplique somente `translate(offsetX, offsetY)`
   + `scale(scale, scale)`. NAO acrescente uma translação negativa para o centro (`translate(-500,-420)`,
   `translate(-W/2,-H/2)` etc.) depois de ja posicionar o quadro. Isso desloca a ilustracao para fora da tela.
   Se o demo usar coordenadas centradas, preserve exatamente a transformacao original dele.
6. TRANSFORMACOES: preserve os helpers de enquadramento/camera do demo (`frameDrawing`, `typeset`, `place`,
   `useCamera` ou equivalentes). Nao substitua uma composicao responsiva do demo por um wrapper generico.
   Nunca aplique o mesmo deslocamento/escala duas vezes.
7. TEMPO DAS CENAS: use exatamente os intervalos [inicio, fim] fornecidos no pedido (eles seguem a narracao).
   `duration` = fim da ultima cena. Cada cena deve ter movimento visivel o tempo todo (nada parado por mais de ~1,5 s).
8. TEXTO: sempre via `st.drawText` / `st.drawParagraph` (eles alimentam o QA de sobreposicao). Idioma: portugues do Brasil,
   com acentos. Use apenas fontes do sistema (Georgia, "Helvetica Neue", Arial, "Courier New", "Comic Sans MS", cursive...).
   Textos longos: quebre em linhas ou use `maxWidth`; nunca deixe um texto cobrir outro.
9. NAO defina `meta.narration` na instancia de `ExplainerStage` (a voz vem de fora). Defina `stage.meta.bgm` e `stage.meta.lang = "pt"`.
10. `events`: lista de `{ t, sfx, gain }` (efeitos sonoros) com 6 a 14 itens bem posicionados nas acoes visiveis.
    sfx validos: whoosh, pop, click, keystroke, marker, riser, sub_drop, impact, chime, radar_ping, paper_flip, data_tick,
    glitch, shutter, stamp. bgm validos: editorial_pulse, minimal_pad, cyber_grid, docu_drone, bento_warm, finance_drive.
11. Termine o arquivo de verdade (`</script></body></html>`). Se estiver ficando longo demais, SIMPLIFIQUE os desenhos
    em vez de cortar: um arquivo incompleto vale zero. Meta: ate ~800 linhas.
12. Reaproveite as funcoes de desenho do demo (copie-as sem mudar) e escreva so o que for novo: as cenas, os textos, os conceitos.
13. Antes de entregar, valide a composicao nos DOIS formatos, 16:9 e 9:16. No 9:16, reorganize a cena (nao apenas corte
    ou reduza o quadro 16:9): desenho e textos devem caber na area segura. Revise os limites esquerdo, direito, superior e
    inferior dos objetos principais, nao apenas os textos.
14. Verifique quadros no inicio, meio e fim de cada cena. Se algum objeto principal tocar ou ultrapassar a borda do quadro,
    ajuste camera, escala ou posicao e verifique novamente.
