import unittest
from myhub_llm import _prefer_html_artifact
from agente_explainer import extrair_html, checagem_estatica

class HtmlArtifactPreferenceTests(unittest.TestCase):
    def test_html_artifact_replaces_short_canvas_summary(self):
        html = "<!doctype html><html><body></body></html>"
        result = _prefer_html_artifact(
            "O arquivo completo está no artefato abaixo.",
            [{"extension": ".html", "content": html, "valid": True}],
            ["html"], lambda _msg: None,
        )
        self.assertEqual(result, html)

    def test_html_artifact_is_ignored_when_not_requested(self):
        summary = "resposta curta"
        result = _prefer_html_artifact(
            summary, [{"extension": ".html", "content": "<html></html>", "valid": True}],
            ["json"], lambda _msg: None,
        )
        self.assertEqual(result, summary)

    def test_raw_complete_html_is_extractable_and_static_clean(self):
        html = '<!doctype html><html><head><script type="importmap">{"imports":{}}</script></head><body><script type="module">import { ExplainerStage } from "/core/runtime/stage.js"; const stage = new ExplainerStage({}); stage.start((t, st) => {});</script></body></html>'
        self.assertEqual(extrair_html(html), html)
        self.assertEqual(checagem_estatica(html), [])

if __name__ == "__main__":
    unittest.main()
