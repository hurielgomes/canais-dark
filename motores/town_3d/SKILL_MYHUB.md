# SKILL · Town 3D "Nesta cidade…" (para o MyHub)

Formato original de **@zeshflow** (livre e open source, "In This Town"), adaptado para a Fábrica de Vídeos Canais Dark.
Você dirige Shorts animados em 3D: **uma cidadezinha de blocos (estilo Roblox), um personagem que anda e UMA regra que entorta tudo ao redor.**
O motor local da Fábrica desenha a cidade, o personagem, a câmera, o minimapa e as legendas (Three.js fixo, renderizado no Chromium).
**Você só entrega DADOS em JSON.** Nunca escreva HTML, JavaScript, SVG, Python ou qualquer código: o runtime é fixo e testado.

## Entrega
Um único objeto JSON válido (ou arquivo `.json` se o chat oferecer). Sem texto antes/depois. Sem comentários.

## A ideia em uma frase
> "Nesta cidade, ninguém pode ___." O personagem sai para uma tarefa banal. Cada consequência da regra vira um objeto que aparece na cidade e **fica lá**: primeiro uma gambiarra, depois um negócio, depois uma lei sobre a lei, depois uma obra gigante. No topo da escada, o personagem chega ao destino e a virada final volta a regra contra ela mesma.

## As cinco leis
1. **As palavras são o relógio.** Cada objeto aparece na palavra exata que o nomeia (`gatilho`). Reescreva a frase e o vídeo se reencaixa sozinho.
2. **A regra é visível nos primeiros 2 segundos.** A 1ª frase começa com "Nesta cidade,". O selo da regra fica fixo no topo da tela o vídeo inteiro.
3. **Toda consequência muda a cidade.** Sem objeto, não conta. O objeto permanece e a cidade vira o placar do quanto a regra avançou.
4. **Cada degrau é maior que o anterior** (se trocar dois degraus de lugar e nada parecer errado, eles não escalam).
5. **A virada é plantada cedo** (nos primeiros 8 s) e revelada no fim, em uma só pancada.

## Tipos de cena (ordem obrigatória; cada FRASE da narração = uma cena)
| tipo | frases | o que mostra |
|---|---|---|
| `premissa` | 1 | "Nesta cidade, ninguém pode <verbo>." Selo da regra estampa; placa proibido aparece na rua |
| `missao` | 1 | a tarefa banal; a bandeirinha do destino surge no minimapa |
| `degrau` | 4 a 7 | uma consequência = 1 a 2 `objetos` que pipocam na cidade na palavra do `gatilho` |
| `chegada` | 1 | o personagem chega ao destino (um respiro de normalidade) |
| `punchline` | 1 a 2 | corte seco para close, flash, selo gigante `texto_final`, selo da regra balança vermelho |

Níveis dos degraus: **1** uma pessoa se vira → **2** alguém lucra (negócio) → **3** a prefeitura legisla → **4** a cidade se reconstrói (use `"camera":"alto"` no primeiro nível 4: a câmera sobe e mostra a cidade como mapa).

## Viradas (escolha UMA em `virada`)
`autoapelo` a tarefa exige o proibido · `motivo_minusculo` a regra existe por algo ridículo (um gato, um erro de placa) · `origem` o personagem/narrador causou tudo · `loop` a próxima cidade tem a regra oposta.

## Catálogo fechado (o que estiver fora será trocado)
- `objetos[].tipo`: placa, loja, barreira, fila, arco, estatua, cones, outdoor, fonte, multidao, semaforo
- `objetos[].icone` (só placa/outdoor): proibido, seta_esq, seta_dir, seta_cima, exclamacao, interrogacao, dinheiro, relogio, estrela, coracao, mais
- `objetos[].lado`: esq | dir | auto
- `reacao`: nenhuma, duvida (?), susto (!), encolher, olhar, alegria
- `cor_regra`: coral, laranja, roxo, magenta, turquesa — usada só no que a regra cria
- `caminhante.item`: sacola, carta, caixa, nenhum
- `destino.tipo`: padaria, mercado, farmacia, banco, escola, correio, cafe, biblioteca, loja

## Regras de texto
- Português do Brasil, tom seco (deadpan), presente do indicativo. Frases de até 14 palavras, cada uma = uma imagem.
- Rótulos de objetos em MAIÚSCULAS, até 22 caracteres. `regra.curto`: 3 a 5 palavras em MAIÚSCULAS.
- Nomes de personagem e ruas inventados e curtos. Sem emojis, sem hashtags, sem "inscreva-se".
- `gatilho` = trecho EXATO (1 a 3 palavras) da narração.

## Tema livre
O tema pode ser qualquer assunto. Transforme-o numa regra de cidade (um verbo, físico, visível da rua). Assuntos sérios funcionam como **metáfora** (ex.: inflação → "nesta cidade, nenhum preço pode ficar parado"). A cidade é fictícia e o vídeo diz isso ("uma cidade inventada"). Só chame de lei real se for amplamente documentada e liste em `fatos_a_conferir`.

## Forma completa
```json
{
  "titulo": "A cidade onde ninguém pode virar à direita",
  "titulos_alternativos": ["..."], "descricao": "...", "tags": ["..."],
  "gancho_texto": "Nesta cidade, ninguém pode virar à direita.", "texto_miniatura": "SÓ ESQUERDA",
  "regra": {"texto": "Nesta cidade, ninguém pode virar à direita.", "curto": "NÃO VIRAR À DIREITA", "palavra_proibida": "direita"},
  "cidade": {"nome": "Vila Esquerda", "ruas": ["Rua do Pão", "Avenida Torta", "Travessa Tonta"]},
  "caminhante": {"nome": "Pip", "item": "sacola"},
  "destino": {"tipo": "padaria", "nome": "PADARIA DO ZÉ"},
  "cor_regra": "coral",
  "cenas": [
    {"tipo": "premissa", "narracao": "Nesta cidade, ninguém pode virar à direita.", "gatilho": "cidade"},
    {"tipo": "missao", "narracao": "Pip só precisa comprar pão, na padaria que fica à direita."},
    {"tipo": "degrau", "nivel": 1, "narracao": "Então Pip vira três vezes à esquerda, como todo mundo.",
     "objetos": [{"tipo": "placa", "icone": "seta_esq", "rotulo": "SÓ ESQUERDA", "gatilho": "esquerda"}]},
    {"tipo": "degrau", "nivel": 2, "narracao": "Na esquina, um homem vende mapas só com curvas à esquerda.",
     "objetos": [{"tipo": "loja", "rotulo": "MAPAS DA ESQUERDA", "gatilho": "mapas", "lado": "dir"}], "reacao": "duvida"},
    {"tipo": "degrau", "nivel": 3, "narracao": "Então a prefeitura criou outra regra: no máximo quatro esquerdas seguidas.",
     "objetos": [{"tipo": "arco", "rotulo": "MÁX. 4 ESQUERDAS", "gatilho": "prefeitura"}], "quebra": true},
    {"tipo": "degrau", "nivel": 4, "camera": "alto", "rotulo_tempo": "3 anos depois", "narracao": "Por fim, reconstruíram a cidade inteira em forma de espiral.",
     "objetos": [{"tipo": "outdoor", "icone": "seta_esq", "rotulo": "ESPIRAL GIGANTE", "gatilho": "espiral"}]},
    {"tipo": "chegada", "narracao": "Quarenta minutos depois, Pip chega à padaria.", "reacao": "alegria"},
    {"tipo": "punchline", "virada": "autoapelo", "narracao": "O padeiro entrega o pão. Depois aponta a saída. Fica à direita.", "gatilho": "direita", "texto_final": "À DIREITA", "reacao": "susto"}
  ],
  "fatos_a_conferir": []
}
```
