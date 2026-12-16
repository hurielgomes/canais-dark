# Motor Humor Cartoon (`humor_cartoon`)

Animacao cartoon de humor para shorts (9x16) e videos (16x9): mascote e elenco com expressoes e poses, objetos em SVG, gags e legenda sincronizada.
A IA so escreve texto (roteiro, direcao em JSON e SVGs de objetos novos). A renderizacao e local, deterministica e sem IA.

## Instalacao (uma vez)
1. Copie os arquivos do pacote para a raiz do projeto (nada existente e sobrescrito).
2. `pip install playwright` (usa o Chromium/Chrome/Edge que ja estiver instalado; se o MyHub-Bridge funciona, o navegador ja esta ok).
3. `python instalar_humor.py` registra o motor no `motores/catalogo.json` (so acrescenta um bloco; backup em `catalogo.json.bak_humor`; `--remover` desfaz).
4. Teste: `python -m unittest tests.test_humor_integracao -v` e `python criar_humor.py <canal> "tema" --simular`.

## Uso
`python criar_humor.py <canal> "E se a gravidade sumisse por 5 segundos?" --formatos 9x16` (mesmos argumentos do `criar_cenas2d.py`: `--duracao`, `--categoria`, `--entrega-format`, `--roteiro`, `--projeto`, `--revisar`, `--simular`, `--diretor myhub|gemini|local|auto`).
Pela interface o motor aparece como "Humor cartoon (animacao)".

## Fluxo
1. Roteiro (mesmo gerador do projeto; categoria padrao `humor`). 2. Voz (mesmo TTS do canal). 3. Tempo de cada palavra (faster-whisper se instalado; senao estimado pelo tamanho).
4. Direcao: a IA recebe o catalogo (personagens, poses, expressoes, acoes, efeitos, cenarios) e devolve um JSON por cena, citando a palavra da fala em que cada coisa acontece.
   Valor fora do catalogo vira o mais proximo e fica registrado em `humor/lacunas.json` (e isso mostra o que falta ampliar).
5. Objetos: biblioteca primeiro (`humor/biblioteca_props/`); os que nao existem o MyHub desenha (lotes de 2, arquivo anexo), o validador corrige/reprova e os aprovados entram na biblioteca para os proximos videos.
6. Render por cena em processos paralelos (cache por cena) e montagem com audio, musica, branding e miniatura.

## Arquivos do projeto de video (`projetos/<canal>/<data_tema>/humor/`)
- `direcao.json`: direcao das cenas. Para editar a mao, mude o que quiser e coloque `"manual": true` na raiz; o motor passa a reaproveitar o arquivo.
- `props.json`: de onde veio cada objeto (biblioteca / ia / parecido / omitido). `props_recebidos/`: SVGs originais recebidos do MyHub.
- `lacunas.json`: pedidos da IA trocados pelo valor mais proximo.

## Configuracoes opcionais (config.json e canal)
`humor_diretor_padrao` (config) | no canal: `humor_personagem` (mascote, padrao A), `humor_elenco` (ex.: ["B","C","D"]), `humor_legenda_palavras` (3), `humor_legenda_maiusculas` (false), `humor_processos` (render em paralelo; padrao metade dos nucleos, ate 4), `humor_alinhar` (true), `humor_gpu` (false; use true so se o seu navegador renderizar bem com GPU), `humor_cta_palavra` (palavra do "comenta"), `humor_fonte` (caminho de uma fonte .otf/.ttf).

## Vocabulario (resumo)
Personagens A (mascote), B, C, D. Cenarios: rua, parque, sala_aula, quarto, cozinha, escritorio, espaco, abstrato (com cor). 25 expressoes e 16 poses.
Acoes (personagem/objeto): entra_pop, entra_cai, entra_esq/dir/sobe/fade, sai_*, sumir, pular, queda, flutuar, tremer, crescer, encolher, pulsar, girar, balancar, atravessar, virar, estilhacar.
Efeitos: zoom_punch, zoom_lento, shake, flash, linhas_velocidade, anel_choque, explosao, aura, chuva, confete, brilhos, fumaca, raios, texto, selo, contador, medidor, barra, comentario, seta. Transicoes: corte, flash, zoom.
Lista completa e sinonimos aceitos: `humor/vocab.py`.

## Limitacoes conhecidas
- Qualidade dos objetos novos depende do SVG que o MyHub gera (estilo flat; itens muito complexos saem mais simples).
- Personagens so de frente, sem pose sentada, sem sincronia labial.
- A direcao nao evita sobreposicao entre objetos e personagens quando a IA escolhe posicoes parecidas.

## Se o navegador travar durante o render
O motor reabre o navegador e retoma do mesmo quadro (ate 3 vezes) e avisa no console quando um quadro demora mais de 4 s, listando os efeitos ativos naquele instante.
Se a falha persistir, ele grava `segmentos/<formato>/cena_NN.diag.json` (quadro, instante, efeitos e tamanho dos objetos). Experimente `"humor_processos": 1` no canal.

## Composicao da cena (como o motor evita cena bagunçada)
A direcao (IA) informa por cena: `foco` (personagem | objeto | dialogo | ambiente | grupo), e por objeto `maior_dimensao_m` (tamanho real em metros; o personagem mede 1,7 m), `local` (chao | parede | ar), `y_m` (altura do chao, para objetos de parede), `destaque` e `junto_de`/`lado`.
- **Lotacao por foco** (o motor corta o excesso, ficando com os objetos que a fala cita): personagem 2 pers./3 objetos; objeto 2/4; dialogo 2/1; ambiente 2/4; grupo 3/1.
- **Escala real:** porta 2,1 m fica maior que o personagem; objetos muito pequenos (celular, campainha) sao realcados para aparecer.
- **Objeto principal** (foco objeto/ambiente): fica no lugar pedido, atras dos personagens, que se afastam; objeto de parede (campainha, quadro) fica na altura certa, atras dos personagens; objeto "junto_de" outro e colado nele.
- **Cenario estavel:** o motor mantem UM cenario coerente com o assunto e so troca de lugar quando a fala cita o lugar (escola, rua, parque...) ou, para "abstrato", quando a cena tem contador/medidor/barra. Interiores e reformas usam o cenario `parede` (parede lisa + piso). Cada troca recusada fica em `humor/lacunas.json`.
- **Biblioteca:** `index_base.json` (distribuido com o motor, com o tamanho real dos objetos) + `index.json` (os que o MyHub desenhou; este prevalece).

## Tela cheia, ritmo automatico e som visualizado (decididos pelo codigo, sem depender da IA)
- **Tela cheia (9x16):** linha do chao mais alta e personagens/objetos maiores e centrais (1 personagem 0,44 da altura; 2 e 3 personagens menores; 3 em triangulo com o do meio a frente). O objeto-estrela do foco "objeto/ambiente" ocupa pelo menos ~36% da altura. Objetos flutuantes nunca saem da tela. Textos e HUD ficam no terco superior.
- **Ritmo (camera):** cada cena vira janelas de ~2,5 s: empurra, aproxima do assunto (sem perder o personagem de vista), abre, panoramica. Zoom curto nas palavras destacadas da legenda (ate 3 por cena). Desligar: `"humor_ritmo": false` no canal.
- **Som visualizado:** palavras como batida, estrondo, explosao, barulho, vento, grito, campainha, passos viram onomatopeia (TOC!, BUM!, UUUSH!...) com tremor de tela e onda de choque; "tres batidas" vira 3 TOC. Nao duplica texto que a IA ja pediu e limita a 3 por cena. Desligar: `"humor_som": false`. Lista em `humor/ritmo.py` (SONS).

## Tratamento visual e elementos (o roteiro/direcao decide o que aparece, nao so personagens e objetos)
A direcao agora devolve `conceito_visual` (ideia central do video, elementos que o assunto realmente pede e por que, cenario base e cor) e, por cena, `elementos`.
Elementos disponiveis (todos opcionais; **nenhum e usado por habito**): `calendario`, `grade` (N icones enchendo), `relogio`, `nivel` (agua/liquido subindo), `termometro`, `placar`, `manchete`, `tela_celular` (conversa), `linha_do_tempo`, `lista`, `balao` (fala/pensamento), `titulo` (gancho, com faixa tipo "SPOILER"), `cartao` (virada/"PARTE 2"), `enquete`.
- `chaves: [{"em": palavra, "v": valor}]` amarram calendario, grade, nivel e termometro a palavras da fala (o calendario marca o dia 30 quando a narracao diz "dia trinta"). Cada palavra e procurada depois da anterior.
- Elementos grandes (tela_celular, manchete, lista, enquete, cartao) viram `foco: "elemento"`: o personagem fica pequeno na lateral e o elemento ocupa a cena.
- Na faixa superior so um elemento por vez (o anterior termina antes do proximo comecar). Elementos nao cabem fora da tela (o motor ajusta).
- O conceito fica em `humor/direcao.json` (campo `conceito`) e o cenario base/cor dele mandam no estabilizador de cenario. Para regerar com o novo formato, apague `humor/direcao.json`.

## Area segura de enquadramento (nada sai da tela)
- **Camada fixa** (elementos, textos, chip, baloes): cada peca passa por uma area segura (3% nas laterais, 2,5% no topo e ate 80% da altura, acima da legenda). Se for maior, e reduzida; se estiver no canto, e deslocada. Valem rotacao e contorno. Os baloes de fala sao desenhados nessa camada, ancorados no personagem, e um nao cobre o outro.
- **Camera:** guarda de enquadramento. O zoom e o foco sao limitados para que personagens e objetos visiveis fiquem sempre inteiros; o zoom do ritmo automatico ficou menor (empurrar 1,07; aproximar 1,22; abrir ate 1,0; panoramica 1,08).
- **Tamanhos:** grade e calendario com poucos itens nao viram icones gigantes; placar e elementos "grandes" ficaram menores; elementos grandes na mesma cena aparecem um por vez.
- **Teste:** `python -m unittest tests.test_humor_enquadramento -v` roda cenas de estresse no navegador e falha se qualquer peca sair da tela em qualquer instante (ignorado se o Playwright nao estiver instalado).

## Coerencia dos objetos e revisao da biblioteca
- **Livro de objetos** (`conceito_visual.objetos`): a direcao define UMA vez cada objeto recorrente (ref, descricao, tamanho real, local); nas cenas so cita o ref. O mesmo objeto tem o mesmo desenho em todo o video (antes, cada cena descrevia de novo e saia um desenho diferente).
- **Semantica de "local":** objeto grande (maquina, dispensador, movel, acima de 0,9 m) nunca fica pendurado na parede, e nada grande flutua sem motivo (so com flutuar/queda/atravessar). Corrigido e registrado em `humor/lacunas.json`.
- **Estrela da cena (`destaque`)** vai para o centro da imagem (palco), em tamanho grande; objetos de contexto seguem tamanho e altura reais.
- **Balao de fala** aponta para a cabeca de quem fala (personagem ou objeto) e fica dentro da tela. Sons e vozes ("a maquina chamou") devem virar balao do objeto ou onomatopeia.
- **Personagens** nunca ficam cortados nas laterais.
- **Descricao dos objetos:** a biblioteca guarda o que cada desenho mostra e a direcao ve isso (evita "botao" de costura num video de "botao" de apertar).
- **Revisar a biblioteca:** `python -m humor.revisar_props` gera `humor/biblioteca_props/_catalogo.png` com todos os objetos (contorno laranja = desenhado pela IA); `python -m humor.revisar_props --apagar nome1,nome2` apaga os ruins (os da instalacao sao protegidos).
