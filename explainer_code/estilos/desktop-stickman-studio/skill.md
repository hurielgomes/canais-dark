# SKILL · Desktop Stickman Animation

**O que e o estilo:** A stick figure steals the marquee tool and turns the tables on a very pushy cursor.
Melhor para: Wordless physical comedy, Creative software demos, Coding stories.

**Tecnicas do demo:** Canvas 2D vector animation; Two-bone inverse kinematics; Three.js perspective debris; Seeded ballistic sparks; ExplainerStage camera.
Palette de referencia: #191732 #FF5724 #FFBD54 #10E6DC #346CFA #F8F5FF.

**Serve para QUALQUER tema**: traduza o tema do roteiro em cenas que usem a linguagem visual deste demo
(mesma paleta, tipografia, tipo de movimento e de camera). O demo conta UMA historia especifica; voce vai contar outra.

## O que COPIAR do demo sem mudar
Todo o kit de desenho e de movimento: `affection`, `animationWindow`, `anticipation`, `arrow`, `at`, `bevel`, `block`, `box`, `brace`, `camera`, `captureBounds`, `chip`, `collisions`, `desktop`, `dot`, `drawRunner`, `editor`, `editorEffects`, `editorFloor`, `editorSource`, `enamel`, `energy`, `flight`, `footShadow`, `frameBox`, `gradient`, `group`, `guide`, `icon`, `label`, `layout`, `light`, `limb`, `line`, `marquee`, `monitor`, `opacity`, `oval`, `paint`, `path`, `pointer`, `pose`, `prop`, `runner`, `scarf`, `shade`, `shell`, `shock`, `sparks`, `squeeze`, `timeline`, `tool`, `toolPlane`, `track`, `visibility`, `wakes`, `wallpaper`.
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
