# SKILL · Animated Algorithm Visualizer

**O que e o estilo:** Watch two search fronts cross a river of violet ink and trace the same shortest path.
Melhor para: Shortest paths and route planning, Visual comparisons of search algorithms, Graph theory and optimization lessons.

**Tecnicas do demo:** ExplainerStage Canvas 2D; Three.js vectors and splines; Dijkstra and A* search traces; Marching squares contours.
Palette de referencia: #100D25 #361080 #7B32E3 #D9C6FF #A7C5FF #FFF568 #FFFBFF.

**Serve para QUALQUER tema**: traduza o tema do roteiro em cenas que usem a linguagem visual deste demo
(mesma paleta, tipografia, tipo de movimento e de camera). O demo conta UMA historia especifica; voce vai contar outra.

## O que COPIAR do demo sem mudar
Todo o kit de desenho e de movimento: `atlas`, `buildMap`, `comparison`, `diagram`, `disc`, `ending`, `fade`, `finish`, `flare`, `framing`, `glow`, `gradient`, `ground`, `layer`, `lens`, `line`, `lineOfType`, `note`, `opening`, `registration`, `river`, `routeStroke`, `searchLayer`, `silver`, `solve`, `terminal`, `text`, `trace`, `vec`, `wave`, `waveSamples`, `weight`.
Mantenha a estrutura (importmap, imports de /core/runtime, `ExplainerStage`, `stage.start`). Remova apenas as cenas e os desenhos
que sao especificos da historia do demo e que voce nao for reutilizar.

## O que ESCREVER de novo (e so isso)
1. A linha do tempo: **uma cena por trecho do roteiro**, com os tempos EXATOS do pedido. `duration` = duracao total do pedido.
2. Os desenhos/conceitos de cada cena, reaproveitando as funcoes do kit e escrevendo novas so quando for preciso.
3. Os textos de tela em portugues do Brasil (curtos, fortes, via `st.drawText`/`st.drawParagraph`), no mesmo tom e tipografia do demo.
4. Os `events` (efeitos sonoros) coerentes com as acoes das suas cenas (6 a 14).

## Como transformar a narracao em imagem
Para cada cena escolha **um sujeito**, **uma acao que se revela aos poucos** e **um movimento continuo discreto**.
Prefira formas simples e legiveis. Nada fica parado por mais de ~1,5 s. A camera se move com pequenas variacoes entre as cenas.
Layout: recomponha para 16:9 e 9:16 como o demo faz (`st.isPortrait`, `st.safe`).

## Checklist antes de responder
- [ ] uma cena por trecho do roteiro, tempos exatos; `duration` correto
- [ ] nenhum `Math.random`, `Date.now`, timers ou rede; aleatoriedade so com `createRng(semente)`
- [ ] textos em pt-BR, dentro da area segura, sem sobreposicao
- [ ] arquivo completo, terminando em `</script></body></html>`
