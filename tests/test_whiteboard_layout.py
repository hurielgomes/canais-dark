import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'estudio'))

from estudio.estilos.whiteboard import expandir_composicao, _expandir_ilustracao


def _ilustracao():
    return {
        'viewBox': [0, 0, 100, 100],
        'areas': {'9x16': [120, 650, 760, 250], '16x9': [640, 170, 320, 660]},
        'paths': [{'d': 'M 10 50 C 10 20 40 10 50 10 C 80 10 90 30 90 50', 'cor': 'azul', 'w': 2.2}],
    }


def test_vertical_text_stays_above_illustration_zone():
    cena = {'tipo': 'passos', 'titulo': 'O vapor aumenta a pressão',
            'passos': ['A água vira vapor dentro do grão', 'A pressão cresce rapidamente',
                       'A casca não consegue segurar'], 'duracao': 8, 'ilustracao': _ilustracao()}
    itens = expandir_composicao(cena, 1080, 1920)
    textos = [i for i in itens if i['t'] == 'texto']
    assert textos
    assert max(i['y'] for i in textos) < 1920 * 0.60
    arte = _expandir_ilustracao(cena['ilustracao'], 1080, 1920)
    assert arte
    assert min(p[1] for i in arte for p in i['pontos']) >= 1920 * 0.65
    assert max(p[1] for i in arte for p in i['pontos']) <= 1920 * 0.90


def test_horizontal_text_stays_left_of_illustration_zone():
    cena = {'tipo': 'lista', 'titulo': 'Por que muda o formato',
            'itens': ['A umidade varia entre os grãos', 'A casca tem pequenas diferenças',
                      'O amido se expande de outro jeito'], 'duracao': 8, 'ilustracao': _ilustracao()}
    itens = expandir_composicao(cena, 1920, 1080)
    textos = [i for i in itens if i['t'] == 'texto']
    assert textos
    assert max(i['x'] for i in textos) < 1920 * 0.60
    arte = _expandir_ilustracao(cena['ilustracao'], 1920, 1080)
    assert arte
    assert min(p[0] for i in arte for p in i['pontos']) >= 1920 * 0.64
    assert max(p[0] for i in arte for p in i['pontos']) <= 1920 * 0.96


def test_without_illustration_preserves_legacy_layout():
    cena = {'tipo': 'titulo', 'titulo': 'Teste de título', 'duracao': 8}
    assert expandir_composicao(cena, 1080, 1920) == __import__(
        'estudio.estilos.whiteboard', fromlist=['expandir']).expandir(cena, 1080, 1920)
