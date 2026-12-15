# SKILL · Cinematic Ship Turntable

**O que e o estilo:** Orbit a weathered cargo tug, duck beneath its hull and measure the gap that makes the whole design work.
Melhor para: Fictional spacecraft design critiques, Vehicle scale comparisons, Science fiction production design.

**Tecnicas do demo:** Three.js section-lofted hull and telescoping landing gear; Procedural PMREM hangar lighting, panel wear and shadow mapping; Perspective orbit and orthographic clearance grid; Depth-layered Canvas scenery and silhouette wipes.
Palette de referencia: #101722 #718499 #D5D2BF #EB4828 #FFC256.

**Serve para QUALQUER tema**: traduza o tema do roteiro em cenas que usem a linguagem visual deste demo
(mesma paleta, tipografia, tipo de movimento e de camera). O demo conta UMA historia especifica; voce vai contar outra.

## O que COPIAR do demo sem mudar
Todo o kit de desenho e de movimento: `V`, `barrel`, `beacon`, `box`, `flare`, `frame`, `grid`, `group`, `hangar`, `latch`, `line`, `link`, `lit`, `loft`, `measure`, `mesh`, `metal`, `paint`, `pixel`, `pose`, `revealPod`, `shadow`, `sheet`, `shell`, `texture`, `titles`, `type`, `vignette`, `wipe`.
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
