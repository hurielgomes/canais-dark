# Stickman Ricksclips — Fase 4A: Interpretador narrativo

Esta entrega adiciona a primeira camada de interpretação de roteiros. Ela **não substitui**
o renderizador original nem altera o motor beta da Fábrica.

## O que já faz

- Lê roteiro em `.txt` ou `.json` (formato `titulo` + `cenas[].narracao`, também aceita `texto`/`roteiro`).
- Divide o texto em batidas narrativas quando recebe texto corrido.
- Preserva a narração original de cada cena.
- Classifica ambientes (escritório, escola, rua, casa, antigo, floresta, espaço e laboratório).
- Identifica ações, objetos, clima emocional, elenco de apoio e evento de revelação.
- Cria duração estimada a 30 fps e alterna escala/enquadramento de câmera.
- Exporta `storyboard.json` com estilo visual travado em `ricksclips`.

## Testar

Na raiz `C:\canais-dark`:

```bat
py motores\stickman_ricks\interpreter\script_interpreter.py motores\stickman_ricks\interpreter\exemplo_roteiro.json --out projetos\stickman_ricks\storyboard_teste.json
```

Para texto simples:

```bat
py motores\stickman_ricks\interpreter\script_interpreter.py meu_roteiro.txt --out storyboard.json
```

## Contrato de entrada JSON

```json
{
  "titulo": "O funcionário que enganou o relógio",
  "cenas": [
    {"narracao": "O funcionário chegou atrasado pela terceira vez.", "visual": "Ele entra correndo no escritório"},
    {"narracao": "Então descobriu que o relógio estava adiantado.", "visual": "Close no relógio e reação de surpresa"}
  ]
}
```

## Limite explícito desta entrega

O storyboard é uma interpretação semântica determinística baseada em palavras-chave e pistas
visuais do roteiro. Ele ainda não cria geometria/personagens/props únicos nem substitui a
história fixa do demo na renderização da Fábrica. Isso exige a Fase 4B: runtime visual dinâmico
que consome este JSON e constrói ambientes, personagens e ações sem tocar no `main.js` original.

O motivo de separar as etapas é validar primeiro se o interpretador está extraindo corretamente
o que a história pede, antes de ligar essa interpretação a uma renderização longa.
