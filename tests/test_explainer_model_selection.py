import unittest
from myhub_llm import _select_model


class ExplainerModelSelectionTests(unittest.TestCase):
    def setUp(self):
        self.cfg = {
            "myhub_model_texto": "GPT-6 Luna",
            "myhub_model_artes": "GPT-6 Luna",
            "explainer_code_myhub_model_texto": "Claude Sonnet 5.5",
        }

    def test_explainer_script_stages_use_dedicated_model(self):
        for stage in ("planejamento", "roteiro", "checagem", "otimizacao", "refino"):
            with self.subTest(stage=stage):
                self.assertEqual(_select_model(self.cfg, stage, True, "explainer_code_canal_projeto"),
                                 "Claude Sonnet 5.5")

    def test_explainer_direction_uses_dedicated_model(self):
        self.assertEqual(_select_model(self.cfg, "direcao_explainer", False, "canal_projeto"),
                         "Claude Sonnet 5.5")

    def test_other_motors_keep_global_model(self):
        self.assertEqual(_select_model(self.cfg, "roteiro", True, "arquivo_secreto_projeto"),
                         "GPT-6 Luna")
        self.assertEqual(_select_model(self.cfg, "direcao_arte", False, "canal_projeto"),
                         "GPT-6 Luna")

    def test_fallback_when_dedicated_model_is_empty(self):
        cfg = dict(self.cfg, explainer_code_myhub_model_texto="")
        self.assertEqual(_select_model(cfg, "roteiro", True, "explainer_code_canal_projeto"),
                         "GPT-6 Luna")


if __name__ == "__main__":
    unittest.main()
