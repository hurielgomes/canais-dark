# SKILL · Minimal Ink Mindset Essays (traco branco sobre grafite)

**O que e o estilo:** ensaios ilustrados de mindset, psicologia, habitos e licoes de livros. Fundo grafite, traco branco quente de
ponta redonda com leve tremor, uma unica cor de destaque (coral) e muito espaco vazio. Um personagem de palitinho expressivo
(a sobrancelha, a inclinacao da cabeca e a posicao da mao contam a historia). Letras grandes de marca-texto + frases em italico.

**Serve para QUALQUER tema** que possa ser contado como uma ideia, um dilema ou uma mudanca de comportamento
(procrastinacao, dinheiro e habitos, relacionamentos, estudo, saude mental, resumo de livro, historia curta...).
Voce nao precisa de um tema "de produtividade": traduza o tema em metaforas desenhaveis.

## O que COPIAR do demo sem mudar
Todo o kit de desenho, na mesma ordem e com o mesmo comportamento: `ease`, `pulse`, `paperGrain`, `place`, `ink`, `metal`,
`foreground`, `line`, `oval`, `dot`, `rays`, `face`, `bell`, `phone`, `book`, `tea`, `desk`, `thought`, alem de `makeMaze`,
`marker`, `typeset` e `frameDrawing`. Delete apenas as cenas do demo que voce nao for usar (`orbits`, `scales`, `silence`, `maze`,
`desk`) — ou reutilize-as quando a narracao combinar com elas (um dilema = `scales`; distracao = `orbits`; o caminho dificil que
fica simples = `maze`; a pessoa lendo/estudando = `desk`).

A funcao `marker()` do demo JA foi adaptada: aceita qualquer caractere, inclusive acentos (Ç, Ã, É...). Nao a substitua nem reescreva.

## O que ESCREVER de novo (e so isso)
1. O array `shots`: **uma entrada por cena do roteiro**, com `start` EXATO do pedido, `draw` (funcao de desenho) e `lines`.
   `duration` = duracao total do pedido. Remova o texto de exemplo do demo; os `events` (sons) devem acompanhar as acoes das SUAS cenas.
2. Uma funcao de desenho nova para cada cena que nao reaproveita uma do demo. Assinatura: `function nome(t, quiet) { ... }`.
   O desenho vive num quadro de **1000 x 840** (origem no canto superior esquerdo; o centro e 500,420). Monte-o com `ink`, `line`,
   `oval`, `dot`, `place` e as pecas prontas (`face`, `bell`, `phone`, `book`, `tea`, `rays`).
3. Os textos (`lines`): `[primeira, segunda]`.
   - `marker: true` -> duas linhas grandes de marca-texto (a segunda em coral). Use para o golpe de efeito da cena.
   - sem `marker` -> primeira em marca-texto branca + segunda em serifa italica (a "resposta" ou o complemento).
   - So uma linha -> aparece grande embaixo. `quiet: true` -> cena calma sem o risco coral. `right: true` -> desenho a direita.
   - `hit: true` -> mantem a primeira linha maior (use no maximo uma vez, para a virada).
   - Limites: primeira linha ate ~14 caracteres, segunda ate ~24. Frases curtas e fortes, em portugues do Brasil.

## Como transformar a narracao em desenho
Para cada cena, escolha **um sujeito**, **uma acao que se desenha aos poucos** e **um movimento continuo discreto**:
- sujeito: o personagem (`face` + corpo de palitinho), um objeto-metafora ou um diagrama simples;
- acao progressiva: o tracado vai aparecendo com `end` em `oval`, `line` crescendo, um caminho sendo percorrido, um objeto entrando;
- movimento continuo: respiracao, balanco leve, olhar que se move, particulas/raios pulsando (`pulse`, `sin`, `noise2D`).
Metaforas uteis: ideia = lampada/bell; distracao = objetos orbitando; escolha = balanca; esforco/progresso = caminho/escada;
tempo = ampulheta/relogio; dinheiro = moedas empilhadas ou saco furado; pressao = parede se fechando; clareza = traco que se endireita.
Desenhe formas simples (circulos, retangulos, linhas). Menos detalhe e mais clareza: o estilo e minimalista.

## Cor e movimento
- Fundo grafite (`slate`), traco branco (`white`), cinza para segundo plano, **coral (`red`) so para a interrupcao, a decisao ou a ideia-chave**.
- Cada cena tem que ter alguma coisa se movendo o tempo todo. Camera: pequenos zooms via `frameDrawing`; para uma cena nova,
  use o ramo padrao (o `else`) ou adicione um ramo com `focusX/focusY/zoom` proprios.
- No vertical (9:16) o texto vai embaixo da acao (o `typeset` e o `frameDrawing` do demo ja fazem isso — nao altere).

## Checklist antes de responder
- [ ] uma cena por trecho do roteiro, com os tempos exatos; `duration` correto
- [ ] nenhum `Math.random`, `Date.now`, timers ou rede; aleatoriedade so com `createRng(semente)`
- [ ] todos os textos em pt-BR via `marker`/`drawText`, dentro da area segura
- [ ] `events` com sons coerentes com as acoes (6 a 14)
- [ ] arquivo completo, terminando em `</script></body></html>`
