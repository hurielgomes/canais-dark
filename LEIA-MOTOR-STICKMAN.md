# Motor Stickman Ricks v2

Estilo do **Ricks Clips Style Kit**, sem mexer em nada do kit (pasta `motores/stickman_ricks/original/` é o kit sem alterações).
Nenhum token de Claude/ChatGPT: roteiro e direção vêm do **MyHub**, voz do **VoiceBox/Kokoro**, render **local no Blender**.

## Por que o vídeo anterior saiu genérico
O motor antigo reduzia o roteiro a 8 cenários fixos, ~12 ações por palavra-chave e 5 câmeras prontas, com 1 ou 2 atores iguais em todo vídeo. Em vez de "o que a narração diz", saía "o cenário mais parecido".
O kit foi feito para o Claude escrever, a cada vídeo, o elenco, os cenários e a linha do tempo à mão. Este motor faz esse papel de direção com o MyHub, entregando dados e não código.

## Como funciona
1. **Roteiro** (MyHub): fórmula Ricks (gancho triplo, "Veja bem,", virada, sem CTA).
2. **Voz** (VoiceBox/Kokoro) e **tempo de cada palavra** (faster-whisper, se instalado).
3. **Direção** (MyHub, só JSON): elenco novo, cenários, objetos 3D montados com formas, e planos de 3 a 7 palavras. Ações, expressões, objetos e efeitos ficam presos à **palavra exata**.
4. **Compilador local**: câmera (macro, chicote, orbita, revelar...), dissolves em movimento, nova composição a cada ≤ 2,2 s, personagens e objetos por frame. Resultado salvo em `direcao.json` (você pode editar).
5. **Kit original**: cartões `rick.js` + palco Blender/EEVEE + brilho + legendas Lilita One. Sem IA na renderização.

## Instalar (uma vez)
```
python instalar_stickman.py            (na raiz da Fábrica; faz backup do que substitui)
motores\stickman_ricks\INSTALAR.bat    (Playwright do Node)
```
Requisitos: Node 22+, Blender 4.2+ (ou `blender_path` no config.json), FFmpeg. Funciona pela interface (motor "Stickman Ricksclips", 9x16) ou:
```
python criar_stickman.py CANAL "tema"
python criar_stickman.py CANAL "tema" --previa     (1 imagem por plano: confira antes de gastar 40 min)
python criar_stickman.py CANAL --projeto projetos/CANAL/PASTA     (retoma o render de onde parou)
python criar_stickman.py CANAL "tema" --rascunho   (render rápido, baixa resolução)
```
## Opções no canal.json / config.json
- `stickman_myhub_model_texto`: modelo do MyHub só para este motor.
- `stickman_branding: true`: aplica logo/encerramento do canal (o kit não usa CTA, por isso vem desligado).
- Efeitos sonoros: coloque arquivos reais em `canais/<canal>/sfx/` (nomes começando com whoosh, pop, impacto, moeda, brilho). Sem arquivos, sai só voz e música. Música: pasta `musicas/` do canal, como nos outros motores.

## Limites honestos
- A qualidade depende da direção do MyHub: o motor valida e descarta pedidos fora do catálogo (listados em `direcao.json`), mas peças e objetos são montados de formas simples. Use `--previa` e edite `direcao.json` se um plano ficar ruim.
- O kit pede cenários muito detalhados; aqui a biblioteca tem 35 peças mais objetos sob medida e vida (nuvens, aves, jorros, ponteiros).
- O gate `tools/study/qa_motion.py` do kit não está incluído nesta pasta. Os testes aqui passaram com ele.

## Se o MyHub pedir login no meio do vídeo
O Bridge mantém UM Chromium aberto com o perfil `profiles/myhub`. Se a sessão expirar, o `login.bat` não consegue
alcançar esse navegador que já está aberto. Faça nesta ordem: `parar_bridge.bat` -> `login.bat` (entre e aperte ENTER) ->
retome o projeto. O Bridge reinicia sozinho. A direção é salva em `direcao_parcial.json` a cada lote e continua de onde parou.

## Tempos das palavras (Whisper) e o erro HTTP 429 do HuggingFace
O motor carrega o Whisper uma única vez: primeiro do cache local (sem rede), depois tenta baixar uma vez. Se o HuggingFace
limitar (429), o vídeo segue com tempos estimados pelo texto (a sincronia por palavra fica menos exata) e o motor avisa.
Para resolver de vez: espere alguns minutos e rode uma vez `python -c "from faster_whisper import WhisperModel; WhisperModel('small')"`,
ou defina a variável de ambiente `HF_TOKEN` (conta grátis). `"stickman_whisper": "off"` no config.json desliga o Whisper.

## Intensidade da câmera
`--camera suave` (padrão), `--camera calma` ou `--camera dinamica` (a câmera da v1). Também vale `"stickman_camera": "calma"` no
canal.json ou config.json. Mudar a câmera refaz só o render: roteiro, voz e `direcao.json` são reaproveitados.
Medido no plano compilado: suave tem cerca de metade do movimento da dinamica; calma, cerca de um quarto.
Objetos grandes, claros e marcados como brilho (aquário, vitrine) viram vidro translúcido.

## Roteiros e temas virais (novo)
- Ideias: `python criar_stickman.py CANAL --temas 10 [--tipo e_se|situacao|explicativo|mito|lista|terror] [--duracao 600]` -> lista com nota e `projetos/CANAL/temas_stickman.json`.
- Vídeo: `python criar_stickman.py CANAL "título escolhido" [--tipo e_se] [--duracao 60]`. Duração a partir de 150 s usa o modo longo (capítulos). O render de vídeo longo leva horas.
- O roteiro sai em TRECHOS (narração, fala, pensamento) e passa por uma segunda chamada do MyHub (editor com checklist e 3 finais). `"stickman_refinar": false` desliga.
- Pergunta final de comentário: `"stickman_pergunta_final": "sim" | "nao" | "auto"` (auto = só em e_se, situação e terror).
- Análise das referências: `docs/ANALISE_VIRAL.md`.

## Boca só em quem fala
Só o personagem de uma `fala` ou `pensamento` mexe a boca, e a abertura segue o volume real da voz. Na narração, todos só fazem expressão.
Durante a fala o falante entra em cena e a câmera vai nele.

## Vozes por personagem
Padrão: narrador = Randomizando, mulher = Nicoly, homem = Humor, homem 2 = Rafael, homem velho = Paulo (perfis do VoiceBox).
Herói em 1ª ou 2ª pessoa usa a voz do narrador; várias mulheres repetem a Nicoly; os homens alternam Humor e Rafael; idoso = Paulo.
Para trocar: `"stickman_vozes": {"mulher": "OutraVoz"}` no canal.json. O VoiceBox é o padrão deste motor; `"stickman_tts": "kokoro"` força o Kokoro
(pf_dora, pm_alex, pm_santa). Se o VoiceBox cair, o motor usa o Kokoro e avisa. O arquivo `falas.json` do projeto mostra quem falou com qual voz.

## Rótulos na tela
Números, dias, regras e vereditos grandes no topo (como "80 KG", "REGRA 1"). `"stickman_rotulos": false` desliga.
Sentar "no chão": o kit só desenha a pose sentada com as pernas penduradas, então o motor coloca um pufe baixo sob o personagem.

## Botão "Buscar ideias" da interface
O botão usa `criar_video.sugerir_ideias`, que é o gerador padrão da Fábrica. Para o motor Stickman usar o gerador de temas virais:
`python ligar_ideias_stickman.py` (uma vez, na raiz). Ele altera só essa função, com backup (`criar_video.py.bak_stickman_ideias`); desfazer com `--desfazer`.
Depois reinicie a interface. Com o motor Stickman selecionado, a lista vem com tipos variados (e_se, situacao, explicativo, mito, lista, terror). O código recusa
listas homogêneas (por exemplo, vários títulos começando com "Fui..."). Gancho e virada de cada ideia ficam em `projetos/<canal>/temas_stickman.json` e entram
no roteiro quando você escolhe a ideia. Os outros motores não mudam.

## Nada flutua (ancoragem)
O compilador confere cada plano antes da câmera:
- Objeto sempre tem apoio: em mesa/balcão por perto, na mão (`segurado_por`), no chão, ou numa mesinha que o motor coloca (atrás dos personagens). Só `anim: "flutuar"` fica no ar, de propósito.
- Partes de peça (maçaneta, tela, teclado, gaveta, ponteiro) não viram objeto solto: a câmera mostra a peça real (a porta com a maçaneta).
- Quem senta ganha cadeira embaixo (`sentado: true`); `"chao"` usa um pufe baixo.
- O personagem pode ir "perto de uma peça" (`perto: "peca:porta"`) e a câmera olha de frente para ela.
- Porta, janela, quadro e relógio são colados na parede mais próxima; placas ficam coladas na parede de fundo e o texto longo quebra em 2 linhas (nunca é cortado no meio da palavra).
- Objetos grandes encolhem e saem da frente dos rostos.

## Engajamento: frase-tese, like no meio e assinatura
- **Frase-tese:** a última frase da história é um pensamento do herói que dá a "moral" em forma de piada (ex.: "O problema de não dormir é que agora tenho tempo até para as coisas que eu não gosto de fazer"). O código recusa roteiro em que o narrador explica a lição. Desliga com `"stickman_frase_final": false`.
- **Like no meio (35% a 65%):** o próprio personagem pede o like como piada do tema ("Dia 5: aproveito para dar um like nesse vídeo..."). No vídeo longo (150 s ou mais) pede também o Hype. A palavra LIKE (e HYPE) aparece na tela na hora exata. Desliga com `"stickman_gancho_like": false`.
- **Assinatura:** o MyHub só escreve a pergunta e 2 opções (ex.: Insônia / Soneca). O código monta a fala final: "<pergunta>? Comenta se você é Team Insônia ou Team Soneca. E aproveita para seguir o Canal <nome>." (`"stickman_assinatura_seguir"` muda a última frase; `"stickman_assinatura": false` desliga.)
- **Encerramento visual:** durante a assinatura, a câmera abre e baixa os personagens, e entra um cartão de comentário com as 2 opções em hashtags (ex.: #MeuTio, #MinhaVó) e, embaixo, a logo do canal com "Siga o <nome>". O nome e a logo vêm da identidade do canal (`identidade.nome_exibicao` e `logo_arquivo`).
- **Marca d'água** (anti-cópia): usa a mesma configuração `identidade.marca_dagua` do canal e some só durante o encerramento. `"stickman_marca_dagua": false` desliga.
- Deixe `stickman_branding` desligado: ele aplica o encerramento padrão da Fábrica (logo + SEGUIR) por cima deste.

## Se aparecer um erro inesperado
Erros que não são de validação agora mostram onde aconteceram (arquivo, linha e função). Mande essa linha junto com a mensagem.
Se a direção já foi salva (`direcao.json`), basta rodar de novo o mesmo projeto: roteiro, voz e direção são reaproveitados.

## Novidades desta versão
- **Clareza:** o roteiro não pode ter curiosidade solta nem piada que precise de explicação, e o final é simples e direto. O editor (2ª chamada do MyHub) confere com o teste "alguém de 12 anos entende na hora?".
- **Estádio/pênalti:** `terreno: "campo"` (o MyHub usa em futebol) monta gramado listrado com linhas, gol com rede e arquibancada com torcida pulando; prédio, casa e montanha são removidos. Esse cenário é "amplo": a câmera fica aberta e só se aproxima nas falas.
- **Ações de corpo:** `acao` nas "mudancas": `pular_cima`, `pular_esq`, `pular_dir`, `mergulho_esq`, `mergulho_dir`, `cair`. O personagem se desloca em arco e gira (o desenho é girado dentro do cartão); no mergulho e na queda ele fica deitado até o fim do plano.
- **Macro de verdade:** objeto pequeno em macro é ampliado (até 2,2x) e a câmera fecha nele.
- **Efeitos sonoros:** pop em cada rótulo, ding no LIKE/HYPE, whoosh nos mergulhos e na entrada do cartão final (veja `sfx/LEIA.txt` e rode `python conferir_sfx.py CANAL`).
