"""prompt_props.py - prompt para o MyHub desenhar props SVG como ARQUIVOS ANEXOS (mesmo caminho que o projeto ja usa:
lotes de ate 2 itens por mensagem, um .svg por item, sem JSON)."""
import json
from . import props_lib
from .props_validador import PALETA

REGRAS = """Voce e um ilustrador vetorial de um canal de humor em animacao cartoon (estilo flat, contorno grosso, cores vivas). Gere ARQUIVOS SVG ANEXOS, nao imagens rasterizadas.
IMPORTANTE: cada item abaixo deve virar um arquivo SVG SEPARADO, nomeado exatamente com o id informado seguido de .svg. Nao combine desenhos, nao reutilize o mesmo desenho e nao omita itens.
Nao escreva JSON, explicacoes ou markdown. Cada SVG deve ser XML completo, com uma unica raiz <svg> e fechamento </svg>.

CAIXA E POSICAO
- viewBox="0 0 200 200". O objeto fica centralizado e ocupa de 70% a 90% da caixa; objetos que ficam no chao apoiam a base perto de y=190.
- Fundo transparente. Sem chao, sem sombra projetada, sem cenario. Vista de frente ou lateral simples, sem perspectiva complexa.

CONTORNO E FORMAS
- TODA forma preenchida tem stroke="#2a1a3a" stroke-width="6" (detalhes pequenos: stroke-width="4"); use stroke-linejoin="round" stroke-linecap="round" na raiz <svg>. Prefira <g stroke="#2a1a3a" stroke-width="6"> envolvendo as formas.
- Use apenas path, rect, circle, ellipse, line, polyline, polygon, g e defs. Formas simples e arredondadas (rect com rx, curvas Q e C), de 20 a 60 formas com detalhes (puxadores, dobradicas, costuras, brilhos), proporcoes levemente exageradas e simpaticas.
- Brilho: traco ou forma branca com opacity="0.6" e sem contorno, no maximo 2 por objeto.
- Quando varias formas formam um corpo so, desenhe os contornos primeiro e depois repita as formas so com preenchimento e stroke="none" por cima (apaga a linha interna).

CORES
- Somente cores chapadas desta paleta (sem degrade, sem filtro): {paleta}
- Cores coerentes com o objeto real (madeira em marrom e bege, metal em cinza, folhas em verde). Use roxo, rosa ou ciano so quando o objeto for dessa cor.

PROIBIDO
- text, image, use, filter, mask, clipPath, pattern, style, script, animate, class e href. Letras e simbolos (como $, ?, 10) devem ser desenhados com path."""

def _exemplo(nome):
    return 'EXEMPLO DE ACABAMENTO (nao copie o desenho; copie o nivel de acabamento e o estilo) - "%s":\n%s' % (nome, props_lib.svg(nome).strip())

def prompt_lote(specs, exemplos=('copo_agua', 'carro')):
    partes = [REGRAS.format(paleta=' '.join(PALETA))]
    partes += [_exemplo(e) for e in exemplos]
    for i, s in enumerate(specs, 1):
        partes.append('ARQUIVO %d: %s.svg\nID INTERNO: %s (inclua id="%s" na raiz <svg>).\nNOME: %s.\nDESCRICAO VISUAL: %s.' %
                      (i, s['nome'], s['nome'], s['nome'], s['nome'].replace('_', ' '), s['descricao']))
    return '\n\n'.join(partes)
