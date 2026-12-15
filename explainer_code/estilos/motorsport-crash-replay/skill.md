# SKILL · Motorsport Crash Replay

**O que e o estilo:** Follow the draft into a banked chicane and freeze the instant two wheels touch.
Melhor para: Race incident analysis, Slipstream explainers, Slow-motion sports replays.

**Tecnicas do demo:** Three.js swept bodywork, banked road mesh and procedural track textures; Time-sampled Catmull–Rom racing lines and trailing vortex ribbons; Wheel-relative impact vectors and projected dual-aspect replay cameras; ExplainerStage telemetry, seeded sparks, skid marks and gravel spray.
Palette de referencia: #E71024 #1353C7 #FFC328 #58595D #0B1018 #F7FAFF.

**Serve para QUALQUER tema**: traduza o tema do roteiro em cenas que usem a linguagem visual deste demo
(mesma paleta, tipografia, tipo de movimento e de camera). O demo conta UMA historia especifica; voce vai contar outra.

## O que COPIAR do demo sem mudar
Todo o kit de desenho e de movimento: `V`, `aggregate`, `axes`, `band`, `bank`, `batch`, `box`, `contactShadow`, `decal`, `enamel`, `flat`, `formula`, `geometry`, `grade`, `group`, `heading`, `headline`, `impact`, `lacquer`, `lane`, `line`, `loadG`, `noseLivery`, `offset`, `optics`, `oval`, `pathU`, `phong`, `plate`, `polygon`, `pose`, `position`, `raceSpline`, `raceTime`, `replayFlag`, `road`, `rod`, `roundel`, `screen`, `shell`, `sideLivery`, `skid`, `slash`, `solid`, `speed`, `spray`, `station`, `strip`, `surface`, `telemetry`, `texture`, `trackInstances`, `type`, `vectors`, `vortex`, `wheel`, `wheelContact`, `wrap`.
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
