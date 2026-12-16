"""Garante a AREA SEGURA: nada da camada fixa (elementos, textos, baloes, chip, legenda) sai da tela, em nenhum instante.
Roda o runtime no navegador (Playwright). Se o Playwright/navegador nao estiver disponivel, o teste e ignorado.
python -m unittest tests.test_humor_enquadramento -v"""
import json, sys, unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from humor import compilar, props_lib, tempos
from humor.render import RUNTIME, _lancar

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

NARR = "Seis amigos se reuniram para pedir pizza: calabresa ou marguerita. Cada lado defendia a sua fatia com muita conviccao e silencio solene."
CENAS = [
    {"foco": "elemento", "cenario": "sala_aula", "personagens": [{"quem": "A", "slot": "centro"}],
     "elementos": [{"tipo": "grade", "n": 6, "icone": "pessoa", "titulo": "AMIGOS", "em": "seis", "fim": "pizza", "chaves": [{"em": "seis", "v": 6}]},
                   {"tipo": "placar", "esq": {"nome": "CALABRESA", "de": 0, "ate": 3}, "dir": {"nome": "MARGUERITA", "de": 0, "ate": 3}, "em": "cada", "fim": "silencio"}],
     "gags": [{"tipo": "texto", "em": "silencio", "texto": "SILENCIO SOLENE DEMAIS", "pos": [0.05, 0.2], "tam": 0.2}]},
    {"foco": "personagem", "cenario": "parede", "personagens": [{"quem": "B", "slot": "esq"}, {"quem": "D", "slot": "dir"}],
     "elementos": [{"tipo": "balao", "alvo": "personagem1", "texto": "CALABRESA SALVA!", "em": "cada", "fim": "defendia"}, {"tipo": "balao", "alvo": "personagem2", "texto": "MARGUERITA SALVA!", "em": "cada", "fim": "defendia"},
                   {"tipo": "lista", "titulo": "Regras", "itens": ["Um voto cada", "Sem coalizao", "Pizza para todos"], "em": "muita", "fica": "cena"}]},
]


@unittest.skipIf(sync_playwright is None, "Playwright nao instalado")
class AreaSegura(unittest.TestCase):
    def test_nada_sai_da_tela(self):
        mapa = {n: props_lib.svg(n) for n in props_lib.listar()}
        try:
            p = sync_playwright().start(); nav = _lancar(p)
        except Exception as e:  # noqa
            self.skipTest("navegador indisponivel: %s" % str(e)[:80])
        try:
            for i, cena in enumerate(CENAS):
                pl = compilar.compilar_cena(cena, tempos.por_peso(NARR, 8.0, 0.3), 8.0, 1080, 1920, mapa, "", {}, [], i + 1)
                pg = nav.new_page(viewport={"width": 1080, "height": 1920}); pg.goto((RUNTIME / "index.html").as_uri()); pg.evaluate("(pl)=>HUMOR_CENA.carregar(pl)", pl)
                for k in range(0, 80, 2):
                    pg.evaluate("(t)=>HUMOR_CENA.seek(t)", k / 10)
                    self.assertEqual(pg.evaluate("HUMOR_CENA.verificar()"), [], "cena %d, t=%.1fs" % (i, k / 10))
                pg.close()
        finally:
            nav.close(); p.stop()


    def test_personagens_inteiros_na_tela(self):
        mapa = {n: props_lib.svg(n) for n in props_lib.listar()}
        try:
            p = sync_playwright().start(); nav = _lancar(p)
        except Exception as e:  # noqa
            self.skipTest("navegador indisponivel: %s" % str(e)[:80])
        try:
            for slots in (("ext_esq",), ("ext_dir",), ("esq", "dir")):
                cena = {"foco": "personagem", "cenario": "parede", "personagens": [{"quem": "A", "slot": s} for s in slots]}
                pl = compilar.compilar_cena(cena, tempos.por_peso(NARR, 6.0, 0.3), 6.0, 1080, 1920, mapa, "", {"humor_ritmo": False}, [], 1)
                for ch in pl["personagens"]: ch["acoes"] = []
                pg = nav.new_page(viewport={"width": 1080, "height": 1920}); pg.goto((RUNTIME / "index.html").as_uri()); pg.evaluate("(pl)=>HUMOR_CENA.carregar(pl)", pl)
                pg.evaluate("(t)=>HUMOR_CENA.seek(t)", 1.0)
                for e in pg.evaluate("HUMOR_CENA.entidades()"):
                    self.assertGreaterEqual(e["x0"], 0, "%s %s" % (slots, e)); self.assertLessEqual(e["x1"], 1080, "%s %s" % (slots, e))
                pg.close()
        finally:
            nav.close(); p.stop()


if __name__ == "__main__":
    unittest.main()
