# SKILL · 3D Sports Tactical Telestrator

**O que e o estilo:** A winger pulls a defender wide. Freeze the play, draw the passing lane and watch the move unfold.
Melhor para: Football & basketball tactical breakdowns, Competitive strategy & market positioning analogies, Esports VOD reviews & frame-by-frame playbooks.

**Tecnicas do demo:** Three.js perspective camera; Cel-shaded vector illustration; Seeded letterpress type; Freeze-frame telestration; Projected goal net and ball physics.
Palette de referencia: #2BCE7D #128455 #FFDA59 #101827 #F5FF40 #ED3651 #FFFEF2.

**Serve para QUALQUER tema**: traduza o tema do roteiro em cenas que usem a linguagem visual deste demo
(mesma paleta, tipografia, tipo de movimento e de camera). O demo conta UMA historia especifica; voce vai contar outra.

## O que COPIAR do demo sem mudar
Todo o kit de desenho e de movimento: `annotate`, `arc`, `arrow`, `ballAt`, `banner`, `coach`, `cover`, `curve`, `foot`, `football`, `form`, `frameShot`, `goal`, `gradient`, `headline`, `highlights`, `line`, `mix`, `netKick`, `oval`, `paint`, `passRoute`, `plane`, `pool`, `positions`, `printBlock`, `project`, `puck`, `puckRadius`, `rect`, `replayTime`, `rig`, `ring`, `scaleAt`, `shadow`, `stands`, `step`, `turf`.
Mantenha a estrutura (importmap, imports de /core/runtime, `ExplainerStage`, `stage.start`). Remova apenas as cenas e os desenhos
que sao especificos da historia do demo e que voce nao for reutilizar.

> **ATENCAO:** este demo tem uma **tabela de glifos fixa** (`letters`/`glyphs`) com so as letras das palavras do demo.
> Qualquer texto novo derruba a cena. Para o texto da SUA historia, desenhe com `st.drawText` (fonte do sistema) ou
> substitua essa funcao por uma versao baseada em fonte que aceite qualquer caractere e acentos.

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
