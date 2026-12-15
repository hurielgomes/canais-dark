# SKILL · 3D Subsea & Orbital Network

**O que e o estilo:** Trace a signal across the Atlantic, inside an armored fiber cable and through low Earth orbit.
Melhor para: Global cloud & CDN infrastructure films, Telecom, subsea cable & satellite explainers, Geopolitical & cross-border payment stories.

**Tecnicas do demo:** Three.js; Natural Earth coastlines; GLSL ocean and atmospheric scattering; Helical cable cutaway; Orbital relay and projected labels.
Palette de referencia: #142235 #344A61 #ECF2F6 #1761AB #65CEDD #FFAD52.

**Serve para QUALQUER tema**: traduza o tema do roteiro em cenas que usem a linguagem visual deste demo
(mesma paleta, tipografia, tipo de movimento e de camera). O demo conta UMA historia especifica; voce vai contar outra.

## O que COPIAR do demo sem mudar
Todo o kit de desenho e de movimento: `V`, `add`, `amplify`, `atlas`, `backdrop`, `barrel`, `bead`, `box`, `canvas`, `collar`, `finish`, `frame`, `geo`, `glint`, `globe`, `group`, `halfShell`, `ink`, `leader`, `lettering`, `openCable`, `paint`, `relay`, `resize`, `route`, `sand`, `screen`, `shoot`, `solid`, `texture`, `tube`, `type`, `updateRoutes`.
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
