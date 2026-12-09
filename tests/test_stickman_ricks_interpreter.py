import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "motores" / "stickman_ricks" / "interpreter" / "script_interpreter.py"
spec = importlib.util.spec_from_file_location("stickman_script_interpreter", MODULE)
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


class StickmanScriptInterpreterTests(unittest.TestCase):
    def test_plain_text_splits_into_story_beats(self):
        board = mod.interpret("O funcionário correu pela rua. De repente, encontrou uma caixa de dinheiro.")
        self.assertEqual(board["visual_style"], "ricksclips")
        self.assertEqual(len(board["scenes"]), 2)
        self.assertEqual(board["scenes"][0]["environment"], "rua")
        self.assertEqual(board["scenes"][0]["action"], "correr")
        self.assertIn("caixa", board["scenes"][1]["props"])
        self.assertEqual(board["scenes"][1]["visual_event"], "reveal")

    def test_json_roteiro_preserves_narration_and_hints(self):
        source = {"titulo": "O relógio", "cenas": [
            {"narracao": "O professor entrou na escola.", "visual": "Professor abre a porta da sala"},
            {"narracao": "O aluno caiu da cadeira.", "visual": "Queda cômica"},
        ]}
        board = mod.interpret(source)
        self.assertEqual(board["title"], "O relógio")
        self.assertEqual(board["scenes"][0]["environment"], "escola")
        self.assertEqual(board["scenes"][1]["action"], "cair")
        self.assertEqual(board["scenes"][0]["narration"], source["cenas"][0]["narracao"])

    def test_varied_worlds_are_classified(self):
        samples = {
            "O astronauta chegou em Marte e viu a nave.": "espaco",
            "O rei chamou os soldados para o castelo.": "antigo",
            "O cientista ligou a máquina no laboratório.": "laboratorio",
            "A família preparou o jantar na cozinha.": "casa",
        }
        for text, expected in samples.items():
            with self.subTest(text=text):
                self.assertEqual(mod.interpret(text)["scenes"][0]["environment"], expected)

    def test_empty_script_rejected(self):
        with self.assertRaises(ValueError):
            mod.interpret("   ")


if __name__ == "__main__":
    unittest.main()
