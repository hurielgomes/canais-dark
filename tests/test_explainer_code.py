import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import diretor_explainer as dx
from motores.adapters.explainer_code import ExplainerCodeEngine

ROT = {"cenas": [{"narracao": "Tres empresas dividiam o mesmo endereco."},
                 {"narracao": "O dinheiro de 3 milhoes sumiu em uma noite."},
                 {"narracao": "No dia seguinte a empresa faliu."}]}
META = {"lang": "pt-BR"}

class Diretor(unittest.TestCase):
    def test_local_gera_cena_valida(self):
        c = dx.direcao_local(ROT, [5.0, 6.0, 4.0], META)
        self.assertEqual(len(c["acts"]), 3)
        self.assertEqual(c["acts"][0]["exhibit"]["kind"], "photo")
        self.assertEqual(c["acts"][-1]["exhibit"]["kind"], "newspaper")
        self.assertEqual(c["acts"][1]["metric"]["to"], 3_000_000)
        self.assertAlmostEqual(c["acts"][-1]["end"], 15.0)

    def test_tempos_contiguos(self):
        c = dx.direcao_local(ROT, [5.0, 6.0, 4.0], META)
        for a, b in zip(c["acts"], c["acts"][1:]):
            self.assertAlmostEqual(a["end"], b["start"])

    def test_quantidade_errada_falha(self):
        with self.assertRaises(ValueError):
            dx.validar_cena({"acts": [{}]}, [3.0, 3.0], META)

    def test_tipo_invalido_vira_bilhete_e_textos_sao_cortados(self):
        c = dx.validar_cena({"acts": [{"title": "x" * 80, "exhibit": {"kind": "foo"}}] * 2}, [3.0, 3.0], META)
        self.assertLessEqual(len(c["acts"][1]["title"]), 26)
        self.assertEqual(c["acts"][1]["exhibit"]["kind"], "note")

    def test_extrai_json_com_cerca_de_codigo(self):
        self.assertEqual(dx._extrair_json('```json\n{"acts": []}\n```'), {"acts": []})

class Adapter(unittest.TestCase):
    def test_comando(self):
        cmd = ExplainerCodeEngine().build_command(
            {"canal": "c", "tema": "t", "formatos": "9x16"}, Path("."), "python")
        self.assertIn("criar_explainer.py", cmd[2])
        self.assertIn("--estilo", cmd)

    def test_formato_invalido(self):
        with self.assertRaises(ValueError):
            ExplainerCodeEngine().validate_job({"canal": "c", "tema": "t", "formatos": "1x1"})

if __name__ == "__main__":
    unittest.main()
