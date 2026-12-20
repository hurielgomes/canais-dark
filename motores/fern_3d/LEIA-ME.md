# Motor Fern 3D Documentário (Canais Dark)

Documentários investigativos 3D no estilo do canal Fern, para **qualquer tema**, em 16:9 e 9:16.
Fluxo: **MyHub (roteiro + direção em JSON) → voz local → satélite/fotos → Three.js no Chromium (Playwright) → FFmpeg**.

## Instalar
1. Extraia o pacote e, na pasta da Fábrica (onde está `criar_video.py`): `python <pacote>\instalar_fern_3d.py`
2. `python -m pip install playwright pillow numpy` (no mesmo Python que roda a Fábrica). Chrome/Edge/Chromium já instalado serve.
3. Reinicie a Fábrica e atualize a página (Ctrl+F5). Escolha o motor **Fern 3D Documentário**, o *Ambiente 3D* (ou Automático) e crie.

## Por que JSON e não HTML (o problema do Explainer Code)
No Explainer Code o MyHub escreve ~800 linhas de HTML que passam por um QA de sobreposição/limites; qualquer deslize reprova.
Aqui o MyHub só preenche dados (tipo de corte, rótulos, gatilhos, valores). `spec.py` **valida e conserta localmente**:
campo faltando vira padrão derivado da narração, tipo desconhecido vira o da gramática Fern, número ausente vira pílula.
Só narração vazia ou JSON ilegível pedem nova tentativa (até 3). O mesmo padrão do Stickman Ricks.

## Os cortes
`satelite` · `pilula` · `corte3d` (laser/radar/campo/contador) · `colagem` (papel rasgado + fita limão + silhueta) · `pov` · `nos` (grafo com 18 ícones) · `estatistica` (blueprint + contador; anos como 1945 aparecem inteiros, sem contar) · `foto` (foto de arquivo em tela cheia, zoom lento, faixa de legenda) · `assinatura` (fecho, acrescentado pelo sistema).
Ambientes 3D: cofre, servidores, industrial, museu, armazem, prisao, **bunker** (guerra e história militar/política) (parede, mecanismo e luz mudam).
Cada corte dura exatamente o áudio da sua cena; `gatilho` → palavra (Whisper se instalado, senão estimado) → segundo.

## Vídeos longos
Até 3 capítulos de ~45 s (≈2 min): uma chamada ao MyHub. Acima disso: plano + 1 chamada por capítulo (5–10 min funcionam, mais lento).

## Segurança antes de publicar
- `publicacao.txt` lista **fatos a conferir** (números, datas, nomes). O roteiro é gerado por IA: confira.
- Fotos vêm do Wikimedia Commons só com licença livre; `creditos_fotos.txt` e a descrição trazem autor/licença (CC BY e BY-SA exigem atribuição).
- Pessoas nunca têm rosto: silhueta de dossiê. Sem acusar pessoas sem condenação (regra no prompt).

## Ferramentas
- `python criar_fern.py CANAL "tema" --auditar` → só a folha de contato (1 quadro por corte) e avisos de quadro preto.
- `--revisar` para após o roteiro: edite `roteiro_fern.json` (textos, rótulos, gatilhos) e retome com `--projeto`.
- `--roteiro arquivo.json` usa um JSON de direção feito à mão ou colado do MyHub (pula o MyHub).
- `--rascunho` codifica rápido em baixa qualidade. `--simular` testa sem MyHub/voz.
- Config opcional (`config.json` ou `canal.json`): `fern_fotos: "off"`, `fern_legendas: true|false` (padrão: ligadas só no 9:16), `fern_whisper: "off"`, `fern_anexar_skill: true` (anexa `SKILL_MYHUB.md` ao chat do MyHub).

## Desempenho
O render usa WebGL. Com GPU: rápido. Sem GPU, o Chromium cai em software (≈ 4–8× mais lento). Feche programas pesados durante o render.

## Fotos de arquivo
- Ordem de busca: Wikimedia Commons (consulta completa, depois versões mais curtas) -> imagem principal dos artigos da Wikipédia (en/pt). Só licença livre.
- Cada tentativa fica em `assets/fotos_diagnostico.txt` (quantos resultados, por que foram recusados). Se faltar foto, mande esse arquivo.
- Sem foto, o cartão/corte usa um recorte do mapa de satélite do local (não mais a folha genérica).
- **Foto de pessoa:** só para figura histórica falecida e amplamente documentada, e só se a IA marcar o sujeito com `"historico": true` + `"busca"`. Pessoas vivas, vítimas, suspeitos não condenados e menores ficam sempre como silhueta de dossiê.

## Assinatura final (gancho falado)
O sistema acrescenta um último corte com narração: "Para descobrir um novo segredo, siga o <canal>." (canais com "segredo/secreto" no nome) ou "Para descobrir a próxima história, siga o <canal>." O logo + botão SEGUIR do canal entram por cima nos 3 s finais.
Personalize em `canal.json`/`config.json`: `fern_assinatura: false` (desliga), `fern_assinatura_texto: "... {canal} ..."`, `fern_assinatura_pilula: "texto do topo"`.
