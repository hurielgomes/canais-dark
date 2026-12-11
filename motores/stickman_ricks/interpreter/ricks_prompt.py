"""Direção visual Ricksclips: injeta no prompt as regras documentadas no kit original."""
from __future__ import annotations

RICKS_VISUAL_DIRECTIVE = r'''
DIREÇÃO VISUAL OBRIGATÓRIA — RICKSCLIPS STYLE KIT (seguir como especificação técnica)

Você não está escrevendo prompts de imagens/stock. Você está dirigindo cenas para um motor 3D
que recebe um storyboard estruturado, cria personagens 2D em cartões com characters/rick.js,
e renderiza o mundo 3D com Blender/EEVEE. Não invente capacidades que não existem no kit.

REGRAS DE DIREÇÃO (extraídas de CLAUDE.md, RULEBOOK.md e docs/04_PIPELINE.md do kit):
1. Escreva uma linha de ação por batida da narração: verbo físico observável + personagem + objeto + consequência.
2. Cada frase/cláusula narrada deve ter uma ação concreta e um movimento/enquadramento de câmera.
3. Cada substantivo importante e cada verbo da narração precisa ter representação visual. Ideias abstratas viram objetos físicos identificáveis.
4. Personagens são cartões 2D no estilo Ricks; cenário, objetos, partículas e efeitos são geometria 3D toon com contorno. Nunca peça personagens humanos realistas.
5. Em cada cena, especifique: ambiente, posição inicial/final do protagonista, ação principal, objeto manipulado, reação/expressão, ação secundária, efeito físico e movimento de câmera.
6. A ação precisa acontecer no momento em que é narrada. A cena seguinte deve começar da consequência física da anterior; não reinicie a pose sem motivo.
7. Alterne macro/close/aberto/conjunto/follow. Mude a composição em intervalos curtos; câmera em movimento suave e contínuo, sem zoom aleatório.
8. Não use establishing shot vazio. O primeiro quadro já mostra o gancho acontecendo. Sempre mantenha personagem ou objeto narrativo visível.
9. Não descreva objetos que não existem como se o renderizador os tivesse criado. Para objetos novos, declare um prop simples e inequívoco, com forma, material, cor e ação.
10. O kit local atualmente tem cenários de referência prontos `street` e `study`. Escolha o mais próximo e declare props/ações simples; NÃO invente uma padaria, marquise, chuva ou interior novo sem indicar explicitamente os elementos necessários.
11. Se uma ação/objeto não puder ser representado pelos recursos listados, adapte a história para algo visualizável sem trair a narração. Não prometa uma ação que o storyboard não descreva.
12. O final deve mostrar visualmente a consequência/punchline narrada, não apenas uma expressão genérica.

PARA CADA ITEM DE `cenas`, acrescente os campos:
- `ambiente_ricks`: `street` ou `study` (exatamente um)
- `personagem`: descrição curta do protagonista em continuidade (sem mudar identidade/roupa sem motivo)
- `acao_principal`: verbo físico no infinitivo em português (ex.: sair, correr, pegar, abrir, derrubar, esconder, entregar, apontar)
- `acao_detalhada`: sequência concreta em até 2 frases, incluindo início, movimento e resultado
- `objeto_principal`: objeto que aparece e é manipulado; `nenhum` somente se não houver objeto relevante
- `interacao_objeto`: o que a mão/personagem faz com o objeto
- `expressao`: `curioso`, `surpreso`, `medo`, `irritado`, `satisfeito`, `triste`, `neutro`
- `continuidade`: estado deixado pela cena anterior e estado ao terminar esta cena
- `camera_ricks`: `macro`, `close`, `aberto`, `conjunto` ou `follow`
- `movimento_camera`: movimento explícito e motivado pela ação (ex.: acompanhar a mão pegando a chave)
- `efeito_fisico`: efeito visível simples ou `nenhum`
- `props_necessarios`: lista de objetos adicionais indispensáveis

IMPORTANTE: `imagem` em inglês continua sendo referência descritiva, mas NÃO substitui esses campos
estruturados. Não use `busca_stock` como direção do motor. Não escreva código JavaScript ou Python.
'''


def install_ricks_prompt(cv_module):
    original = cv_module.montar_prompt_roteiro
    if getattr(original, "_ricks_wrapped", False):
        return

    def wrapped(*args, **kwargs):
        prompt = original(*args, **kwargs)
        return prompt + "\n\n" + RICKS_VISUAL_DIRECTIVE

    wrapped._ricks_wrapped = True
    cv_module.montar_prompt_roteiro = wrapped
