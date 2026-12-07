"""Testes do motor humor_cartoon. Rodar na raiz: python -m unittest tests.test_humor_integracao -v"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import engine_registry
from humor import compilar, diretor, props_lib, props_validador, tempos, vocab


class RegistroEAdapter(unittest.TestCase):
    def test_registrado_e_executavel(self):
        self.assertTrue(engine_registry.is_engine_executable("humor_cartoon"))
        self.assertEqual(engine_registry.get_adapter("humor_cartoon").engine_id, "humor_cartoon")

    def test_comando(self):
        a = engine_registry.get_adapter("humor_cartoon")
        cmd = a.build_command({"canal": "c", "tema": "t", "formatos": "9x16", "duracao": 30, "diretor": "local", "simular": True}, RAIZ, "python")
        self.assertIn("criar_humor.py", cmd[2]); self.assertIn("--simular", cmd); self.assertEqual(cmd[cmd.index("--categoria") + 1], "humor")

    def test_formato_invalido(self):
        a = engine_registry.get_adapter("humor_cartoon")
        with self.assertRaises(ValueError):
            a.build_command({"canal": "c", "tema": "t", "formatos": "1x1"}, RAIZ, "python")


class Vocabulario(unittest.TestCase):
    def test_mais_proximo(self):
        self.assertEqual(vocab.escolher("explodindo", vocab.ACOES, vocab.SIN_ACAO, "pulsar"), "estilhacar")
        self.assertEqual(vocab.escolher("voando", vocab.POSES, vocab.SIN_POSE, "parado"), "flutuando")
        self.assertEqual(vocab.escolher("felicidade", vocab.EXPRESSOES, vocab.SIN_EXPR, "neutro"), "feliz")
        lac = []; self.assertEqual(vocab.escolher("xyzabc", vocab.POSES, None, "parado", "t", lac), "parado"); self.assertEqual(len(lac), 1)

    def test_vocabulario_igual_ao_runtime(self):
        js = (RAIZ / "humor" / "runtime" / "personagens.js").read_text(encoding="utf-8")
        for e in vocab.EXPRESSOES: self.assertRegex(js, r"\b%s:\s*\{ olhos" % e, e)
        for p in vocab.POSES: self.assertRegex(js, r"\b%s:\s*\{" % p, p)


class Compilador(unittest.TestCase):
    def test_tempos_e_legenda(self):
        pal = tempos.por_peso("E se a gravidade sumisse por cinco segundos?", 4.0, 0.35)
        self.assertAlmostEqual(compilar.resolver("gravidade", pal, 4.0), pal[3]["t0"] - 0.03, places=2)
        self.assertEqual(compilar.resolver("2.5s", pal, 4.0), 2.5)
        ch = compilar.montar_legenda(pal, ["gravidade"], 3)
        self.assertTrue(any(w["d"] for c in ch for w in c["palavras"] if w["p"] == "gravidade"))

    def test_plano_completo(self):
        pal = tempos.por_peso("O copo explode de susto!", 3.0, 0.35)
        cena = {"cenario": "cidade", "personagens": [{"quem": "A", "pose": "voando"}], "props": [{"ref": "copo_agua", "acoes": [{"tipo": "explodir", "em": "explode"}]}],
                "gags": [{"tipo": "texto", "em": "explode", "texto": "BOOM!"}]}
        lac = []
        pl = compilar.compilar_cena(cena, pal, 3.0, 1080, 1920, {"copo_agua": props_lib.svg("copo_agua")}, "", {}, lac, 1)
        self.assertEqual(pl["cenario"]["id"], "rua"); self.assertEqual(pl["personagens"][0]["pose"], "flutuando")
        tipos = {g["tipo"] for g in pl["gags"]}; self.assertTrue({"explosao", "shake", "texto"} <= tipos)
        self.assertTrue(lac)

    def test_diretor_local_cobre_todas_as_cenas(self):
        r = {"titulo": "t", "cenas": [{"narracao": "E se a gravidade sumisse?"}, {"narracao": "O carro voa 100 metros!"}, {"narracao": "Qual seria a sua reacao?"}]}
        d = diretor.dirigir_local(r, {}); self.assertEqual(len(d), 3); self.assertEqual(d[-1]["gags"][-1]["tipo"], "comentario")


class Props(unittest.TestCase):
    def test_validador(self):
        ruim = "<svg viewBox='0 0 24 24'><script>x()</script><path d='M2 2 L20 2 L11 20 Z' fill='red'/></svg>"
        r = props_validador.validar(ruim, "x")
        self.assertEqual(r["status"], "corrigido"); self.assertNotIn("script", r["svg"]); self.assertIn("stroke", r["svg"])
        self.assertEqual(props_validador.validar("<svg><path d='M0 0 L1 1'", "y")["status"], "reprovado")

    def test_biblioteca(self):
        self.assertEqual(props_lib.achar("copo"), "copo_agua"); self.assertEqual(props_lib.achar("dinheiro"), "moeda")
        for n in props_lib.listar():
            self.assertEqual(props_validador.validar(props_lib.svg(n), n)["status"], "ok", n)


if __name__ == "__main__":
    unittest.main()
