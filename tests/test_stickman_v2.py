import json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from motores.adapters.stickman_ricks import StickmanRicksEngine
from motores.stickman_ricks.motor import direcao as D, plano as P

EX = ROOT / "motores" / "stickman_ricks" / "exemplo"


class StickmanV2(unittest.TestCase):
    def test_adapter(self):
        e = StickmanRicksEngine()
        e.validate_job({"canal": "c", "tema": "t", "formatos": "16x9,9x16"})
        with self.assertRaises(ValueError): e.validate_job({"canal": "c", "tema": "t", "formatos": "16x9"})
        cmd = e.build_command({"canal": "c", "tema": "t", "formatos": "9x16", "duracao": 40}, ROOT, "python")
        self.assertIn("criar_stickman.py", cmd[2]); self.assertIn("--duracao", cmd)

    def test_direcao_e_plano(self):
        rot = json.loads((EX / "roteiro.json").read_text(encoding="utf-8")); dr = json.loads((EX / "direcao.json").read_text(encoding="utf-8"))
        w = " ".join(c["narracao"] for c in rot["cenas"]).split()
        pal = [{"p": x, "t0": i * .3, "t1": i * .3 + .25} for i, x in enumerate(w)]
        b = D.validar_biblia(dr["biblia"]); pl = D.validar_planos({"planos": dr["planos"]}, b, 0, len(w), [])
        plano = P.compilar({"biblia": b, "planos": pl}, pal, len(w) * .3)
        self.assertTrue(all(s["b"] - s["a"] < 76 for s in plano["shots"]))          # composição nova a cada ~2,5 s
        for s in plano["shots"]: self.assertIn(s["a"], plano["quadros"][s["id"]])

    def test_rejeita_plano_sem_ninguem(self):
        b = D.validar_biblia(json.loads((EX / "direcao.json").read_text(encoding="utf-8"))["biblia"])
        with self.assertRaises(ValueError): D.validar_planos({"planos": [{"palavra": 0, "cenario": "padaria"}]}, b, 0, 5, [])


if __name__ == "__main__":
    unittest.main()
